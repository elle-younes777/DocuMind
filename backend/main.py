
from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException
)

from fastapi.middleware.cors import CORSMiddleware
from openai import APIStatusError, APIConnectionError

from pdf_reader import extract_text
from search_service import search_document
from ai_service import ask_ai

from database import (
    init_database,
    save_document,
    get_documents,
    get_document_pages,
    delete_document,
    save_conversation,
    get_messages,
    clear_messages
)

app = FastAPI(
    title="DocuMind API",
    description="AI-powered document intelligence",
    version="0.7.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)

init_database()

MAX_FILE_SIZE = 20 * 1024 * 1024


async def read_pdf(file):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="PDF exceeds the 20 MB limit."
        )

    try:
        pages = extract_text(content)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read this PDF."
        )

    if not pages:
        raise HTTPException(
            status_code=400,
            detail="This PDF contains no pages."
        )

    if not any(page["text"].strip() for page in pages):
        raise HTTPException(
            status_code=400,
            detail="No readable text found. Scanned PDFs are not supported yet."
        )

    return pages


def require_document(document_id):
    pages = get_document_pages(document_id)

    if not pages:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return pages


def generate_answer(question, pages, history=None):
    question = question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Please enter a question."
        )

    if len(question) > 2000:
        raise HTTPException(
            status_code=400,
            detail="Question exceeds 2000 characters."
        )

    chunks = search_document(
        question,
        pages,
        top_k=4,
        history=history
    )

    if not chunks:
        return {
            "question": question,
            "answer": "No readable information was found.",
            "sources": []
        }

    try:
        result = ask_ai(question, chunks, history)

    except APIConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Unable to connect to the AI provider."
        )

    except APIStatusError as error:
        status = error.status_code

        if status == 402:
            detail = "AI credits or key budget exhausted."
        elif status in (401, 403):
            detail = "AI authentication or permission error."
        elif status == 429:
            detail = "AI rate limit reached. Try again later."
        elif status == 400:
            detail = "AI rejected the request or exceeded its token limit."
        else:
            detail = "AI provider is temporarily unavailable."

        raise HTTPException(
            status_code=502,
            detail=detail
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Unable to generate an AI answer."
        )

    return {
        "question": question,
        "answer": result["answer"],
        "sources": result["sources"]
    }


@app.get("/")
def home():
    return {
        "message": "Welcome to DocuMind",
        "status": "online",
        "version": "0.7.0"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    pages = await read_pdf(file)

    return {
        "filename": file.filename,
        "total_pages": len(pages),
        "pages": pages
    }


@app.post("/ask")
async def ask_document(
    question: str = Form(...),
    file: UploadFile = File(...)
):
    pages = await read_pdf(file)
    return generate_answer(question, pages)


@app.post("/documents")
async def store_document(file: UploadFile = File(...)):
    pages = await read_pdf(file)
    document_id = save_document(file.filename, pages)

    return {
        "id": document_id,
        "filename": file.filename,
        "total_pages": len(pages),
        "message": "Document saved successfully."
    }


@app.get("/documents")
def list_documents():
    return get_documents()


@app.get("/documents/{document_id}")
def retrieve_document(document_id: int):
    return {
        "document_id": document_id,
        "pages": require_document(document_id)
    }


@app.get("/documents/{document_id}/pages/{page_number}")
def retrieve_page(document_id: int, page_number: int):
    pages = require_document(document_id)

    for page in pages:
        if page["page"] == page_number:
            return {
                "document_id": document_id,
                "page": page_number,
                "total_pages": len(pages),
                "text": page["text"]
            }

    raise HTTPException(
        status_code=404,
        detail="Page not found."
    )


@app.delete("/documents/{document_id}")
def remove_document(document_id: int):
    if not delete_document(document_id):
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return {"message": "Document deleted successfully."}


@app.post("/documents/{document_id}/ask")
def ask_saved_document(
    document_id: int,
    question: str = Form(...)
):
    pages = require_document(document_id)
    history = get_messages(document_id)

    result = generate_answer(
        question,
        pages,
        history
    )

    save_conversation(
        document_id,
        result["question"],
        result["answer"],
        result["sources"]
    )

    return result


@app.get("/documents/{document_id}/messages")
def retrieve_messages(document_id: int):
    require_document(document_id)
    return get_messages(document_id)


@app.delete("/documents/{document_id}/messages")
def reset_conversation(document_id: int):
    require_document(document_id)
    clear_messages(document_id)

    return {"message": "Conversation cleared successfully."}
