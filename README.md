
# DocuMind — AI Document Intelligence Platform

DocuMind is a full-stack AI-powered document assistant that enables users to upload PDF documents, ask natural-language questions, and receive context-aware answers with interactive source citations.

## Live Demo

https://documind-sl71.onrender.com

No registration or login required.

## Features

- PDF uploading and text extraction
- Retrieval-Augmented Generation (RAG)
- BM25-based information retrieval
- AI-powered document question answering
- Interactive page-level citations
- Integrated document text viewer
- SQLite document storage
- Persistent conversation history
- Conversational AI memory
- Anonymous session isolation
- Rate limiting and API resource management
- Responsive user interface

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, JavaScript, CSS, Vite |
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite |
| PDF Processing | PyMuPDF |
| Information Retrieval | BM25 |
| Artificial Intelligence | Pollinations AI, GPT-5 Nano |
| API Integration | REST API, OpenAI SDK |
| Containerization | Docker |
| Deployment | Render |
| Version Control | Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    A[React Frontend] --> B[FastAPI Backend]
    B --> C[SQLite Database]
    B --> D[PyMuPDF]
    D --> C
    C --> E[BM25 Retrieval Engine]
    B --> E
    E --> F[Pollinations AI API]
    F --> B
    B --> A
```

## How It Works

1. The user uploads a PDF document.
2. PyMuPDF extracts text and preserves page numbers.
3. Extracted content is stored in SQLite.
4. Document text is divided into overlapping chunks.
5. BM25 ranks passages according to query relevance.
6. Relevant passages and conversation context are sent to the language model.
7. The generated answer is returned with validated page references.
8. Users can inspect the referenced document pages.

## Project Structure

```text
DocuMind/
├── backend/
│   ├── main.py
│   ├── ai_service.py
│   ├── database.py
│   ├── pdf_reader.py
│   ├── search_service.py
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.css
│   └── package.json
├── Dockerfile
├── .dockerignore
├── .gitignore
└── README.md
```

## Local Installation

### Clone the Repository

```bash
git clone https://github.com/elle-younes777/DocuMind.git
cd DocuMind
```

### Backend Setup

```bash
cd backend
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file inside the backend directory:

```env
POLLINATIONS_API_KEY=your_api_key
```

Start the backend:

```bash
python -m uvicorn main:app --reload
```

### Frontend Setup

Open a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

Backend: http://127.0.0.1:8000

## Security

DocuMind includes anonymous visitor sessions, document ownership controls, server-side API key management, input validation, upload restrictions, and usage quotas.

## Current Limitations

- Supports text-based PDF documents.
- Uses lexical retrieval rather than vector embeddings.
- AI-generated answers may contain inaccuracies.
- Citation validation does not guarantee factual correctness.
- Cloud AI usage is subject to available credits.
- Free hosting may experience cold starts and temporary database storage.

## Deployment

The application is containerized using Docker and deployed on Render.

## Project Objectives

This project demonstrates practical experience in:

- Full-stack software development
- REST API design
- Artificial intelligence integration
- Information retrieval algorithms
- Relational database engineering
- Application security
- Containerization and cloud deployment
- Git-based version control
