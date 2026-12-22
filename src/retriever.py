import json
from pathlib import Path
from typing import List, Optional

import bm25s
import numpy as np

from .models import Chunk, MinimalSource
from .tokenizer import tokenize


def check_k(k: int) -> None:
    """Raise an error if k is not a positive integer"""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive integer")


class Retriever():
    """Find the top k result in the index"""

    def __init__(self, processed_dir: str) -> None:
        """Store the index directory, without loading anything yet"""
        self.processed_dir = processed_dir
        self.index: Optional[bm25s.BM25] = None
        self.chunks: List[Chunk] = []

    def load_index(self) -> None:
        """Load the index saved by the indexer, only once"""
        if self.index is not None:
            return
        directory = Path(self.processed_dir)
        bm25_dir = directory / "bm25"
        chunks_path = directory / "chunks.json"
        if not bm25_dir.is_dir() or not chunks_path.is_file():
            raise FileNotFoundError(
                f"Index not found in {self.processed_dir}/, "
                "run the index command first"
            )
        try:
            index = bm25s.BM25.load(str(bm25_dir))
            with open(chunks_path, encoding="utf-8") as file:
                chunks = [
                    Chunk.model_validate(chunk) for chunk in json.load(file)
                ]
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise ValueError(
                f"The index in {self.processed_dir}/ is corrupted "
                f"({type(error).__name__}), run the index command again"
            ) from error
        if index.scores["num_docs"] != len(chunks):
            raise ValueError(
                "The index and chunks.json do not match, "
                "run the index command again"
            )
        self.index = index
        self.chunks = chunks

    def search(self, query: str) -> np.ndarray:
        """Compute the BM25 score of every chunk for the query"""
        if self.index is None:
            raise RuntimeError("The index is not loaded")
        tokens = tokenize(query)
        if not tokens:
            return np.zeros(len(self.chunks), dtype=np.float32)
        return np.asarray(self.index.get_scores(tokens), dtype=np.float32)

    def rank_results(self, scores: np.ndarray, k: int) -> List[int]:
        """Return the numbers of the k best chunks with a positive score"""
        order = np.argsort(-scores, kind="stable")[:k]
        return [int(i) for i in order if scores[i] > 0]

    def get_top_k(self, query: str, k: int) -> List[MinimalSource]:
        """Return the k most relevant sources for the query"""
        check_k(k)
        scores = self.search(query)
        sources: List[MinimalSource] = []
        for i in self.rank_results(scores, k):
            chunk = self.chunks[i]
            source = MinimalSource(
                file_path=chunk.file_path,
                first_character_index=chunk.first_character_index,
                last_character_index=chunk.last_character_index,
            )
            sources.append(source)
        return sources
