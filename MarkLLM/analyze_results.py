
import pandas as pd
import os

# Input and output files
INPUT_FILE = "experiments/baseline/results/batch_results.csv"

OUTPUT_FILE = "experiments/baseline/results/performance_summary.csv"

FAILURE_FILE = "experiments/baseline/results/experiment_failures.csv"


def parse_detection(value):
    """Convert detection values into True, False, or None."""

    if pd.isna(value) or str(value).strip() == "":
        return None

    value = str(value).strip().lower()

    if value == "true":
        return True

    if value == "false":
        return False

    return None


# Load experiment results
df = pd.read_csv(INPUT_FILE)

# Check required columns
required_columns = [
    "algorithm",
    "watermarked_detected",
    "unwatermarked_detected",
    "watermarked_generation_seconds",
    "watermarked_detection_seconds",
    "unwatermarked_detection_seconds",
    "error"
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )


# Convert detection columns
df["watermarked_detected"] = (
    df["watermarked_detected"].apply(parse_detection)
)

df["unwatermarked_detected"] = (
    df["unwatermarked_detected"].apply(parse_detection)
)


summary = []
failures = []


# Analyze each algorithm
for algorithm in df["algorithm"].dropna().unique():

    group = df[df["algorithm"] == algorithm].copy()

    # Count only valid detection results
    positive = group["watermarked_detected"].dropna()
    negative = group["unwatermarked_detected"].dropna()

    TP = int((positive == True).sum())
    FN = int((positive == False).sum())

    FP = int((negative == True).sum())
    TN = int((negative == False).sum())

    missing_watermarked = int(
        group["watermarked_detected"].isna().sum()
    )

    missing_unwatermarked = int(
        group["unwatermarked_detected"].isna().sum()
    )

    positive_total = TP + FN
    negative_total = FP + TN

    valid_total = positive_total + negative_total

    # Calculate performance metrics
    detection_rate = (
        TP / positive_total * 100
        if positive_total else None
    )

    false_positive_rate = (
        FP / negative_total * 100
        if negative_total else None
    )

    accuracy = (
        (TP + TN) / valid_total * 100
        if valid_total else None
    )

    # Calculate average generation time
    avg_generation = pd.to_numeric(
        group["watermarked_generation_seconds"],
        errors="coerce"
    ).mean()

    # Calculate average detection time
    detection_times = pd.concat([
        pd.to_numeric(
            group["watermarked_detection_seconds"],
            errors="coerce"
        ),
        pd.to_numeric(
            group["unwatermarked_detection_seconds"],
            errors="coerce"
        )
    ])

    avg_detection = detection_times.mean()

    # Store summary
    summary.append({
        "Algorithm": algorithm,
        "TP": TP,
        "FN": FN,
        "FP": FP,
        "TN": TN,
        "Missing_Watermarked": missing_watermarked,
        "Missing_Unwatermarked": missing_unwatermarked,

        "Detection_Rate_Percent": (
            round(detection_rate, 2)
            if detection_rate is not None else ""
        ),

        "False_Positive_Rate_Percent": (
            round(false_positive_rate, 2)
            if false_positive_rate is not None else ""
        ),

        "Accuracy_Percent": (
            round(accuracy, 2)
            if accuracy is not None else ""
        ),

        "Avg_Watermarked_Generation_Seconds": (
            round(avg_generation, 3)
            if pd.notna(avg_generation) else ""
        ),

        "Avg_Detection_Seconds": (
            round(avg_detection, 3)
            if pd.notna(avg_detection) else ""
        )
    })

    # Identify failed or incomplete rows
    for _, row in group.iterrows():

        error_value = row.get("error", "")

        has_error = (
            pd.notna(error_value)
            and str(error_value).strip() != ""
        )

        has_missing_result = (
            pd.isna(row["watermarked_detected"])
            or pd.isna(row["unwatermarked_detected"])
        )

        if has_error or has_missing_result:
            failures.append(row.to_dict())


# Create output folder
os.makedirs(
    os.path.dirname(OUTPUT_FILE),
    exist_ok=True
)


# Save performance summary
result = pd.DataFrame(summary)

result.to_csv(
    OUTPUT_FILE,
    index=False
)


# Save failure report
failure_df = pd.DataFrame(failures)

failure_df.to_csv(
    FAILURE_FILE,
    index=False
)


# Calculate complete rows
complete_rows = 0

for _, row in df.iterrows():

    error_value = row.get("error", "")

    has_error = (
        pd.notna(error_value)
        and str(error_value).strip() != ""
    )

    has_both_results = (
        pd.notna(row["watermarked_detected"])
        and pd.notna(row["unwatermarked_detected"])
    )

    if has_both_results and not has_error:
        complete_rows += 1


# Display final results
print("\nWATERMARK ALGORITHM PERFORMANCE")

print(result.to_string(index=False))

print("\nTOTAL RESULT ROWS:", len(df))

print("COMPLETE ROWS:", complete_rows)

print("INCOMPLETE OR FAILED ROWS:", len(failures))

print("\nPerformance summary saved:", OUTPUT_FILE)

print("Failure report saved:", FAILURE_FILE)
