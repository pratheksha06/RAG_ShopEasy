# ShopEasy – RAG-Based Intelligent Customer Support Chatbot (Spring Boot + FastAPI + React)

This project integrates the **ShopEasy RAG-Based Intelligent Customer Support Chatbot** directly into the existing **Task Management** Spring Boot + React application.

## Architecture

1. **React Frontend (`frontend/`, Port 3000)**:
   - Built with React, Tailwind CSS, and Axios.
   - **Customer Chat (`ChatPage`)**: Interactive customer support chatbot with suggested questions, conversation history, clear conversation button, loading indicators, source citations (document name, page/section, excerpt), and clearly labeled retrieval similarity scores.
   - **Policy Admin (`AdminPage`)**: Upload `.pdf`, `.docx`, or `.txt` policy documents, inspect chunk counts & status, prevent duplicate ingestion, and remove documents from the FAISS vector index.
   - **Tasks & Account (`TaskManagementPage`)**: Preserves the Spring Boot + MySQL User Auth (`Login`, `Signup`) and Task Management workflows.

2. **Spring Boot Backend (`src/main/java/...`, Port 8080)**:
   - Existing Auth (`/user`, `/user/login`) and Task Management (`/api/users`, `/api/tasks`) APIs backed by MySQL.
   - Integrated `RagProxyController` exposing `/api/health`, `/api/documents`, `/api/documents/upload`, `/api/documents/{documentId}`, and `/api/chat`, forwarding requests to the FastAPI RAG microservice.

3. **Python FastAPI RAG Microservice (`rag-backend/`, Port 8000)**:
   - **Document Processing**: Extracts text from PDF (`pypdf`), DOCX (`python-docx`), and TXT files with page/section metadata, duplicate SHA-256 & filename prevention, and sentence-aware overlapping chunking.
   - **Embeddings & Vector Store**: Encodes chunks and queries using `sentence-transformers/all-MiniLM-L6-v2` (L2-normalized) and persists vectors in **FAISS** (`IndexFlatIP`) alongside JSON metadata and embeddings (`rag-backend/data/faiss_index/`). Deleting a document cleanly rebuilds FAISS so deleted entries are never retrievable.
   - **Strict Grounding & Hallucination Prevention**:
     - Configurable cosine similarity threshold (`SIMILARITY_THRESHOLD=0.38`) + key-concept coverage validation.
     - Prompt-injection detection & sanitization.
     - Inter-document conflict detection.
     - Backend post-generation verification enforcing exact `"Information not found."` fallback whenever evidence is missing, insufficient, or conflicting.
   - **Configurable LLM**: Configured via `rag-backend/.env` (`LLM_PROVIDER=auto|openai|gemini|ollama|extractive`). Uses OpenAI-compatible API, Gemini API, or Ollama when configured, and falls back to strict grounded extractive synthesis when no external LLM key is provided.

## Demonstration Policy Documents

Located in `rag-backend/data/policies/samples/` (auto-indexed on first startup):
- `ShopEasy_Refund_Policy.pdf`
- `ShopEasy_Return_and_Replacement_Policy.docx`
- `ShopEasy_Delivery_and_Shipping_Policy.txt`
- `ShopEasy_Order_Cancellation_Policy.txt`
- `ShopEasy_Warranty_Policy.docx`
- `ShopEasy_Payment_and_Transaction_Policy.txt`

> Note: All sample policy documents are explicitly labeled as demonstration policies created for testing this RAG system.

## Setup & Running Instructions

### 1. Start Python FastAPI RAG Backend (Port 8000)

```powershell
cd rag-backend
pip install -r requirements.txt
copy .env.example .env
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 2. Start Spring Boot Backend (Port 8080)

Ensure MySQL is running on `localhost:3306` with database `taskmanagement` (see `src/main/resources/application.properties`).

```powershell
mvn spring-boot:run
```

### 3. Start React Frontend (Port 3000)

```powershell
cd frontend
npm install
npm start
```

## REST API Endpoints

- `GET /api/health` — Backend, embedding model, and FAISS index readiness.
- `POST /api/documents/upload` — Upload and index PDF, DOCX, or TXT policy document.
- `GET /api/documents` — List indexed documents and chunk counts.
- `DELETE /api/documents/{document_id}` — Delete a document and rebuild FAISS index.
- `POST /api/chat` — Ask a customer support question and receive grounded answer + sources.
- `POST /user`, `POST /user/login`, `GET/POST /api/users`, `GET/POST/PUT/DELETE /api/tasks` — Existing Spring Boot endpoints.

## Running RAG Tests

```powershell
cd rag-backend
python -m unittest discover -s tests -v
```
