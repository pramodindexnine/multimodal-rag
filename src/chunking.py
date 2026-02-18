from unstructured.chunking.title import chunk_by_title
from langchain_core.documents import Document
from unstructured.staging.base import dict_to_elements

from .table_summarizer import table_html_to_semantic_description
from .image_summarizer import image_to_semantic_description
import base64
import zlib
import json

def preprocess_elements(elements):
    processed = []

    for el in elements:
        el_type = el.get("type")

        # if el_type in ["Header", "Footer"]:
        #     continue

        if el_type == "Table":
            html = el.get("metadata", {}).get("text_as_html")
            if html:
                el["text"] = html

        text = el.get("text", "")
        if text and text.strip():
            processed.append(el)

    return processed




_decode_cache = {}

def decode_orig_elements(encoded_str):
    if encoded_str in _decode_cache:
        return _decode_cache[encoded_str]

    decoded = base64.b64decode(encoded_str)
    decompressed = zlib.decompress(decoded)
    parsed = json.loads(decompressed)

    _decode_cache[encoded_str] = parsed
    return parsed


def chunk_elements_by_title(elements,
                            combine_text_under_n_chars=500,
                            max_characters=3000,
                            new_after_n_chars=1000,
                            overlap=0):
    elements = preprocess_elements(elements)
    elements = dict_to_elements(elements)
    chunks = chunk_by_title(
        elements=elements,
        combine_text_under_n_chars=combine_text_under_n_chars,
        max_characters=max_characters,
        new_after_n_chars=new_after_n_chars,
        overlap=overlap,
    )
    print(f"Generated {len(chunks)} chunks from {len(elements)} elements.")
    documents = []
    mutimodal_documents = []
    
    for chunk in chunks:
        chunk = chunk.to_dict()
        # Main chunk
        documents.append(
            Document(
                page_content=chunk.get("text", ""),
                metadata={
                    **chunk.get("metadata", {}),
                    "text": chunk.get("text", ""),
                    "chunk_id": chunk.get("element_id")
                }
            )
        )
        org_elements = chunk.get("metadata", {}).get("orig_elements")
        if not org_elements:
            continue

        try:
            decoded_elements = decode_orig_elements(org_elements)
        except Exception:
            continue

        for el in decoded_elements:
            el_type = el.get("type")

            try:
                if el_type == "Table":
                    print("Processing a table element...")
                    html = el.get("metadata", {}).get("text_as_html", "")
                    if html:
                        summary ="table caption" # table_html_to_semantic_description(html)
                        mutimodal_documents.append(
                            Document(
                                page_content=summary,
                                metadata={
                                    **chunk.get("metadata", {}),
                                    "text": chunk.get("text", ""),
                                    "chunk_id": chunk.get("element_id")
                                }
                            )
                        )

                if el_type == "Image":
                    print("Processing an image element...")
                    image_data = el.get("metadata", {}).get("image_base64")
                    image_mime_type = el.get("metadata", {}).get('image_mime_type')
                    if image_data:
                        summary = "image cpatipn" #image_to_semantic_description(image_data, image_mime_type)
                        mutimodal_documents.append(
                            Document(
                                page_content=summary,
                                metadata={
                                    **chunk.get("metadata", {}),
                                    "text": chunk.get("text", ""),
                                    "chunk_id": chunk.get("element_id")
                                }
                            )
                        )
            except Exception:
                continue

    return documents, mutimodal_documents


# file_Path = r"C:\Users\Pramod.Pachpule\Downloads\pramod\mutimodal-rag\parsed_output\WP-PUBLIC-Peru-2017_elements.json"
# with open(file_Path, "r") as f:
#     elements = json.load(f)

# from unstructured.staging.base import dict_to_elements
# elements_un = dict_to_elements(elements)

# docs = chunk_elements_by_title(elements)
# print(f"Total documents created: {len(docs)}")

# def safe_documents_to_json(docs: list[Document]) -> list[dict]:
#     return [
#         {
#             "page_content": doc.page_content,
#             "metadata": doc.metadata
#         }
#         for doc in docs
#     ]

# doc_data = safe_documents_to_json(docs)
# with open("final_docs.json", "w") as f:
#     json.dump(doc_data, f, ensure_ascii=False, indent=2, default=str)