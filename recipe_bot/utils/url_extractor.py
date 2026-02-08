"""Extract Notion URLs from Claude CLI output."""
import re


def extract_notion_url(text: str) -> str | None:
    """Extract Notion page URL from text output.

    Args:
        text: Output text from Claude CLI

    Returns:
        Notion URL if found, None otherwise
    """
    urls = re.findall(r'https://www\.notion\.so/[^\s\)]+', text)
    return urls[-1] if urls else None
