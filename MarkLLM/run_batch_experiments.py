
import os
import json
import csv
import time
import random
import argparse
import torch

from transformers import AutoModelForCausalLM, AutoTokenizer
from utils.transformers_config import TransformersConfig
from watermark.auto_watermark import AutoWatermark


ALGORITHMS = ["KGW", "Unigram", "TextSeal"]

DATASET_PATH = "experiments/baseline/dataset/samples.jsonl"

OUTPUT_PATH = "experiments/baseline/results/batch_results.csv"


def get_detection_result(result):
    """Extract detection status and score."""

    if isinstance(result, dict):
        detected = bool(result["is_watermarked"])
        score = float(result["score"])
    else:
        detected = bool(result[0])
        score = float(result[1])

    return detected, score


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--model", default="facebook/opt-1.3b")
    parser.add_argument("--max-new-tokens", type=int, default=100)

    args = parser.parse_args()

    random.seed(42)
    torch.manual_seed(42)

    print("========== BATCH EXPERIMENT PIPELINE ==========")

    # 1. Load dataset

    print("\nLoading dataset...")

    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        samples = [json.loads(line) for line in f if line.strip()]

    samples = samples[:args.limit]

    if not samples:
        raise ValueError("No dataset samples found.")

    print("Samples selected:", len(samples))

    # 2. Load model

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model_name = args.model

    print("\nLoading model:", model_name)
    print("Device:", device)

    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForCausalLM.from_pretrained(model_name).to(device)

    except Exception as e:
        if model_name == "facebook/opt-125m":
            raise

        print("Model loading failed:", e)
        print("Trying facebook/opt-125m instead.")

        model_name = "facebook/opt-125m"
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForCausalLM.from_pretrained(model_name).to(device)

    model.eval()

    transformers_config = TransformersConfig(
        model=model,
        tokenizer=tokenizer,
        vocab_size=model.config.vocab_size,
        device=device,
        max_new_tokens=args.max_new_tokens,
        min_new_tokens=args.max_new_tokens,
        do_sample=True,
        no_repeat_ngram_size=4
    )

    # 3. Load watermark algorithms

    print("\nLoading watermark algorithms...")

    watermark_objects = {}

    for algorithm in ALGORITHMS:

        try:
            watermark = AutoWatermark.load(
                algorithm,
                algorithm_config=f"config/{algorithm}.json",
                transformers_config=transformers_config
            )

            watermark_objects[algorithm] = watermark

            print(algorithm, "loaded successfully")

        except Exception as e:
            print(algorithm, "loading failed:", e)

    if not watermark_objects:
        raise RuntimeError("No watermark algorithms could be loaded.")

    # 4. Prepare output

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    columns = [
        "sample_id",
        "dataset",
        "algorithm",
        "prompt_token_count",
        "watermarked_detected",
        "watermarked_score",
        "watermarked_generation_seconds",
        "watermarked_detection_seconds",
        "unwatermarked_detected",
        "unwatermarked_score",
        "unwatermarked_generation_seconds",
        "unwatermarked_detection_seconds",
        "error"
    ]

    results = []

    # 5. Run experiments

    for index, sample in enumerate(samples, start=1):

        prompt = sample["prompt_text"]

        print("\n======================================")
        print("Sample:", sample["sample_id"])
        print("Progress:", index, "/", len(samples))
        print("======================================")

        # Generate one common unwatermarked text per sample.

        unwatermarked_text = None
        unwatermarked_generation_time = None

        for watermark in watermark_objects.values():

            try:
                start = time.perf_counter()

                unwatermarked_text = watermark.generate_unwatermarked_text(prompt)

                unwatermarked_generation_time = (
                    time.perf_counter() - start
                )

                break

            except Exception as e:
                print("Unwatermarked generation failed:", e)

        # Test each algorithm.

        for algorithm, watermark in watermark_objects.items():

            print("\nRunning:", algorithm)

            row = {
                "sample_id": sample["sample_id"],
                "dataset": sample["dataset"],
                "algorithm": algorithm,
                "prompt_token_count": sample["prompt_token_count"],
                "watermarked_detected": "",
                "watermarked_score": "",
                "watermarked_generation_seconds": "",
                "watermarked_detection_seconds": "",
                "unwatermarked_detected": "",
                "unwatermarked_score": "",
                "unwatermarked_generation_seconds": (
                    unwatermarked_generation_time
                    if unwatermarked_generation_time is not None
                    else ""
                ),
                "unwatermarked_detection_seconds": "",
                "error": ""
            }

            errors = []

            # Generate watermarked text.

            watermarked_text = None

            try:
                start = time.perf_counter()

                watermarked_text = watermark.generate_watermarked_text(prompt)

                row["watermarked_generation_seconds"] = (
                    time.perf_counter() - start
                )

                # Detect watermarked text.

                start = time.perf_counter()

                detection = watermark.detect_watermark(watermarked_text)

                row["watermarked_detection_seconds"] = (
                    time.perf_counter() - start
                )

                detected, score = get_detection_result(detection)

                row["watermarked_detected"] = detected
                row["watermarked_score"] = score

                print("Watermarked detected:", detected)
                print("Watermarked score:", score)

            except Exception as e:
                errors.append("Watermarked: " + str(e))
                print("Watermarked experiment failed:", e)

            # Detect common unwatermarked text.

            if unwatermarked_text is not None:

                try:
                    start = time.perf_counter()

                    detection = watermark.detect_watermark(unwatermarked_text)

                    row["unwatermarked_detection_seconds"] = (
                        time.perf_counter() - start
                    )

                    detected, score = get_detection_result(detection)

                    row["unwatermarked_detected"] = detected
                    row["unwatermarked_score"] = score

                    print("Unwatermarked detected:", detected)
                    print("Unwatermarked score:", score)

                except Exception as e:
                    errors.append("Unwatermarked detection: " + str(e))
                    print("Unwatermarked detection failed:", e)

            else:
                errors.append("Unwatermarked generation unavailable")

            row["error"] = " | ".join(errors)

            results.append(row)

            # Save after each algorithm so completed results are retained.

            with open(OUTPUT_PATH, "w", newline="", encoding="utf-8-sig") as f:

                writer = csv.DictWriter(f, fieldnames=columns)
                writer.writeheader()
                writer.writerows(results)

    print("\n========== EXPERIMENT COMPLETED ==========")
    print("Total result rows:", len(results))
    print("Algorithms:", list(watermark_objects.keys()))
    print("Output file:", os.path.abspath(OUTPUT_PATH))


if __name__ == "__main__":
    main()
