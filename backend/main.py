
from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException
)

from fastapi.middleware.cors import CORSMiddleware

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
    description="AI-powered document assistant",
    version="0.6.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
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
            detail="PDF exceeds the 20 MB size limit."
        )

    try:
        pages = extract_text(content)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read the PDF."
        )

    if not pages:
        raise HTTPException(
            status_code=400,
            detail="The PDF contains no pages."
        )

    return pages


def generate_answer(question, pages):
    question = question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Please enter a question."
        )

    relevant_chunks = search_document(question, pages)

    if not relevant_chunks:
        return {
            "question": question,
            "answer": "I could not find the answer in this document.",
            "sources": []
        }

    try:
        answer = ask_ai(question, relevant_chunks)

        if not answer:
            raise ValueError("Empty AI response")

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="AI request failed. Check your credits or try again."
        )

    return {
        "question": question,
        "answer": answer,
        "sources": [
            chunk["page"] for chunk in relevant_chunks
        ]
    }


@app.get("/")
def home():
    return {
        "message": "Welcome to DocuMind",
        "status": "online",
        "version": "0.6.0"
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

    document_id = save_document(
        file.filename,
        pages
    )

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
    pages = get_document_pages(document_id)

    if not pages:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return {
        "document_id": document_id,
        "pages": pages
    }


@app.delete("/documents/{document_id}")
def remove_document(document_id: int):
    if not delete_document(document_id):
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return {
        "message": "Document deleted successfully."
    }


@app.post("/documents/{document_id}/ask")
def ask_saved_document(
    document_id: int,
    question: str = Form(...)
):
    pages = get_document_pages(document_id)

    if not pages:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    result = generate_answer(question, pages)

    save_conversation(
        document_id,
        result["question"],
        result["answer"],
        result["sources"]
    )

    return result


@app.get("/documents/{document_id}/messages")
def retrieve_messages(document_id: int):
    if not get_document_pages(document_id):
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return get_messages(document_id)


@app.delete("/documents/{document_id}/messages")
def reset_conversation(document_id: int):
    if not get_document_pages(document_id):
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    clear_messages(document_id)

    return {
        "message": "Conversation cleared successfully."
    }
