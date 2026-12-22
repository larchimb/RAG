import json
from pathlib import Path
from typing import Dict, Type, TypeVar

from pydantic import BaseModel, ValidationError
from tqdm import tqdm

from .evaluator import compute_recalls
from .indexer import Indexer
from .models import (
    MinimalSearchResults, RagDataset, StudentSearchResults,
    UnansweredQuestion
)
from .retriever import Retriever, check_k
from .generator import Generator

Model = TypeVar("Model", bound=BaseModel)


def load_json_model(path: str, model: Type[Model]) -> Model:
    """Read a JSON file and validate it against a Pydantic model"""
    if not Path(path).is_file():
        raise FileNotFoundError(f"File not found: {path}")
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, UnicodeDecodeError) as error:
        raise ValueError(f"Cannot read {path} ({error})") from error
    except json.JSONDecodeError as error:
        raise ValueError(
            f"{path} is not a valid JSON file (line {error.lineno})"
        ) from error
    try:
        return model.model_validate(data)
    except ValidationError as error:
        first = error.errors()[0]
        where = ".".join(str(part) for part in first["loc"])
        raise ValueError(
            f"{path} is not a valid {model.__name__} "
            f"({where}: {first['msg']})"
        ) from error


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

    def run_search_dataset(
        self, dataset_path: str, k: int, save_directory: str
    ) -> Path:
        """Search the top k sources for every question of a dataset"""
        check_k(k)
        dataset = load_json_model(dataset_path, RagDataset)
        self.retriever.load_index()
        search_results = []
        for question in tqdm(dataset.rag_questions, desc="Searching"):
            sources = self.retriever.get_top_k(question.question, k)
            result = MinimalSearchResults(
                question_id=question.question_id,
                question=question.question,
                retrieved_sources=sources,
            )
            search_results.append(result)
        results = StudentSearchResults(search_results=search_results, k=k)
        output_path = Path(save_directory) / Path(dataset_path).name
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as file:
                file.write(results.model_dump_json(indent=2))
        except OSError as error:
            raise OSError(
                f"Cannot write {output_path} ({error.strerror})"
            ) from error
        return output_path

    def run_evaluate(
        self, student_search_results_path: str, dataset_path: str
    ) -> Dict[int, float]:
        """Compute the recall@k of search results against a dataset"""
        results = load_json_model(
            student_search_results_path, StudentSearchResults
        )
        dataset = load_json_model(dataset_path, RagDataset)
        return compute_recalls(results, dataset)

    def run_answer_dataset(self) -> None:
        """Search and generate an answer for every question of a dataset"""
        ...
