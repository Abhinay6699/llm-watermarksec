
import json
from collections import Counter
from transformers import AutoTokenizer

DATASET_PATH = "experiments/baseline/dataset/samples.jsonl"
CONFIG_PATH = "experiments/baseline/dataset/dataset_config.json"

print("Loading dataset...")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    config = json.load(f)

tokenizer = AutoTokenizer.from_pretrained(
    config["model_tokenizer"]
)

samples = []

with open(DATASET_PATH, "r", encoding="utf-8") as f:
    for line_number, line in enumerate(f, start=1):
        try:
            samples.append(json.loads(line))
        except json.JSONDecodeError:
            print("Invalid JSON at line:", line_number)

print("\n========== DATASET VALIDATION ==========")

# 1. Total sample count
print("\n1. Total Samples:", len(samples))
print("Expected: 60")
print("PASS" if len(samples) == 60 else "FAIL")

# 2. Dataset distribution
dataset_counts = Counter(s.get("dataset") for s in samples)

c4_count = dataset_counts.get("allenai/c4", 0)
wiki_count = dataset_counts.get("Salesforce/wikitext", 0)

print("\n2. C4 Samples:", c4_count)
print("3. WikiText Samples:", wiki_count)

print("C4:", "PASS" if c4_count == 30 else "FAIL")
print("WikiText:", "PASS" if wiki_count == 30 else "FAIL")

# 3. Required fields
required_fields = [
    "sample_id",
    "dataset",
    "dataset_config",
    "split",
    "original_text",
    "prompt_text",
    "source",
    "seed",
    "prompt_token_count"
]

missing_fields = []

for index, sample in enumerate(samples):
    for field in required_fields:
        if field not in sample:
            missing_fields.append((index, field))

print("\n4. Missing Fields:", len(missing_fields))
print("PASS" if not missing_fields else "FAIL")

# 4. Actual token count
wrong_token_counts = []

for sample in samples:
    actual_count = len(
        tokenizer.encode(
            sample.get("prompt_text", ""),
            add_special_tokens=False
        )
    )

    if actual_count != 50 or sample.get("prompt_token_count") != actual_count:
        wrong_token_counts.append(sample.get("sample_id"))

print("\n5. Prompts with incorrect token count:",
      len(wrong_token_counts))
print("PASS" if not wrong_token_counts else "FAIL")

# 5. Duplicate sample IDs
ids = [s.get("sample_id") for s in samples]
duplicate_ids = [
    item for item, count in Counter(ids).items()
    if count > 1
]

print("\n6. Duplicate Sample IDs:", len(duplicate_ids))
print("PASS" if not duplicate_ids else "FAIL")

# 6. Duplicate original texts
texts = [s.get("original_text") for s in samples]
duplicate_texts = [
    item for item, count in Counter(texts).items()
    if count > 1
]

print("\n7. Duplicate Original Texts:", len(duplicate_texts))
print("PASS" if not duplicate_texts else "FAIL")

# 7. Seed validation
wrong_seeds = [
    s.get("sample_id")
    for s in samples
    if s.get("seed") != 42
]

print("\n8. Incorrect Seeds:", len(wrong_seeds))
print("PASS" if not wrong_seeds else "FAIL")

print("\n========== VALIDATION COMPLETED ==========")
