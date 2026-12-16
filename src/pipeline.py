from .indexer import Indexer
from .models import MinimalSearchResults, UnansweredQuestion
from .retriever import Retriever
from .generator import Generator


class Pipeline():
    """Orchestrate the indexer, the retriever and the generator"""

    def __init__(
        self, raw_dir: str = "data/raw",
        processed_dir: str = "data/processed"
    ) -> None:
        """Store the data directories and create the components"""
        self.raw_dir = raw_dir
        self.processed_dir = processed_dir
        self.retriever = Retriever(processed_dir)
        self.generator = Generator()

    def run_indexing(self, max_chunk_size: int) -> None:
        """Load the files, chunk them, build and save the index"""
        indexer = Indexer(
            self.raw_dir, self.processed_dir, max_chunk_size=max_chunk_size
        )
        files = indexer.load_files()
        chunks = indexer.chunk_files(files)
        index = indexer.build_index(chunks)
        indexer.save_index(index, chunks)
        print(f"Ingestion complete! Indices saved under "
              f"{indexer.processed_dir}/")

    def run_search(self, query: str, k: int) -> MinimalSearchResults:
        """Search the top k sources for a single question"""
        self.retriever.load_index()
        question = UnansweredQuestion(question=query)
        sources = self.retriever.get_top_k(question.question, k)
        return MinimalSearchResults(
            question_id=question.question_id,
            question=question.question,
            retrieved_sources=sources,
        )

    def run_answer(self) -> None:
        """Search the sources and generate an answer for a single question"""
        ...

    def run_search_dataset(self) -> None:
        """Search the top k sources for every question of a dataset"""
        ...

    def run_answer_dataset(self) -> None:
        """Search and generate an answer for every question of a dataset"""
        ...
