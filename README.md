# Multimodal RAG – PDF Chat & Viewer

A **Retrieval-Augmented Generation (RAG)** application for querying PDFs. Upload a PDF, partition it into structured elements (text, tables, images), chunk by semantic sections, index with vector embeddings, and chat with answers grounded in the document. The UI shows the PDF with highlighted chunks and scrolls to the page of retrieved content.

## Features

- **PDF parsing** – Partition PDFs into elements (text, tables, images) with coordinates via [Unstructured](https://unstructured.io/) (API or cached JSON).
- **Semantic chunking** – Chunk by title/section using Unstructured’s `chunk_by_title` with configurable size and overlap.
- **Multimodal support** – Handles text, tables, and images; table/image summarization hooks are in place for semantic descriptions.
- **Vector search** – FAISS + OpenAI embeddings (`text-embedding-3-small`) for similarity search over chunks.
- **Chat** – GPT-4o answers questions using only retrieved chunks; no external knowledge.
- **PDF viewer** – Renders pages with PyMuPDF; shows element bounding boxes and highlights retrieved chunks (green = retrieved, red = other chunks).
- **Streamlit UI** – Sidebar for chunk settings and pipeline steps; main area: PDF viewer + chat panel.

## Tech Stack

- **UI:** Streamlit  
- **PDF:** PyMuPDF (fitz), Unstructured (partitioning & chunking)  
- **Embeddings & LLM:** LangChain, OpenAI (embeddings + ChatOpenAI)  
- **Vector store:** FAISS (in-memory), LangChain FAISS integration  

## Prerequisites

- **Python** ≥ 3.14  
- **API keys:**  
  - `OPENAI_API_KEY` – for embeddings and chat  
  - `UNSTRUCTURED_API_KEY` – if using Unstructured API for PDF partitioning (see [Environment variables](#environment-variables))

## Installation

1. Clone or download the project and go to the project root:

   ```bash
   cd mutimodal-rag
   ```

2. Create a virtual environment (recommended):

   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   # source .venv/bin/activate   # macOS/Linux
   ```

3. Install dependencies (e.g. with [uv](https://github.com/astral-sh/uv) or pip):

   ```bash
   uv sync
   # or: pip install -e .
   ```

4. Copy `.env.example` to `.env` (if present) and set your API keys (see below).

## Environment Variables

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=sk-...
UNSTRUCTURED_API_KEY=...   # Optional; required only if using Unstructured API for partitioning
```

- **OPENAI_API_KEY** – Required for embeddings and chat.  
- **UNSTRUCTURED_API_KEY** – Required when partitioning PDFs via Unstructured API. If you use cached element JSON only, this is optional.

## Usage

1. Start the app:

   ```bash
   streamlit run main.py
   ```

2. In the **sidebar**:
   - **Upload PDF** – Choose a PDF file.
   - **Chunk configuration** – Adjust chunk size, overlap, “combine text under N chars”, and “force new chunk after N chars” if needed.
   - Run the pipeline in order:
     1. **Partition PDF** – Parse the PDF into elements (or load from cache).
     2. **Chunk Elements** – Build text + optional multimodal chunks.
     3. **Build Vector Index** – Index chunks with FAISS.

3. **Main area**:
   - **Left** – PDF viewer with element/chunk boxes; after a query, the view scrolls to the first retrieved chunk’s page and highlights retrieved chunks in green.
   - **Right** – Chat: ask questions about the document; answers use only retrieved context. Use **New Chat** to clear history and highlights.

4. **Pipeline status** in the sidebar shows: Partitioned ✓ / Chunked ✓ / Indexed ✓.

## Project Structure

```
mutimodal-rag/
├── main.py              # Streamlit app: upload, pipeline buttons, PDF viewer, chat
├── pyproject.toml       # Project and dependencies
├── README.md
├── src/
│   ├── doc_parsing.py   # PDF partitioning (Unstructured API / cached JSON)
│   ├── chunking.py      # Title-based chunking, table/image handling, orig_elements encoding
│   ├── vectorstore.py   # FAISS + OpenAI embeddings, add_documents, search
│   ├── embeddings.py    # OpenAI embedding wrapper
│   ├── generation.py    # ChatOpenAI (GPT-4o) for answers
│   ├── utils.py         # chunk_to_openai_message (multimodal message builder)
│   ├── table_summarizer.py
│   └── image_summarizer.py
├── parsed_output/       # Cached partition results (*_elements.json)
└── static/              # Optional static assets / sample JSON
```

## How It Works

1. **Partition** – PDF is sent to Unstructured (or loaded from `parsed_output/`). Output is a list of elements (text, Table, Image, etc.) with metadata (page, coordinates, `text_as_html` for tables, base64 for images).
2. **Chunk** – Elements are chunked by title with configurable limits. Each chunk keeps `orig_elements` (base64+zlib) for later decoding. Tables and images can be turned into extra documents (summaries) for the index.
3. **Index** – All chunks (and optional multimodal docs) are embedded and added to FAISS. A retriever returns top‑k similar chunks for a query.
4. **Chat** – User query is run against the retriever; retrieved chunks are converted to an OpenAI-style message (text + optional images). GPT-4o is prompted to answer only from that context. Chunk IDs are used to highlight boxes in the PDF viewer and to scroll to the first retrieved page.

## Configuration (sidebar)

| Setting                     | Description                                      |
|----------------------------|--------------------------------------------------|
| Chunk Size                 | Max characters per chunk (default 1000)          |
| Chunk Overlap              | Overlap between chunks (default 200)             |
| Combine Text Under N Chars | Merge small elements (default 200)              |
| Force New Chunk After N Chars | Split after this many chars (default 1500)  |
| Viewer height (px)         | Height of PDF and chat panels                    |

## License

See repository for license information.
