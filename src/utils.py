from src.chunking import decode_orig_elements


def chunk_to_openai_message(chunks, role="user"):
    """
    Convert multiple Unstructured chunks into OpenAI-compatible format.
    """

    content = []
    current_modality = None
    text_buffer = []
    image_buffer = []
    has_image = False

    def flush_text():
        nonlocal text_buffer
        if text_buffer:
            content.append({
                "type": "text",
                "text": "\n\n".join(text_buffer)
            })
            text_buffer = []

    def flush_images():
        nonlocal image_buffer
        if image_buffer:
            for img in image_buffer:
                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": img
                    }
                })
            image_buffer = []

    # 🔁 Process chunks
    for chunk in chunks:
        encoded = chunk.metadata.get("orig_elements")
        if not encoded:
            continue

        elements = decode_orig_elements(encoded)

        for element in elements:
            element_type = element.get("type", "").lower()
            metadata = element.get("metadata", {})

            # TEXT (Unstructured element types that carry readable text)
            if element_type in [
                "narrativetext",
                "uncategorizedtext",
                "title",
                "header",
                "footer",
                "text",
                "listitem",
                "caption",
                "figurecaption",
                "formkeysvalues",
                "codesnippet",
                "formula",
                "address",
                "emailaddress",
                "compositeelement",
                "table",
            ]:
                text = element.get("text", "").strip()
                if element_type == "table":
                    text = metadata.get("text_as_html", "").strip() or text
                if text:
                    if current_modality == "image":
                        flush_images()

                    current_modality = "text"
                    text_buffer.append(text)

            # IMAGE
            elif element_type == "image":
                image_base64 = metadata.get("image_base64")
                if image_base64:
                    has_image = True

                    if current_modality == "text":
                        flush_text()

                    current_modality = "image"
                    mime_type = metadata.get("image_mime_type", "image/jpeg")

                    image_buffer.append(
                        f"data:{mime_type};base64,{image_base64}"
                    )

    # Final flush
    flush_text()
    flush_images()

    # If only text → simple format
    if not has_image:
        return {
            "role": role,
            "content": "\n\n".join(
                item["text"] for item in content if item["type"] == "text"
            )
        }

    # If multimodal
    return {
        "role": role,
        "content": content
    }
