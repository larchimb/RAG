.PHONY: install run debug clean fclean lint lint-strict test \
	    index search search_dataset answer answer_dataset evaluate

# ---------- Settings (change them on the command line: make search K=5) ----------

ARGS           ?=
MAX_CHUNK_SIZE ?= 2000
K              ?= 10
QUERY          ?= How do I enable LoRA adapters in vLLM?
DATASET_NAME   ?= dataset_docs_public.json
SCOPE          ?= UnansweredQuestions
DATASET_PATH   ?= data/datasets/$(SCOPE)/$(DATASET_NAME)
SEARCH_DIR     ?= data/output/search_results/$(SCOPE)
ANSWER_DIR     ?= data/output/search_results_and_answer/$(SCOPE)
RESULTS_PATH   ?= $(SEARCH_DIR)/$(DATASET_NAME)
GROUND_TRUTH   ?= data/datasets/AnsweredQuestions/$(DATASET_NAME)

# ---------- Rules required by the subject ----------

install:
	uv sync

run:
	uv run python -m src $(ARGS)

debug:
	uv run python -m pdb -m src $(ARGS)

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf .mypy_cache

fclean: clean
	rm -rf .venv

lint:
	uv run flake8 .
	uv run mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	uv run flake8 .
	uv run mypy . --strict

# ---------- Tests ----------

test:
	uv run python -m tests.test_tokenizer
	uv run python -m tests.test_indexer

# ---------- CLI commands ----------

index:
	uv run python -m src index --max_chunk_size $(MAX_CHUNK_SIZE)

search:
	uv run python -m src search "$(QUERY)" --k $(K)

search_dataset:
	uv run python -m src search_dataset --dataset_path $(DATASET_PATH) --k $(K) --save_directory $(SEARCH_DIR)

answer:
	uv run python -m src answer "$(QUERY)" --k $(K)

answer_dataset:
	uv run python -m src answer_dataset --student_search_results_path $(RESULTS_PATH) --save_directory $(ANSWER_DIR)

evaluate:
	uv run python -m src evaluate --student_search_results_path $(RESULTS_PATH) --dataset_path $(GROUND_TRUTH)
