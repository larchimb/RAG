import re
from typing import List

WORD_RE = re.compile(r"[A-Za-z0-9_]+")
CAMEL_RE = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|[0-9]+")
STOPWORDS = frozenset({
    "about", "all", "also", "am", "an", "and", "any", "are", "as", "at",
    "be", "been", "being", "but", "by", "can", "could", "did", "do",
    "does", "doing", "done", "each", "else", "for", "from", "had", "has",
    "have", "he", "her", "here", "his", "how", "i", "if", "in", "into",
    "is", "it", "its", "just", "may", "me", "might", "more", "most",
    "must", "my", "no", "not", "of", "on", "only", "or", "other", "our",
    "own", "same", "self", "shall", "she", "should", "so", "some",
    "such", "than", "that", "the", "their", "them", "then", "there",
    "these", "they", "this", "those", "to", "too", "very", "was", "we",
    "were", "what", "when", "where", "which", "who", "whom", "whose",
    "why", "will", "with", "would", "you", "your",
})


def tokenize(text: str) -> List[str]:
    """Turn a text into lowercase tokens for BM25, keeping full identifiers"""
    tokens: List[str] = []
    for word in WORD_RE.findall(text):
        parts = split_identifier(word)
        if len(parts) > 1:
            parts.append(word)
        tokens.extend(part.lower() for part in parts)
    return tokens


def split_identifier(word: str) -> List[str]:
    """Split a snake_case or camelCase identifier into its parts"""
    parts: List[str] = []
    for piece in word.split("_"):
        parts.extend(CAMEL_RE.findall(piece))
    return parts
