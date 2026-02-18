from .generation import Generation
def table_html_to_semantic_description(table_html: str) -> str:
    gen = Generation(
        model="gpt-4o-mini",
        temperature=0.0
    )

    messages = [
        {
            "role": "assistant",
            "content": (
                "You convert HTML tables into concise, searchable semantic descriptions "
                "for vector databases. Focus on meaning, not structure."
            ),
        },
        {
            "role": "user",
            "content": (
                "Given the following HTML table:\n\n"
                f"{table_html}\n\n"
                "Write a semantic description that:\n"
                "• Explains what the table represents\n"
                "• Mentions entities, metrics, time ranges, and units\n"
                "• Highlights important trends or comparisons\n"
                "• Is understandable without seeing the table\n"
                "• Avoids HTML or raw cell listings\n"
                "Limit to 3–6 sentences."
            ),
        },
    ]
    
    return gen.generate_response(messages)
