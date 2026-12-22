from typing import Dict, List

from .models import (
    AnsweredQuestion, MinimalSource, RagDataset, StudentSearchResults
)

IOU_THRESHOLD = 0.05
RECALL_LEVELS = [1, 3, 5, 10]


def iou(source: MinimalSource, reference: MinimalSource) -> float:
    """Return the intersection over union of two character ranges"""
    start = max(source.first_character_index, reference.first_character_index)
    end = min(source.last_character_index, reference.last_character_index)
    intersection = max(0, end - start)
    union = (
        (source.last_character_index - source.first_character_index)
        + (reference.last_character_index - reference.first_character_index)
        - intersection
    )
    if union <= 0:
        return 0.0
    return intersection / union


def is_found(reference: MinimalSource, retrieved: List[MinimalSource]) -> bool:
    """Tell if one retrieved source is in the same file and overlaps enough"""
    for source in retrieved:
        if (source.file_path == reference.file_path
                and iou(source, reference) >= IOU_THRESHOLD):
            return True
    return False


def question_recall(
    question: AnsweredQuestion, retrieved: List[MinimalSource]
) -> float:
    """Return the share of the reference sources found in retrieved"""
    found = 0
    for reference in question.sources:
        if is_found(reference, retrieved):
            found += 1
    return found / len(question.sources)


def compute_recalls(
    results: StudentSearchResults, dataset: RagDataset
) -> Dict[int, float]:
    """Return the mean recall@k of the results for each level of k"""
    retrieved_by_id: Dict[str, List[MinimalSource]] = {}
    for result in results.search_results:
        retrieved_by_id[result.question_id] = result.retrieved_sources
    questions: List[AnsweredQuestion] = []
    for question in dataset.rag_questions:
        if isinstance(question, AnsweredQuestion) and question.sources:
            questions.append(question)
    if not questions:
        raise ValueError("The dataset has no question with sources")
    levels = [level for level in RECALL_LEVELS if level <= results.k]
    if results.k not in levels:
        levels.append(results.k)
    recalls: Dict[int, float] = {}
    for level in levels:
        total = 0.0
        for question in questions:
            retrieved = retrieved_by_id.get(question.question_id, [])
            total += question_recall(question, retrieved[:level])
        recalls[level] = total / len(questions)
    return recalls
