import sys
from pathlib import Path
from typing import Dict, List, Optional

from tqdm import tqdm

from .chunker import Chunker, PythonChunker, TextChunker
from .models import Chunk


class Indexer():
    """Read the corpus, chunk it and build the index"""

    def __init__(
        self, raw_dir: str = "data/raw", max_chunk_size: int = 2000
    ) -> None:
        """Store the corpus directory and the chunker of each extension"""
        self.raw_dir = raw_dir
        python_chunker = PythonChunker(max_chunk_size)
        text_chunker = TextChunker(max_chunk_size)
        self.chunkers: Dict[str, Chunker] = {
            ".py": python_chunker,
            ".md": text_chunker,
            ".txt": text_chunker,
        }

    # ---------- Reading the corpus ----------

    def load_files(self) -> Dict[str, str]:
        """Find the readable files that one of the chunkers can handle"""
        root = Path(self.raw_dir)
        if not root.is_dir():
            raise FileNotFoundError(f"Corpus directory not found: {root}")
        files: Dict[str, str] = {}
        paths = sorted(p for p in root.rglob("*") if p.is_file())
        for path in tqdm(paths, desc="Loading files"):
            if path.suffix.lower() not in self.chunkers:
                continue
            content = self._read_file(path)
            if content is not None and content.strip():
                files[path.as_posix()] = content
        return files

    def _read_file(self, path: Path) -> Optional[str]:
        """Read a file exactly as it is, or return None if impossible"""
        try:
            with open(path, encoding="utf-8", newline="") as file:
                return file.read()
        except (OSError, UnicodeDecodeError) as error:
            print(f"[WARNING] Skipped {path}: {error}", file=sys.stderr)
            return None

    # ---------- Chunking ----------

    def chunk_files(self, files: Dict[str, str]) -> List[Chunk]:
        """Cut every file with the chunker of its extension"""
        chunks: List[Chunk] = []
        for file_path, content in tqdm(files.items(), desc="Chunking"):
            chunker = self.chunkers[Path(file_path).suffix.lower()]
            chunks.extend(chunker.chunk(file_path, content))
        return chunks

    # ---------- Index ----------

    def build_index(self) -> None:
        """Build the index with the BM25 method"""
        ...

    def save_index(self) -> None:
        """Save the index to the right path"""
