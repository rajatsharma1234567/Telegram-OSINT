"""Input validation and deterministic keyword matching."""

MAX_KEYWORDS = 20
MAX_KEYWORD_LENGTH = 64


def parse_keywords(raw: str) -> list[str]:
    if len(raw) > 2000:
        raise ValueError("Keyword input is too long")
    keywords = [part.strip().casefold() for part in raw.split(",") if part.strip()]
    keywords = list(dict.fromkeys(keywords))
    if not keywords:
        raise ValueError("Enter at least one keyword")
    if len(keywords) > MAX_KEYWORDS:
        raise ValueError(f"Enter no more than {MAX_KEYWORDS} keywords")
    if any(len(keyword) > MAX_KEYWORD_LENGTH for keyword in keywords):
        raise ValueError(f"Each keyword must be {MAX_KEYWORD_LENGTH} characters or fewer")
    return keywords


def find_matches(text: str, keywords: list[str]) -> list[str]:
    normalized_text = text.casefold()
    return [keyword for keyword in keywords if keyword in normalized_text]
