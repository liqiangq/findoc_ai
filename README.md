# InsureDoc AI — Insurance Document Assistant

## Overview

**InsureDoc AI** is a full-stack AI-powered RAG Document Assistant designed for insurance policy documents.

The application allows users to upload insurance documents such as policy wording, product disclosure statements, claim guides, and terms and conditions. Users can then ask natural language questions and receive AI-generated answers grounded in the uploaded documents, with page-level citations and source snippets.

This project demonstrates how Retrieval-Augmented Generation can be used to make complex insurance documents easier to search, understand, and explain while reducing hallucination through source-based answering.

---

## Business Problem

Insurance documents are often long, complex, and difficult for customers, support teams, and business analysts to understand quickly.

Common problems include:

- Customers struggle to understand what is covered or excluded
- Support staff spend time manually searching policy documents
- Claims teams need quick access to relevant policy clauses
- Business users need summaries of complex product wording
- AI answers must be traceable back to the original document

**InsureDoc AI** solves this by allowing users to ask questions directly against uploaded insurance documents and receive clear answers with citations.

---

## Example Use Cases

Users can ask questions such as:

- What does this policy cover?
- What is excluded from this insurance policy?
- What is the excess amount?
- How do I make a claim?
- Are pre-existing conditions covered?
- What are the cancellation rules?
- What happens if I miss a payment?
- Is accidental damage included?
- What documents are required for a claim?
- Summarise this policy in simple English.

---

## Key Features

### Document Upload

- Upload PDF or text-based insurance documents
- Support for policy wording, product disclosure statements, claim guides, and terms documents
- Extract text while preserving document name and page numbers

### Document Processing

- Extract text page by page
- Clean and normalise document text
- Split documents into overlapping chunks
- Store chunk metadata such as document name, page number, and chunk index

### Vector Search

- Generate embeddings for each document chunk
- Store embeddings in a vector database
- Retrieve the most relevant chunks based on the user question
- Support semantic search rather than simple keyword matching

### AI Question Answering

- Ask natural language questions over uploaded insurance documents
- Generate answers using a Large Language Model
- Ground answers only in retrieved document content
- Avoid unsupported or hallucinated responses

### Citations

- Return citations with document name and page number
- Show source snippets used to generate the answer
- Allow users to verify the answer against the original document

### Safety and Compliance Awareness

- The assistant summarises document content only
- It does not provide legal, financial, or insurance advice
- If the uploaded document does not contain enough information, the system clearly says so

---

## Tech Stack

### Backend

- Python 3.11
- FastAPI
- PyMuPDF for PDF text extraction
- LangChain or LlamaIndex for RAG pipeline
- OpenAI / Anthropic / OpenRouter API for LLM responses
- ChromaDB for MVP vector storage
- PostgreSQL + pgvector for production-style vector storage
- SQLAlchemy for database access

### Frontend

- React
- TypeScript
- Tailwind CSS
- Axios

### Deployment

- Backend: Render, Railway, or Koyeb
- Frontend: Vercel or Netlify
- Database: Supabase PostgreSQL with pgvector

---

## System Architecture

```text
User
  ↓
React Frontend
  ↓
FastAPI Backend
  ↓
Document Upload Service
  ↓
PDF Text Extraction
  ↓
Text Chunking
  ↓
Embedding Generation
  ↓
Vector Database
  ↓
Question Retrieval
  ↓
LLM Answer Generation
  ↓
Answer with Citations
```

---

## Local Development

### Backend

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

The backend works without an API key: retrieval uses a deterministic hash-based embedding fallback and answers are extractive, citation-backed passages from the retrieved chunks. Add `OPENAI_API_KEY` to `backend/.env` to switch retrieval to OpenAI embeddings and enable LLM-generated answers grounded in the retrieved source text. Set `OPENAI_BASE_URL` to use an OpenAI-compatible gateway such as OpenRouter.

### Backend tests

```bash
cd backend
pip install -r requirements.txt
pytest
```

The suite (`backend/tests/`) runs fully offline — no API key or network required — and covers document processing, chunking, both embedding providers, the Chroma vector store, the manifest, answer generation, and every API route.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173` and upload PDF, TXT, or Markdown insurance documents.

### API

- `GET /health`
- `GET /api/documents`
- `POST /api/documents` with multipart `files`
- `POST /api/ask` with `{ "question": "...", "top_k": 5 }`
