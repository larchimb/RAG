"""Checks for the doc and code chunking: uv run python -m tests.test_indexer"""
import time
from pathlib import Path
from typing import List

from src.chunker import Chunker, PythonChunker, TextChunker
from src.indexer import Indexer
from src.models import Chunk


def check_chunks(
    chunker: Chunker, file_path: str, content: str
) -> List[Chunk]:
    """Check every invariant of the chunks of one file and return them"""
    chunks = chunker.chunk(file_path, content)
    previous_end = 0
    for chunk in chunks:
        first = chunk.first_character_index
        last = chunk.last_character_index
        assert content[first:last] == chunk.text, f"Bad span in {file_path}"
        assert len(chunk.text) <= chunker.max_chunk_size, (
            f"Chunk too big in {file_path}"
        )
        assert chunk.file_path == file_path
        assert chunk.type == chunker.chunk_type
        assert first >= previous_end, f"Overlap in {file_path}"
        assert not content[previous_end:first].strip(), (
            f"Text lost in {file_path} at {previous_end}"
        )
        previous_end = last
    assert not content[previous_end:].strip(), f"End lost in {file_path}"
    return chunks


def test_text_cases() -> None:
    """Check the doc chunking on handmade texts"""
    chunker = TextChunker(max_chunk_size=50)
    text = "# Title\n\nIntro.\n\n## Part\n\n```bash\n# not a title\n```\n"
    chunks = check_chunks(chunker, "a.md", text)
    assert chunks[0].text == "# Title\n\nIntro."
    for other in ["x" * 500, "word " * 300, "line\n" * 300]:
        check_chunks(chunker, "b.md", other)
    assert chunker.chunk("e.md", "   \n\n  ") == []
    comments = "# comment\nset(A 1)\n#\n# other\nset(B 2)\n"
    assert len(check_chunks(chunker, "CMakeLists.txt", comments)) == 1
    default = TextChunker()
    small = "# Title\n\n## Part\n\nSome text.\n"
    assert len(check_chunks(default, "f.md", small)) == 1


def test_python_cases() -> None:
    """Check the code chunking on handmade Python files"""
    chunker = PythonChunker(max_chunk_size=45)
    code = (
        "import os\n\n\n"
        "@decorator\n"
        "def first():\n    return 1\n\n\n"
        "# about second\n"
        "def second():\n    return 2\n"
    )
    chunks = check_chunks(chunker, "a.py", code)
    assert chunks[1].text.startswith("@decorator\ndef first")
    assert chunks[2].text.startswith("# about second\ndef second")
    chunker = PythonChunker(max_chunk_size=60)
    big_class = "class Big:\n" + "".join(
        f"    def method_{i}(self):\n        return {i}\n\n"
        for i in range(5)
    )
    chunks = check_chunks(chunker, "b.py", big_class)
    assert chunks[0].text.startswith("class Big:\n    def method_0")
    assert chunks[1].text.startswith("def method_1")
    broken = "def broken(:\n" + "    x = 1\n" * 30
    check_chunks(chunker, "c.py", broken)
    crlf = "def a():\r\n    return 1\r\n\r\n\r\ndef b():\r\n    return 2\r\n"
    check_chunks(chunker, "d.py", crlf)
    check_chunks(chunker, "e.py", "# only\n")


def test_corpus() -> None:
    """Check both chunkers on every file of the real corpus"""
    indexer = Indexer("data/raw", "data/processed")
    files = indexer.load_files()
    start = time.perf_counter()
    totals = {"doc": 0, "code": 0}
    for file_path, content in files.items():
        assert file_path.startswith("data/raw/")
        chunker = indexer.chunkers[Path(file_path).suffix.lower()]
        totals[chunker.chunk_type] += len(
            check_chunks(chunker, file_path, content)
        )
    elapsed = time.perf_counter() - start
    print(f"{len(files)} files -> {totals['doc']} doc chunks, "
          f"{totals['code']} code chunks, {elapsed:.1f} s: OK")


if __name__ == "__main__":
    test_text_cases()
    test_python_cases()
    test_corpus()
