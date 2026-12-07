
import os
import json
import csv
import time
import random
import argparse
import hashlib
import platform
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import torch
import transformers

from transformers import AutoModelForCausalLM, AutoTokenizer
from utils.transformers_config import TransformersConfig
from watermark.auto_watermark import AutoWatermark


ALGORITHMS = ["KGW", "Unigram", "TextSeal"]

DATASET_PATH = "experiments/baseline/dataset/samples.jsonl"

DEFAULT_OUTPUT_PATH = (
    "experiments/baseline/results/official_text_preserving_baseline.csv"
)

BASE_SEED = 42


def set_seed(seed):
    """Set random seeds for reproducible generation."""

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def calculate_file_hash(file_path):
    """Calculate SHA256 hash of a file."""

    if not os.path.exists(file_path):
        return None

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def get_detection_result(result):
    """Extract detection status and score."""

    if isinstance(result, dict):
        detected = bool(result["is_watermarked"])
        score = float(result["score"])
    else:
        detected = bool(result[0])
        score = float(result[1])

    return detected, score


def save_results(results, output_path, columns):
    """Save all completed experiment rows."""

    with open(
        output_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()
        writer.writerows(results)


def main():

    parser = argparse.ArgumentParser(
        description="Reproducible watermark batch experiment pipeline."
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=2
    )

    parser.add_argument(
        "--model",
        default="facebook/opt-1.3b"
    )

    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=100
    )

    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT_PATH
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow overwriting an existing output CSV."
    )

    args = parser.parse_args()

    if args.limit <= 0:
        raise ValueError("--limit must be greater than zero.")

    if args.max_new_tokens <= 0:
        raise ValueError("--max-new-tokens must be greater than zero.")

    output_path = os.path.abspath(args.output)

    output_directory = os.path.dirname(output_path)

    os.makedirs(output_directory, exist_ok=True)

    # Protect existing experiment results.
    if os.path.exists(output_path) and not args.overwrite:
        raise FileExistsError(
            f"Output already exists: {output_path}\n"
            "Choose another --output path or use --overwrite "
            "if you intentionally want to replace it."
        )

    manifest_path = os.path.splitext(output_path)[0] + "_manifest.json"

    # Set initial seed.
    set_seed(BASE_SEED)

    print("========== BATCH EXPERIMENT PIPELINE ==========")

    # 1. Load dataset

    print("\nLoading dataset...")

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        samples = [
            json.loads(line)
            for line in file
            if line.strip()
        ]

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

        model = AutoModelForCausalLM.from_pretrained(
            model_name
        ).to(device)

    except Exception as error:

        if model_name == "facebook/opt-125m":
            raise

        print("Model loading failed:", error)
        print("Trying facebook/opt-125m instead.")

        model_name = "facebook/opt-125m"

        tokenizer = AutoTokenizer.from_pretrained(model_name)

        model = AutoModelForCausalLM.from_pretrained(
            model_name
        ).to(device)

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
    algorithm_load_errors = {}

    for algorithm in ALGORITHMS:

        try:

            watermark = AutoWatermark.load(
                algorithm,
                algorithm_config=f"config/{algorithm}.json",
                transformers_config=transformers_config
            )

            watermark_objects[algorithm] = watermark

            print(algorithm, "loaded successfully")

        except Exception as error:

            algorithm_load_errors[algorithm] = str(error)

            print(
                algorithm,
                "loading failed:",
                error
            )

    if not watermark_objects:
        raise RuntimeError(
            "No watermark algorithms could be loaded."
        )

    # 4. Create experiment manifest

    config_hashes = {}

    for algorithm in ALGORITHMS:

        config_path = f"config/{algorithm}.json"

        config_hashes[algorithm] = calculate_file_hash(
            config_path
        )

    manifest = {
        "experiment_name": "watermark_text_preserving_baseline_experiment",

        "start_time_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "status": "running",

        "base_seed": BASE_SEED,

        "seed_strategy": (
            "Unwatermarked generation uses BASE_SEED + "
            "sample_index * 1000. Watermarked generation uses "
            "BASE_SEED + sample_index * 1000 + algorithm_index."
        ),

        "dataset": {
            "path": DATASET_PATH,
            "sha256": calculate_file_hash(DATASET_PATH),
            "selected_sample_count": len(samples),
            "sample_ids": [
                sample["sample_id"] for sample in samples
            ]
        },

        "model": {
            "requested_model": args.model,
            "actual_model": model_name,
            "tokenizer": model_name,
            "model_vocab_size": model.config.vocab_size,
            "tokenizer_length": len(tokenizer)
        },

        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "pytorch": torch.__version__,
            "transformers": transformers.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "device": device,
            "cuda_available": torch.cuda.is_available(),
            "cuda_version": torch.version.cuda
        },

        "generation_settings": {
            "max_new_tokens": args.max_new_tokens,
            "min_new_tokens": args.max_new_tokens,
            "do_sample": True,
            "no_repeat_ngram_size": 4
        },

        "algorithms_requested": ALGORITHMS,
        "algorithms_loaded": list(watermark_objects.keys()),
        "algorithm_load_errors": algorithm_load_errors,
        "algorithm_config_sha256": config_hashes,

        "output_csv": output_path,
        "manifest_file": manifest_path,

        "experiment_role": (
            "Official text-preserving baseline for manipulation attacks."
        ),

        "text_preservation": {
            "enabled": True,
            "columns": [
                "prompt_text",
                "watermarked_text",
                "unwatermarked_text"
            ],
            "encoding": "UTF-8",
            "format": "CSV",
            "shared_unwatermarked_text_repeated_per_algorithm_row": True
        },

        "control_generation_methodology": (
            "One unwatermarked text is generated per input sample "
            "using the shared BaseWatermark generation method. "
            "The same unwatermarked text is evaluated by every "
            "loaded algorithm detector for that sample. Each "
            "algorithm generates its own watermarked text. This "
            "is a shared negative-control design, not independent "
            "unwatermarked generation for each algorithm."
        ),

        "reproducibility_note": (
            "Seeds are reset before each generation. "
            "Exact generated text may still vary across "
            "hardware, library versions and model implementations."
        )
    }

    # Save initial manifest.
    with open(
        manifest_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=4
        )

    # 5. Prepare output columns

    columns = [
        "sample_id",
        "dataset",
        "algorithm",

        # Preserve original and generated text.
        "prompt_text",
        "watermarked_text",
        "unwatermarked_text",

        "prompt_token_count",

        "unwatermarked_generation_seed",
        "watermarked_generation_seed",

        "watermarked_detected",
        "watermarked_score",
        "watermarked_generation_seconds",
        "watermarked_detection_seconds",
        "watermarked_generation_status",
        "watermarked_detection_status",

        "unwatermarked_detected",
        "unwatermarked_score",
        "unwatermarked_generation_seconds",
        "unwatermarked_detection_seconds",
        "unwatermarked_generation_status",
        "unwatermarked_detection_status",

        "error"
    ]

    results = []

    # 6. Run experiments

    algorithm_items = list(watermark_objects.items())

    for sample_index, sample in enumerate(samples, start=1):

        prompt = sample["prompt_text"]

        print("\n======================================")
        print("Sample:", sample["sample_id"])
        print("Progress:", sample_index, "/", len(samples))
        print("======================================")

        # Each sample receives its own common negative seed.
        unwatermarked_seed = (
            BASE_SEED + sample_index * 1000
        )

        # Generate one common unwatermarked text per sample.
        # All loaded detectors receive this identical negative text.

        unwatermarked_text = None
        unwatermarked_generation_time = None
        unwatermarked_generation_error = None

        for watermark in watermark_objects.values():

            try:

                set_seed(unwatermarked_seed)

                start = time.perf_counter()

                unwatermarked_text = (
                    watermark.generate_unwatermarked_text(prompt)
                )

                unwatermarked_generation_time = (
                    time.perf_counter() - start
                )

                break

            except Exception as error:

                unwatermarked_generation_error = str(error)

                print(
                    "Unwatermarked generation failed:",
                    error
                )

        # Test each algorithm.

        for algorithm_index, (algorithm, watermark) in enumerate(
            algorithm_items,
            start=1
        ):

            print("\nRunning:", algorithm)

            watermarked_seed = (
                BASE_SEED
                + sample_index * 1000
                + algorithm_index
            )

            row = {
                "sample_id": sample["sample_id"],
                "dataset": sample["dataset"],
                "algorithm": algorithm,

                "prompt_text": prompt,
                "watermarked_text": "",

                "unwatermarked_text": (
                    unwatermarked_text
                    if unwatermarked_text is not None
                    else ""
                ),

                "prompt_token_count": sample["prompt_token_count"],

                "unwatermarked_generation_seed": unwatermarked_seed,
                "watermarked_generation_seed": watermarked_seed,

                "watermarked_detected": "",
                "watermarked_score": "",
                "watermarked_generation_seconds": "",
                "watermarked_detection_seconds": "",
                "watermarked_generation_status": "not_run",
                "watermarked_detection_status": "not_run",

                "unwatermarked_detected": "",
                "unwatermarked_score": "",
                "unwatermarked_generation_seconds": (
                    unwatermarked_generation_time
                    if unwatermarked_generation_time is not None
                    else ""
                ),
                "unwatermarked_detection_seconds": "",
                "unwatermarked_generation_status": (
                    "success"
                    if unwatermarked_text is not None
                    else "failed"
                ),
                "unwatermarked_detection_status": "not_run",

                "error": ""
            }

            errors = []

            # Generate watermarked text.

            watermarked_text = None

            try:

                set_seed(watermarked_seed)

                start = time.perf_counter()

                watermarked_text = (
                    watermark.generate_watermarked_text(prompt)
                )

                row["watermarked_generation_seconds"] = (
                    time.perf_counter() - start
                )

                row["watermarked_generation_status"] = "success"

                # Preserve actual generated watermarked text.
                row["watermarked_text"] = watermarked_text

                print("Watermarked generation completed.")

            except Exception as error:

                row["watermarked_generation_status"] = "failed"

                errors.append(
                    "Watermarked generation: " + str(error)
                )

                print(
                    "Watermarked generation failed:",
                    error
                )

            # Detect watermarked text.

            if watermarked_text is not None:

                try:

                    start = time.perf_counter()

                    detection = watermark.detect_watermark(
                        watermarked_text
                    )

                    row["watermarked_detection_seconds"] = (
                        time.perf_counter() - start
                    )

                    detected, score = get_detection_result(
                        detection
                    )

                    row["watermarked_detected"] = detected
                    row["watermarked_score"] = score
                    row["watermarked_detection_status"] = "success"

                    print("Watermarked detected:", detected)
                    print("Watermarked score:", score)

                except Exception as error:

                    row["watermarked_detection_status"] = "failed"

                    errors.append(
                        "Watermarked detection: " + str(error)
                    )

                    print(
                        "Watermarked detection failed:",
                        error
                    )

            # Detect common unwatermarked text.

            if unwatermarked_text is not None:

                try:

                    start = time.perf_counter()

                    detection = watermark.detect_watermark(
                        unwatermarked_text
                    )

                    row["unwatermarked_detection_seconds"] = (
                        time.perf_counter() - start
                    )

                    detected, score = get_detection_result(
                        detection
                    )

                    row["unwatermarked_detected"] = detected
                    row["unwatermarked_score"] = score
                    row["unwatermarked_detection_status"] = "success"

                    print("Unwatermarked detected:", detected)
                    print("Unwatermarked score:", score)

                except Exception as error:

                    row["unwatermarked_detection_status"] = "failed"

                    errors.append(
                        "Unwatermarked detection: " + str(error)
                    )

                    print(
                        "Unwatermarked detection failed:",
                        error
                    )

            else:

                row["unwatermarked_detection_status"] = "not_run"

                errors.append(
                    "Unwatermarked generation unavailable: "
                    + str(unwatermarked_generation_error)
                )

            row["error"] = " | ".join(errors)

            results.append(row)

            # Save after every algorithm.
            save_results(
                results,
                output_path,
                columns
            )

    # 7. Update final manifest

    manifest["status"] = "completed"

    manifest["end_time_utc"] = datetime.now(
        timezone.utc
    ).isoformat()

    manifest["total_result_rows"] = len(results)

    manifest["completed_rows"] = sum(
        1 for row in results
        if row["watermarked_detection_status"] == "success"
        and row["unwatermarked_detection_status"] == "success"
    )

    manifest["failed_or_incomplete_rows"] = (
        len(results) - manifest["completed_rows"]
    )

    manifest["output_csv_sha256"] = calculate_file_hash(
        output_path
    )

    manifest["script_sha256"] = calculate_file_hash(
        __file__
    )

    with open(
        manifest_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=4
        )

    print("\n========== EXPERIMENT COMPLETED ==========")

    print("Total result rows:", len(results))

    print("Algorithms:", list(watermark_objects.keys()))

    print(
        "Completed rows:",
        manifest["completed_rows"]
    )

    print(
        "Failed or incomplete rows:",
        manifest["failed_or_incomplete_rows"]
    )

    print("Output CSV:", output_path)

    print("Experiment manifest:", manifest_path)


if __name__ == "__main__":
    main()
