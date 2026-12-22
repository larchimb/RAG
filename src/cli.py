from .pipeline import Pipeline


class Cli():
    """The class to handle all the CLI commands (one method = one command)"""

    def index(self, max_chunk_size: int = 2000) -> None:
        """Ingest data/raw/ and build the index under data/processed/"""
        Pipeline().run_indexing(max_chunk_size)

    def search(self, query: str = "", k: int = 10) -> None:
        """Return the top-k sources for a single query"""
        if not str(query).strip():
            raise ValueError("The query is empty")
        results = Pipeline().run_search(str(query), k)
        print(f"Question: {results.question}")
        if not results.retrieved_sources:
            print("No relevant source found.")
        for rank, source in enumerate(results.retrieved_sources, start=1):
            print(
                f"{rank}. {source.file_path} "
                f"[{source.first_character_index}:"
                f"{source.last_character_index}]"
            )

    def search_dataset(
        self, dataset_path: str, save_directory: str, k: int = 10
    ) -> None:
        """Run search over a dataset and save a StudentSearchResults JSON"""
        output_path = Pipeline().run_search_dataset(
            str(dataset_path), k, str(save_directory)
        )
        print(f"Saved student_search_results to {output_path}")

    def answer(self, query: str, k: int = 10) -> None:
        """Answer a single query using the retrieved context"""
        print(f"[STUB] answer: query={query!r}, k={k}")

    def answer_dataset(
        self, student_search_results_path: str, save_directory: str
    ) -> None:
        """Generate answers for a dataset and save them as JSON"""
        print(
            "[STUB] answer_dataset: student_search_results_path="
            f"{student_search_results_path!r}, "
            f"save_directory={save_directory!r}"
        )

    def evaluate(
        self, student_search_results_path: str, dataset_path: str
    ) -> None:
        """Report recall@k of search results against a ground-truth dataset"""
        recalls = Pipeline().run_evaluate(
            str(student_search_results_path), str(dataset_path)
        )
        print("Evaluation Results")
        print("=" * 40)
        print(" ".join(
            f"Recall@{level}: {recall:.3f}"
            for level, recall in recalls.items()
        ))
