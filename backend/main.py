from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from pdf_reader import extract_text
from search_service import search_document
from ai_service import ask_ai
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="DocuMind API",
    description="AI-powered document assistant",
    version="0.3.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
def home():
    return {
        "message": "Welcome to DocuMind",
        "status": "online"
    }

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    content = await file.read()

    try:
        pages = extract_text(content)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read the PDF."
        )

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
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported."
        )

    content = await file.read()

    try:
        pages = extract_text(content)
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read the PDF."
        )

    relevant_chunks = search_document(question, pages)

    if not relevant_chunks:
        return {
            "question": question,
            "answer": "I could not find the answer in the uploaded document.",
            "sources": []
        }

    answer = ask_ai(question, relevant_chunks)

    return {
        "question": question,
        "answer": answer,
        "sources": [chunk["page"] for chunk in relevant_chunks]
    }