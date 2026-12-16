import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

import bm25s
from tqdm import tqdm

from .chunker import Chunker, PythonChunker, TextChunker
from .models import Chunk
from .tokenizer import STOPWORDS, tokenize


class Indexer():
    """Read the corpus, chunk it and build the index"""

    def __init__(
        self, raw_dir: str, processed_dir: str,
        max_chunk_size: int = 2000, k1: float = 1.5, b: float = 0.75
    ) -> None:
        """Store the directories, the BM25 settings and the chunkers"""
        self.raw_dir = raw_dir
        self.processed_dir = processed_dir
        self.k1 = k1
        self.b = b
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

    def build_index(self, chunks: List[Chunk]) -> bm25s.BM25:
        """Tokenize the chunks and build the BM25 index with bm25s"""
        corpus_tokens = [
            self._chunk_tokens(chunk)
            for chunk in tqdm(chunks, desc="Tokenizing")
        ]
        index = bm25s.BM25(k1=self.k1, b=self.b, method="lucene")
        index.index(corpus_tokens)
        return index

    def _chunk_tokens(self, chunk: Chunk) -> List[str]:
        """Tokenize the text and the path of a chunk, without stopwords"""
        path = Path(chunk.file_path).relative_to(self.raw_dir).as_posix()
        tokens = tokenize(chunk.text) + tokenize(path)
        return [token for token in tokens if token not in STOPWORDS]

    def save_index(self, index: bm25s.BM25, chunks: List[Chunk]) -> None:
        """Save the BM25 index and the chunks under processed_dir"""
        directory = Path(self.processed_dir)
        directory.mkdir(parents=True, exist_ok=True)
        index.save(str(directory / "bm25"))
        with open(directory / "chunks.json", "w", encoding="utf-8") as file:
            json.dump([chunk.model_dump() for chunk in chunks], file)
