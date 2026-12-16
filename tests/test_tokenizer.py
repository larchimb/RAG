"""Checks for the tokenizer: uv run python -m tests.test_tokenizer"""
from src.tokenizer import tokenize


def test_identifiers() -> None:
    """Check the split of snake_case and camelCase identifiers"""
    assert tokenize("max_num_seqs") == ["max", "num", "seqs", "max_num_seqs"]
    assert tokenize("maxModelLen") == ["max", "model", "len", "maxmodellen"]
    assert tokenize("HTTPServer") == ["http", "server", "httpserver"]
    assert tokenize("KVCacheManager") == [
        "kv", "cache", "manager", "kvcachemanager"
    ]
    assert tokenize("LoRAConfig") == ["lo", "ra", "config", "loraconfig"]
    assert tokenize("LoRA") == ["lo", "ra", "lora"]
    assert tokenize("fp8") == ["fp", "8", "fp8"]
    assert tokenize("__init__") == ["init"]
    assert tokenize("config") == ["config"]


def test_texts() -> None:
    """Check code lines, questions and empty texts"""
    assert tokenize("self.lora_config = 2") == [
        "self", "lora", "config", "lora_config", "2"
    ]
    assert tokenize("How do I get the LoRA config?") == [
        "how", "do", "i", "get", "the", "lo", "ra", "lora", "config"
    ]
    assert tokenize("") == []
    assert tokenize("  -> () : ") == []


if __name__ == "__main__":
    test_identifiers()
    test_texts()
    print("tokenizer: OK")
