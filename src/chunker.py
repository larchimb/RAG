import ast
import re
import warnings
from abc import ABC, abstractmethod
from typing import List, Literal, Optional, Tuple

from .models import Chunk

HEADING_RE = re.compile(r"#{1,6}\s")
LINE_BREAK_RE = re.compile(r"\n")
SEPARATORS = ["\n\n", "\n", " "]
MIN_CHUNK_SIZE = 100
MAX_ALLOWED_CHUNK_SIZE = 2000

Span = Tuple[int, int]
ChunkType = Literal["doc", "code"]


class Chunker(ABC):
    """Common tools to cut a file into chunks of at most max_chunk_size"""

    chunk_type: ChunkType

    def __init__(self, max_chunk_size: int = 2000) -> None:
        """Store the maximum chunk size"""
        is_integer = isinstance(max_chunk_size, int)
        if isinstance(max_chunk_size, bool) or not is_integer:
            raise ValueError("max_chunk_size must be an integer")
        if not 1 <= max_chunk_size <= MAX_ALLOWED_CHUNK_SIZE:
            raise ValueError(
                f"max_chunk_size must be between 1 and "
                f"{MAX_ALLOWED_CHUNK_SIZE}"
            )
        self.max_chunk_size = max_chunk_size

    @abstractmethod
    def chunk(self, file_path: str, content: str) -> List[Chunk]:
        """Split the content of one file into chunks"""

    def _split_span(
        self, content: str, start: int, end: int, separators: List[str]
    ) -> List[Span]:
        """Cut content[start:end] in spans of at most max_chunk_size"""
        size = self.max_chunk_size
        if end - start <= size:
            return [(start, end)]
        if not separators:
            return [(i, min(i + size, end)) for i in range(start, end, size)]
        pieces = self._cut_after(content, start, end, separators[0])
        return self._group_pieces(content, pieces, separators[1:])

    @staticmethod
    def _cut_after(content: str, start: int, end: int, sep: str) -> List[Span]:
        """Cut content[start:end] after each separator, without losing text"""
        pieces: List[Span] = []
        position = start
        while position < end:
            index = content.find(sep, position, end)
            if index == -1:
                pieces.append((position, end))
                break
            pieces.append((position, index + len(sep)))
            position = index + len(sep)
        return pieces

    def _group_pieces(
        self, content: str, pieces: List[Span], separators: List[str]
    ) -> List[Span]:
        """Group following pieces while they fit, split the too big ones"""
        size = self.max_chunk_size
        spans: List[Span] = []
        if not pieces:
            return spans
        current_start = current_end = pieces[0][0]
        for piece_start, piece_end in pieces:
            if piece_end - current_start <= size:
                current_end = piece_end
                continue
            if current_end > current_start:
                spans.append((current_start, current_end))
            if piece_end - piece_start > size:
                spans.extend(self._split_span(
                    content, piece_start, piece_end, separators
                ))
                current_start = current_end = piece_end
            else:
                current_start, current_end = piece_start, piece_end
        if current_end > current_start:
            spans.append((current_start, current_end))
        return spans

    def _merge_small(self, content: str, spans: List[Span]) -> List[Span]:
        """Glue each span under MIN_CHUNK_SIZE to a neighbour if it fits"""
        merged: List[Span] = []
        for start, end in spans:
            if merged:
                last_start, last_end = merged[-1]
                small = len(content[start:end].strip()) < MIN_CHUNK_SIZE
                last_small = (
                    len(content[last_start:last_end].strip()) < MIN_CHUNK_SIZE
                )
                fits = end - last_start <= self.max_chunk_size
                if (small or last_small) and fits:
                    merged[-1] = (last_start, end)
                    continue
            merged.append((start, end))
        return merged

    def _make_chunks(
        self, file_path: str, content: str, spans: List[Span]
    ) -> List[Chunk]:
        """Trim each span and turn the non empty ones into Chunk models"""
        chunks: List[Chunk] = []
        for span in spans:
            trimmed = self._trim(content, span)
            if trimmed is None:
                continue
            first, last = trimmed
            chunks.append(Chunk(
                file_path=file_path,
                first_character_index=first,
                last_character_index=last,
                type=self.chunk_type,
                text=content[first:last],
            ))
        return chunks

    @staticmethod
    def _trim(content: str, span: Span) -> Optional[Span]:
        """Remove the whitespace around a span, None if nothing is left"""
        first, last = span
        while first < last and content[first].isspace():
            first += 1
        while last > first and content[last - 1].isspace():
            last -= 1
        if first == last:
            return None
        return first, last


class PythonChunker(Chunker):
    """Cut Python code on its functions and classes"""

    chunk_type: ChunkType = "code"

    def chunk(self, file_path: str, content: str) -> List[Chunk]:
        """Split a Python file on its functions and classes"""
        tree = self._parse_python(content)
        if tree is None:
            code_units = [(0, len(content))]
        else:
            line_ends = self._line_ends(content)
            code_units = self._code_units(
                tree.body, 0, len(content), line_ends
            )
        spans = self._group_pieces(content, code_units, SEPARATORS)
        spans = self._merge_small(content, spans)
        return self._make_chunks(file_path, content, spans)

    @staticmethod
    def _parse_python(content: str) -> Optional[ast.Module]:
        """Parse Python source with ast, None if it is not valid Python"""
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                return ast.parse(content)
        except (SyntaxError, ValueError, RecursionError):
            return None

    @staticmethod
    def _line_ends(content: str) -> List[int]:
        """Return the index just after each line: line n ends at [n - 1]"""
        ends = [match.end() for match in LINE_BREAK_RE.finditer(content)]
        return ends + [len(content)]

    def _code_units(
        self, nodes: List[ast.stmt], start: int, end: int,
        line_ends: List[int]
    ) -> List[Span]:
        """Cut content[start:end] after each statement, opening big classes"""
        units: List[Span] = []
        cursor = start
        for node in nodes:
            last_line = min(node.end_lineno or node.lineno, len(line_ends))
            node_end = min(line_ends[last_line - 1], end)
            if node_end <= cursor:
                continue
            too_big = node_end - cursor > self.max_chunk_size
            if isinstance(node, ast.ClassDef) and too_big:
                units.extend(
                    self._code_units(node.body, cursor, node_end, line_ends)
                )
            else:
                units.append((cursor, node_end))
            cursor = node_end
        if cursor < end:
            units.append((cursor, end))
        return units


class TextChunker(Chunker):
    """Cut Markdown and text files on headings and paragraphs"""

    chunk_type: ChunkType = "doc"

    def chunk(self, file_path: str, content: str) -> List[Chunk]:
        """Split a doc file on .md headings, then cut the too long sections"""
        is_markdown = file_path.lower().endswith(".md")
        headings = self._find_headings(content) if is_markdown else []
        section_bounds = [0] + headings + [len(content)]
        spans: List[Span] = []
        for start, end in zip(section_bounds, section_bounds[1:]):
            spans.extend(self._split_span(content, start, end, SEPARATORS))
        spans = self._merge_small(content, spans)
        return self._make_chunks(file_path, content, spans)

    @staticmethod
    def _find_headings(content: str) -> List[int]:
        """Return the start index of each heading outside code blocks"""
        positions: List[int] = []
        in_fence = False
        offset = 0
        for line in content.splitlines(keepends=True):
            stripped = line.lstrip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_fence = not in_fence
            elif not in_fence and offset > 0 and HEADING_RE.match(line):
                positions.append(offset)
            offset += len(line)
        return positions
