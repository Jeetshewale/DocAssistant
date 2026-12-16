from docassist.tools.registry import tool


@tool()
def reverse_text(text: str) -> str:
    """Reverse a piece of text, character by character."""
    return text[::-1]
