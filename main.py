import hashlib
import io
import tempfile

import fitz  # PyMuPDF
from PIL import Image, ImageDraw
import streamlit as st
import streamlit.components.v1 as components

from src.doc_parsing import partition_pdf
from src.chunking import chunk_elements_by_title
from src.chunking import decode_orig_elements
from src.vectorstore import VectorStore
from src.generation import Generation
from src.utils import chunk_to_openai_message


# =========================================================
# CONFIG 
# =========================================================

st.set_page_config(page_title="PDF RAG Viewer", layout="wide")

# =========================================================
# SESSION STATE
# =========================================================

def init_session():
    defaults = {
        "elements": [],
        "chunks": [],
        "highlighted_chunks": [],
        "chat_history": [],
        "last_retrieved_chunks": [],
        "scroll_to_page": None,
        "vectorstore_ready": False,
        "pdf_processed": False,
        "pdf_bytes": None,
        "page_images": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


init_session()

if "vectorStore" not in st.session_state:
    st.session_state.vectorStore = VectorStore()

if "generation" not in st.session_state:
    st.session_state.generation = Generation()

vectorStore = st.session_state.vectorStore
generation = st.session_state.generation


def chat_response(query, context_chunks):
    
    context_str = chunk_to_openai_message(context_chunks)
    prompt = [
        {
        "role": "system",
        "content": (
            "You are a helpful assistant. "
            "Answer the user's question strictly using ONLY the provided context. "
            "If the answer is not present in the context, respond with: "
            "'The answer is not available in the provided context.' "
            "Do not add any external knowledge."
        )
        },
        {**context_str},
        {"role": "user", "content": f"QUERY: {query}" }
    ]
    response = generation.generate_response(prompt)
    return response


def render_pdf_with_pymupdf(pdf_path):
    images = []

    try:
        doc = fitz.open(pdf_path)

        for page in doc:
            pix = page.get_pixmap(dpi=150)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            images.append(img)

        doc.close()

    except Exception as e:
        st.error(f"Render error: {e}")

    return images


def get_file_hash(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()


# =========================================================
# SIDEBAR
# =========================================================

st.sidebar.title("⚙️ Chunk Configuration")

chunk_size = st.sidebar.slider("Chunk Size", 200, 3000, 1000, 100)
chunk_overlap = st.sidebar.slider("Chunk Overlap", 0, 500, 200, 50)

combine_text_under_n_chars = st.sidebar.slider(
    "Combine Text Under N Chars",
    0, 1000, 200, 50
)

new_after_n_chars = st.sidebar.slider(
    "Force New Chunk After N Chars",
    0, 5000, 1500, 100
)

st.sidebar.divider()

viewer_height_px = st.sidebar.slider("Viewer height (px)", 450, 1400, 900, 50)

uploaded_file = st.sidebar.file_uploader("Upload PDF", type=["pdf"])

if uploaded_file is not None:

    file_bytes = uploaded_file.getvalue()
    file_hash = get_file_hash(file_bytes)

    if st.session_state.get("current_file_hash") != file_hash:

        st.session_state.current_file_hash = file_hash
        st.session_state.pdf_bytes = file_bytes

        # Create temp file only once
        tmp_file = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf"
        )

        tmp_file.write(file_bytes)
        tmp_file.flush()
        tmp_file.close()   # 👈 VERY IMPORTANT on Windows

        st.session_state.pdf_path = tmp_file.name

        # Render pages immediately
        try:
            pages = render_pdf_with_pymupdf(st.session_state.pdf_path)
            st.session_state.page_images = pages

            # Reset processing state
            st.session_state.pdf_processed = False
            st.session_state.vectorstore_ready = False
            st.session_state.chunks = []
            st.session_state.highlighted_chunks = []
            st.session_state.chat_history = []

        except Exception as e:
            st.error(f"PDF rendering failed: {e}")

# =========================================================
# PROCESS STEPS (SEPARATED)
# =========================================================

# 1️⃣ Partition
if st.sidebar.button("📄 Partition PDF"):

    if not st.session_state.get("pdf_path"):
        st.warning("Upload a PDF first.")
    else:
        with st.spinner("Partitioning PDF..."):
            _, elements = partition_pdf(st.session_state.pdf_path)

        st.session_state.elements = elements
        st.session_state.pdf_processed = True
        st.session_state.chunks = []
        st.session_state.vectorstore_ready = False

        st.success("PDF Partitioned Successfully!")

# 2️⃣ Chunk
if st.sidebar.button("✂️ Chunk Elements"):

    if not st.session_state.elements:
        st.warning("Partition the PDF first.")
    else:
        with st.spinner("Chunking..."):

            chunks, multimodal_chunks = chunk_elements_by_title(
                st.session_state.elements,
                combine_text_under_n_chars,
                chunk_size,
                new_after_n_chars,
                chunk_overlap,
            )

        st.session_state.chunks = chunks + multimodal_chunks
        st.session_state.vectorstore_ready = False
        st.success(f"{len(chunks)} Chunks Created!")

# 3️⃣ Vector Index
if st.sidebar.button("🧠 Build Vector Index"):

    if not st.session_state.chunks:
        st.warning("Chunk the PDF first.")
    else:
        with st.spinner("Building Vector Store..."):
            vectorStore.add_documents(
                st.session_state.chunks
            )
            st.session_state.vectorstore_ready = True
        st.success("Vector Store Ready!")


st.sidebar.markdown("### 🧭 Pipeline Status")
st.sidebar.write("Partitioned:", bool(st.session_state.elements))
st.sidebar.write("Chunked:", bool(st.session_state.chunks))
st.sidebar.write("Indexed:", st.session_state.vectorstore_ready)

# =========================================================
# MAIN LAYOUT
# =========================================================

# Reduce gap above PDF Viewer and Chat (Streamlit's default top padding)
st.markdown("""
<style>
    .stAppViewBlockContainer { padding-top: 1rem; }
    .main .block-container { padding-top: 1rem; }
</style>
""", unsafe_allow_html=True)

col1, col2 = st.columns([1.2, 1])


with col1:
    st.header("📄 PDF Viewer")

    if st.session_state.page_images:
        # Keep PDF scrolling inside this panel so the chat column doesn't move.
        with st.container(height=viewer_height_px, border=True):
            pages = st.session_state.page_images
            doc = fitz.open(st.session_state.pdf_path)

            for page_index, img_original in enumerate(pages):

                page = doc[page_index]
                page_number = page_index + 1  # metadata is 1-based

                # Anchor used for "jump to first retrieved chunk"
                st.markdown(
                    f'<div id="pdf-page-{page_number}"></div>',
                    unsafe_allow_html=True
                )

                img = img_original.copy()
                draw = ImageDraw.Draw(img)

                page_width = page.rect.width
                page_height = page.rect.height
                img_width, img_height = img.size

                # ✅ Plot individual elements only before chunking (after Partition PDF, before Chunk Elements)
                if st.session_state.elements and not st.session_state.chunks:
                    page_elements = [
                        el for el in st.session_state.elements
                        if isinstance(el, dict)
                        and el.get("metadata", {}).get("page_number") == page_number
                    ]
                    for el in page_elements:
                        coords = el.get("metadata", {}).get("coordinates", {})
                        points = coords.get("points", [])
                        if not points:
                            continue
                        all_x = [p[0] for p in points]
                        all_y = [p[1] for p in points]
                        x0, y0 = min(all_x), min(all_y)
                        x1, y1 = max(all_x), max(all_y)
                        layout_width = coords.get("layout_width")
                        layout_height = coords.get("layout_height")
                        if not layout_width or not layout_height:
                            continue
                        scale_x = page_width / layout_width
                        scale_y = page_height / layout_height
                        pdf_x0, pdf_x1 = x0 * scale_x, x1 * scale_x
                        pdf_y0, pdf_y1 = y0 * scale_y, y1 * scale_y
                        img_scale_x = img_width / page_width
                        img_scale_y = img_height / page_height
                        img_x0 = pdf_x0 * img_scale_x
                        img_x1 = pdf_x1 * img_scale_x
                        img_y0 = pdf_y0 * img_scale_y
                        img_y1 = pdf_y1 * img_scale_y
                        draw.rectangle(
                            (img_x0, img_y0, img_x1, img_y1),
                            outline="blue",
                            width=1,
                        )

                # ✅ Chunk highlights for this page (after Chunk Elements)
                page_chunks = [
                    ch for ch in st.session_state.chunks
                    if ch.metadata.get("page_number") == page_number
                ]

                for ch in page_chunks:
                    encoded = ch.metadata.get("orig_elements")
                    if not encoded:
                        continue

                    org_elements = decode_orig_elements(encoded)

                    # ---- Group elements by their actual page ----
                    elements_by_page = {}

                    for el in org_elements:
                        el_page = el.get("metadata", {}).get("page_number")

                        if el_page is None:
                            continue

                        elements_by_page.setdefault(el_page, []).append(el)

                    # ---- Only draw elements belonging to current page ----
                    if page_number not in elements_by_page:
                        continue

                    page_elements = elements_by_page[page_number]

                    all_x, all_y = [], []

                    for el in page_elements:
                        coords = el.get("metadata", {}).get("coordinates", {})
                        points = coords.get("points", [])

                        for x, y in points:
                            all_x.append(x)
                            all_y.append(y)

                    if not all_x:
                        continue

                    # Layout bbox
                    x0, y0 = min(all_x), min(all_y)
                    x1, y1 = max(all_x), max(all_y)

                    coords0 = page_elements[0]["metadata"]["coordinates"]
                    layout_width = coords0["layout_width"]
                    layout_height = coords0["layout_height"]

                    # Layout → PDF
                    scale_x = page_width / layout_width
                    scale_y = page_height / layout_height

                    pdf_x0 = x0 * scale_x
                    pdf_x1 = x1 * scale_x
                    pdf_y0 = y0 * scale_y
                    pdf_y1 = y1 * scale_y

                    # PDF → Image
                    img_scale_x = img_width / page_width
                    img_scale_y = img_height / page_height

                    img_x0 = pdf_x0 * img_scale_x
                    img_x1 = pdf_x1 * img_scale_x
                    img_y0 = pdf_y0 * img_scale_y
                    img_y1 = pdf_y1 * img_scale_y

                    chunk_id = ch.metadata.get("chunk_id")

                    if chunk_id in st.session_state.highlighted_chunks:
                        color = "green"
                        width = 4
                    else:
                        color = "red"
                        width = 2

                    draw.rectangle(
                        (img_x0, img_y0, img_x1, img_y1),
                        outline=color,
                        width=width
                    )

                st.image(img, width="stretch")
                st.divider()

            doc.close()

            # If the chat just retrieved chunks, jump PDF to the first chunk page.
            target_page = st.session_state.get("scroll_to_page")
            if target_page:
                components.html(
                    f"""
                    <script>
                      const targetId = "pdf-page-{int(target_page)}";
                      function tryScroll(remaining) {{
                        const el = window.parent?.document?.getElementById(targetId);
                        if (el) {{
                          el.scrollIntoView({{ behavior: "smooth", block: "start" }});
                          return;
                        }}
                        if (remaining > 0) setTimeout(() => tryScroll(remaining - 1), 150);
                      }}
                      tryScroll(25);
                    </script>
                    """,
                    height=0,
                )
                st.session_state.scroll_to_page = None




# =========================================================
# RIGHT PANEL – CHAT
# =========================================================


with col2:
    st.header("💬 PDF Chat")

    if st.button("🆕 New Chat"):
        st.session_state.chat_history = []
        st.session_state.highlighted_chunks = []
        st.session_state.last_retrieved_chunks = []
        st.session_state.scroll_to_page = None
        st.rerun()

    # Keep the input always visible (no need to scroll to type).
    prompt = st.chat_input("Ask a question about the PDF")
    if prompt:
        if not st.session_state.vectorstore_ready:
            st.warning("Please process the PDF first.")
        else:
            st.session_state.chat_history.append({
                "role": "user",
                "content": prompt
            })

            try:
                with st.spinner("Searching and generating response…"):
                    retrieved_chunks = vectorStore.search(prompt)
                    st.session_state.highlighted_chunks = [
                        ch.metadata.get("chunk_id") for ch in retrieved_chunks
                    ]
                    st.session_state.last_retrieved_chunks = retrieved_chunks
                    # Jump PDF viewer to the first retrieved chunk page.
                    if retrieved_chunks:
                        first_page = retrieved_chunks[0].metadata.get("page_number")
                        if first_page is None:
                            first_page = 1
                        st.session_state.scroll_to_page = first_page
                    response = chat_response(prompt, retrieved_chunks)

                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": response
                })
            except Exception as e:
                st.session_state.last_retrieved_chunks = []
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": "Sorry, I couldn't generate a response. Please try again."
                })
                st.error(f"Error: {e}")

            st.rerun()

    # Keep chat transcript in a fixed-height scroll area so the page doesn't scroll.
    with st.container(height=viewer_height_px, border=True):
        if not st.session_state.vectorstore_ready:
            st.info(
                "Process the PDF first: **Partition** → **Chunk** → **Build Vector Index** in the sidebar, then you can ask questions here."
            )

        if not st.session_state.chat_history:
            with st.chat_message("assistant"):
                st.write(
                    "Ask anything about the PDF. I'll use the indexed chunks to answer. Try: "
                    "_What is this document about?"
                )

        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        if st.session_state.get("last_retrieved_chunks"):
            chunks = st.session_state.last_retrieved_chunks
            with st.expander(f"🔍 Retrieved Chunks ({len(chunks)})"):
                for chunk in chunks:
                    st.write(f"**Chunk ID:** {chunk.metadata.get('chunk_id')}")
                    st.write(f"**Page:** {chunk.metadata.get('page_number')}")
                    st.write(chunk.page_content)
                    st.divider()


