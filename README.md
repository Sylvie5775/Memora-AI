# MEMORA AI (Simplified Prototype)

A lightweight, working personal knowledge assistant built with **Python**, **Streamlit**, **PyPDF2**, **SQLite**, and **TF-IDF / cosine similarity**, with optional **Gemini** or **OpenAI** API support and automatic offline fallback.

## Features
1. **Save Notes** — Create, search, edit, and delete personal notes stored in SQLite (`memora.db`).
2. **Upload PDFs** — Upload PDF files, extract text using `PyPDF2`, and save them to your knowledge base.
3. **Ask AI** — Ask questions about your notes and PDFs using TF-IDF + cosine similarity retrieval, answered locally or via an LLM API.
4. **Generate Summaries** — Create Short, Medium, or Detailed summaries of individual notes, PDFs, or all saved content.

## How to Run
```powershell
cd C:\Users\ayush\.gemini\antigravity\scratch\memora-ai
.\.venv\Scripts\python.exe -m streamlit run app.py
```

## Running Tests
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
