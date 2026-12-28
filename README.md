*This project has been created as part of the 42 curriculum by larchimb.*

# RAG against the machine

## Description

TODO

## Instructions

TODO

## System architecture

TODO

## Chunking strategy

TODO

## Retrieval method

TODO

## Performance analysis

### Final configuration

| Setting | Value |
|---|---|
| Chunk size (`--max_chunk_size`) | 2000 characters (default) |
| Chunk overlap | none |
| Retrieval | BM25 (`bm25s`, `lucene` variant), `k1 = 1.5`, `b = 0.5` |
| Sources per question (`--k`) | 10 (default) |

Results with this configuration, measured with the moulinette on the public datasets:

| Dataset | Recall@1 | Recall@3 | Recall@5 | Recall@10 |
|---|---|---|---|---|
| Docs (100 questions) | 0.660 | 0.790 | **0.860** | 0.900 |
| Code (99 questions) | 0.556 | 0.768 | **0.838** | 0.879 |

| Requirement | Limit | Measured |
|---|---|---|
| Indexing of the whole corpus (from an empty `data/processed/`) | ≤ 5 min | 11.4 s (about 360 MB of RAM at most) |
| `search_dataset` on 200 questions (index loading included) | ≤ 90 s | 0.8 s |
| Recall@5 on docs | ≥ 0.80 | 0.860 |
| Recall@5 on code | ≥ 0.50 | 0.838 |

Times are measured with the real CLI commands (start-up of `uv` and Python included). The details of the experiments that led to this configuration are given below.

### Effect of the chunk size

Measured with the public datasets (`dataset_docs_public.json` and `dataset_code_public.json`, about 100 questions each), `k = 10`, BM25 (`k1 = 1.5`, `b = 0.75`). For each size, the three steps are run in order: `index --max_chunk_size <size>`, `search_dataset`, then `evaluate`. The scores are identical to the ones of the moulinette.

| Chunk size | Chunks | Indexing | Docs @1 | Docs @3 | Docs @5 | Docs @10 | Code @1 | Code @3 | Code @5 | Code @10 |
|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 55 282 | 17 s | 0.630 | 0.760 | 0.800 | 0.850 | 0.525 | 0.727 | 0.828 | 0.919 |
| 1000 | 29 068 | 13 s | 0.650 | 0.770 | 0.820 | 0.870 | 0.545 | 0.707 | 0.788 | 0.879 |
| 1500 | 19 637 | 12 s | 0.660 | 0.780 | 0.820 | 0.870 | 0.525 | 0.717 | 0.788 | 0.859 |
| **2000 (default)** | 14 956 | 11 s | **0.660** | **0.780** | **0.830** | **0.880** | **0.556** | **0.768** | **0.848** | 0.869 |

Required thresholds: recall@5 ≥ 0.80 on docs and ≥ 0.50 on code. They are reached with every chunk size.

- **2000 characters gives the best results**, or very close to the best, on almost every metric, so it is kept as the default.
- **Docs**: the smaller the chunks, the lower the recall. A documentation section split into small pieces loses the context that links the words of the question together (the heading ends up in one chunk and the explanation in another). At 500 characters, recall@5 falls to the threshold (0.800).
- **Code**: the curve is not regular. Recall@5 is best at 2000, but recall@10 is best at 500 (0.919). Small chunks give more distinct candidates, so the right source is more often somewhere in the top 10, but each chunk holds less vocabulary to be ranked first.
- Indexing time stays far below the 5-minute limit for every size (times include the start-up of `make` and `uv`).

### Overlap between doc chunks (tested, not kept)

An overlap was tested on the doc chunks only: each chunk started 10 % of the chunk size earlier, inside the previous chunk of the same section (never across a heading). To keep every source under the 2000-character limit, the text was first cut with 90 % of the chunk size. Two variants were measured: one moving the start to the closest line or word start, and one starting exactly 10 % earlier, even in the middle of a word.

Recall@5 on the docs dataset:

| Chunk size | No overlap | Overlap, line / word start | Overlap, raw |
|---|---|---|---|
| 500 | 0.800 | 0.810 | 0.800 |
| 1000 | 0.820 | 0.820 | 0.840 |
| 1500 | 0.820 | 0.830 | 0.830 |
| **2000 (default)** | **0.830** | 0.820 | 0.820 |

The code recall@5 does not change, since code chunks have no overlap.

- With the default size of 2000 characters, neither variant beats the version without overlap.
- All the differences are of 1 or 2 questions out of 100, which is too small to be meaningful.
- The overlap was therefore **not kept**: the chunking stays simpler for the same score.

### BM25 parameters `k1` and `b`

- **`k1`** controls how fast the weight of a repeated word saturates. With a small `k1`, a word found once or ten times in a chunk counts almost the same.
- **`b`** controls the penalty on long chunks. With `b = 0`, the length is ignored. With `b = 1`, long chunks are fully normalised.

30 pairs were measured with chunks of 2000 characters and `k = 10`. The corpus is chunked once, then the BM25 index is rebuilt for each pair.

Recall@5 on docs (threshold 0.80):

| k1 \ b | 0.3 | 0.5 | 0.75 | 0.9 | 1.0 |
|---|---|---|---|---|---|
| 0.5 | 0.800 | 0.800 | 0.820 | 0.820 | 0.820 |
| 0.9 | 0.820 | 0.820 | 0.830 | 0.830 | 0.830 |
| 1.2 | 0.840 | 0.830 | 0.840 | 0.840 | 0.840 |
| 1.5 | 0.850 | **0.860** | 0.830 | 0.830 | 0.830 |
| 2.0 | 0.820 | 0.860 | 0.830 | 0.820 | 0.790 |
| 3.0 | 0.810 | 0.840 | 0.830 | 0.820 | 0.820 |

Recall@5 on code (threshold 0.50):

| k1 \ b | 0.3 | 0.5 | 0.75 | 0.9 | 1.0 |
|---|---|---|---|---|---|
| 0.5 | 0.818 | 0.818 | 0.818 | 0.808 | 0.818 |
| 0.9 | 0.838 | 0.838 | 0.838 | 0.828 | 0.828 |
| 1.2 | 0.818 | 0.838 | 0.848 | 0.838 | 0.818 |
| 1.5 | 0.818 | **0.838** | 0.848 | 0.828 | 0.808 |
| 2.0 | 0.808 | 0.818 | 0.828 | 0.818 | 0.798 |
| 3.0 | 0.788 | 0.808 | 0.798 | 0.778 | 0.778 |

- The thresholds are reached almost everywhere (only `k1 = 2.0, b = 1.0` falls under 0.80 on docs), so BM25 is quite robust to these settings.
- A large `k1` (3.0) and a large `b` (1.0) hurt the code questions the most: long code chunks, such as a big function, are penalised too much.
- The doc questions prefer a lower `b` (0.5): a long documentation section that holds the answer is not penalised.
- **Chosen setting: `k1 = 1.5`, `b = 0.5`** (the default of the library is `b = 0.75`). It gives the best docs recall@5 (0.860, +3 questions) for one code question less (0.838), and its neighbours also give good results, so it is not an isolated lucky value. It moves the docs score away from the 0.80 threshold, which was the weak point.
- These settings are tuned on the public datasets, and the gains are small (1 to 3 questions out of 100), so they may differ slightly on other questions.

The chunk size and overlap tables above were measured with the previous setting (`k1 = 1.5`, `b = 0.75`).

## Design decisions

TODO

## Challenges faced

TODO

## Example usage

TODO

## Resources

TODO
