from .generation import Generation


def image_to_semantic_description(image_base64: str, image_mime_type:str) -> str:
    gen = Generation(model="gpt-4o-mini", temperature=0)

    messages = [
        {
            "role": "assistant",
            "content": (
                "You generate concise, searchable semantic descriptions "
                "of document images for vector search."
            ),
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        "Describe the meaning of this image.\n"
                        "• Explain what it shows and why it matters\n"
                        "• Mention charts, diagrams, or tables if present\n"
                        "• Include entities, metrics, and trends\n"
                        "• Ignore layout and decorative elements\n"
                        "• Be understandable without seeing the image\n"
                        "Limit to 3–5 sentences."
                    ),
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{image_mime_type};base64,{image_base64}"
                    },
                },
            ],
        },
    ]

    return gen.generate_response(messages)