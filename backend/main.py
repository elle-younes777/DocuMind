import os
import re
import secrets
from datetime import date, timezone, datetime
from pathlib import Path
from contextlib import closing

from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from openai import APIStatusError, APIConnectionError
from pdf_reader import extract_text
from search_service import search_document
from ai_service import ask_ai
from database import (init_database, get_connection, save_document, get_documents,
                      get_document_pages, delete_document, save_conversation,
                      get_messages, clear_messages)

PUBLIC = os.getenv('DOCUMIND_PUBLIC') == '1'
app = FastAPI(title='DocuMind API', version='1.0.0', docs_url=None if PUBLIC else '/docs', redoc_url=None if PUBLIC else '/redoc', openapi_url=None if PUBLIC else '/openapi.json')
if not PUBLIC:
    app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:5173','http://127.0.0.1:5173'], allow_methods=['*'], allow_headers=['*'])
init_database()
with closing(get_connection()) as conn, conn:
    conn.execute('CREATE TABLE IF NOT EXISTS owners (document_id INTEGER PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE, session TEXT NOT NULL)')
    conn.execute('CREATE TABLE IF NOT EXISTS quotas (day TEXT NOT NULL, scope TEXT NOT NULL, action TEXT NOT NULL, count INTEGER NOT NULL, PRIMARY KEY(day, scope, action))')

@app.middleware('http')
async def guest_session(request: Request, call_next):
    token = request.cookies.get('documind_session', '')
    fresh = not re.fullmatch(r'[A-Za-z0-9_-]{43}', token)
    if fresh:
        token = secrets.token_urlsafe(32)
    request.state.session = token
    response = await call_next(request)
    if PUBLIC and fresh:
        response.set_cookie('documind_session', token, httponly=True, secure=True, samesite='strict', max_age=86400*7)
    if PUBLIC and request.url.path.startswith('/documents'):
        response.headers['Cache-Control'] = 'no-store'
    return response


def quota(request, action, per_guest, global_limit):
    if not PUBLIC:
        return
    day = datetime.now(timezone.utc).date().isoformat()
    with closing(get_connection()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        for scope, limit in [(request.state.session, per_guest), ('global', global_limit)]:
            row = conn.execute('SELECT count FROM quotas WHERE day=? AND scope=? AND action=?', (day, scope, action)).fetchone()
            if row and row[0] >= limit:
                raise HTTPException(429, 'Daily demo limit reached. Try again tomorrow.')
            conn.execute('INSERT INTO quotas VALUES (?, ?, ?, 1) ON CONFLICT(day,scope,action) DO UPDATE SET count=count+1', (day, scope, action))


def require_document(request, document_id):
    if PUBLIC:
        with closing(get_connection()) as conn:
            owner = conn.execute('SELECT 1 FROM owners WHERE document_id=? AND session=?', (document_id, request.state.session)).fetchone()
        if not owner:
            raise HTTPException(404, 'Document not found.')
    pages = get_document_pages(document_id)
    if not pages:
        raise HTTPException(404, 'Document not found.')
    return pages


async def read_pdf(file):
    if not file.filename or not file.filename.lower().endswith('.pdf'):
        raise HTTPException(400, 'Only PDF files are supported.')
    limit = (5 if PUBLIC else 20) * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(413, 'PDF exceeds the upload size limit.')
    if PUBLIC:
        import pymupdf
        try:
            with pymupdf.open(stream=content, filetype='pdf') as pdf:
                if len(pdf) > 150:
                    raise HTTPException(413, 'Public demo supports up to 150 pages.')
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(400, 'Unable to read PDF.')
    try:
        pages = extract_text(content)
    except Exception:
        raise HTTPException(400, 'Unable to read PDF.')
    if not pages or not any(p['text'].strip() for p in pages):
        raise HTTPException(400, 'No readable text found.')
    if PUBLIC and sum(len(p['text']) for p in pages) > 500000:
        raise HTTPException(413, 'Document contains too much text for the demo.')
    return pages


def generate_answer(request, question, pages, history=None):
    question = question.strip()
    if not question or len(question) > 2000:
        raise HTTPException(400, 'Enter a question of 1–2000 characters.')
    chunks = search_document(question, pages, top_k=4, history=history)
    if not chunks:
        return {'question':question,'answer':'No readable information was found.','sources':[]}
    quota(request, 'ask', 5, 20)
    try:
        result = ask_ai(question, chunks, history)
    except APIConnectionError:
        raise HTTPException(503, 'Unable to connect to AI provider.')
    except APIStatusError as error:
        detail = {402:'AI credits or key budget exhausted.',429:'AI rate limit reached.',400:'AI rejected the request or exceeded its token limit.'}.get(error.status_code, 'AI provider unavailable.')
        raise HTTPException(502, detail)
    except Exception:
        raise HTTPException(502, 'Unable to generate an AI answer.')
    return {'question':question,'answer':result['answer'],'sources':result['sources']}


@app.get('/health')
def health():
    return {'status':'healthy'}

@app.post('/documents')
async def store_document(request: Request, file: UploadFile = File(...)):
    quota(request, 'upload', 3, 20)
    pages = await read_pdf(file)
    document_id = save_document(file.filename, pages)
    if PUBLIC:
        with closing(get_connection()) as conn, conn:
            conn.execute('INSERT INTO owners VALUES (?, ?)', (document_id, request.state.session))
    return {'id':document_id,'filename':file.filename,'total_pages':len(pages)}

@app.get('/documents')
def list_documents(request: Request):
    if not PUBLIC:
        return get_documents()
    with closing(get_connection()) as conn:
        rows = conn.execute('SELECT d.* FROM documents d JOIN owners o ON d.id=o.document_id WHERE o.session=? ORDER BY d.id DESC', (request.state.session,)).fetchall()
        return [dict(row) for row in rows]

@app.get('/documents/{document_id}')
def retrieve_document(request: Request, document_id: int):
    return {'document_id':document_id,'pages':require_document(request, document_id)}

@app.get('/documents/{document_id}/pages/{page_number}')
def retrieve_page(request: Request, document_id: int, page_number: int):
    pages = require_document(request, document_id)
    for page in pages:
        if page['page'] == page_number:
            return {'document_id':document_id,'page':page_number,'total_pages':len(pages),'text':page['text']}
    raise HTTPException(404, 'Page not found.')

@app.delete('/documents/{document_id}')
def remove_document(request: Request, document_id: int):
    require_document(request, document_id)
    delete_document(document_id)
    return {'message':'Document deleted successfully.'}

@app.post('/documents/{document_id}/ask')
def ask_saved_document(request: Request, document_id: int, question: str = Form(...)):
    pages = require_document(request, document_id)
    history = get_messages(document_id)
    result = generate_answer(request, question, pages, history)
    save_conversation(document_id, result['question'], result['answer'], result['sources'])
    return result

@app.get('/documents/{document_id}/messages')
def retrieve_messages(request: Request, document_id: int):
    require_document(request, document_id)
    return get_messages(document_id)

@app.delete('/documents/{document_id}/messages')
def reset_conversation(request: Request, document_id: int):
    require_document(request, document_id)
    clear_messages(document_id)
    return {'message':'Conversation cleared successfully.'}

if not PUBLIC:
    @app.get('/')
    def home():
        return {'message':'Welcome to DocuMind','status':'online','version':'1.0.0'}

    @app.post('/upload')
    async def upload_document(file: UploadFile = File(...)):
        pages = await read_pdf(file)
        return {'filename':file.filename,'total_pages':len(pages),'pages':pages}

    @app.post('/ask')
    async def ask_document(request: Request, question: str = Form(...), file: UploadFile = File(...)):
        return generate_answer(request, question, await read_pdf(file))
else:
    app.mount('/', StaticFiles(directory=Path(__file__).resolve().parent / 'dist', html=True), name='frontend')
