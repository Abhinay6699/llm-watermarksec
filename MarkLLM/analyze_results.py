
import os
import argparse
import pandas as pd


DEFAULT_INPUT = "experiments/baseline/results/batch_results.csv"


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


def get_error_segments(row):
    """Split recorded errors into individual messages."""

    error_value = row.get("error", "")

    if pd.isna(error_value) or str(error_value).strip() == "":
        return []

    return [
        part.strip().lower()
        for part in str(error_value).split("|")
        if part.strip()
    ]


def is_stage_valid(row, stage):
    """
    Check whether a particular detection result is valid.

    Watermarked and unwatermarked stages are evaluated
    independently, so one valid result is not discarded
    because the other stage failed.
    """

    detection_column = f"{stage}_detected"
    status_column = f"{stage}_detection_status"

    # A missing detection value is invalid.
    if pd.isna(row[detection_column]):
        return False

    # New CSV files contain explicit detection status.
    if status_column in row.index:
        status = str(row[status_column]).strip().lower()
        return status == "success"

    # Older CSV files do not contain status columns.
    # Use their stage-specific error messages instead.
    errors = get_error_segments(row)

    if stage == "watermarked":

        stage_errors = [
            error for error in errors
            if error.startswith("watermarked:")
        ]

    else:

        stage_errors = [
            error for error in errors
            if (
                error.startswith("unwatermarked detection:")
                or error.startswith("unwatermarked generation")
            )
        ]

    # If an error cannot be assigned to either stage,
    # conservatively exclude both results.
    known_stage_error = any(
        error.startswith("watermarked:")
        or error.startswith("unwatermarked detection:")
        or error.startswith("unwatermarked generation")
        for error in errors
    )

    unknown_errors = [
        error for error in errors
        if not (
            error.startswith("watermarked:")
            or error.startswith("unwatermarked detection:")
            or error.startswith("unwatermarked generation")
        )
    ]

    if unknown_errors:
        return False

    return len(stage_errors) == 0


def main():

    parser = argparse.ArgumentParser(
        description="Analyze watermark experiment results."
    )

    parser.add_argument(
        "--input",
        default=DEFAULT_INPUT,
        help="Input experiment CSV file."
    )

    parser.add_argument(
        "--output",
        default=None,
        help="Output performance summary CSV."
    )

    parser.add_argument(
        "--failure-file",
        default=None,
        help="Output file for failed or incomplete rows."
    )

    args = parser.parse_args()

    input_file = args.input

    if not os.path.exists(input_file):
        raise FileNotFoundError(
            f"Input CSV not found: {input_file}"
        )

    input_directory = os.path.dirname(input_file)
    input_stem = os.path.splitext(
        os.path.basename(input_file)
    )[0]

    # Generate separate output names for different input files.
    output_file = args.output or os.path.join(
        input_directory,
        f"{input_stem}_performance_summary.csv"
    )

    failure_file = args.failure_file or os.path.join(
        input_directory,
        f"{input_stem}_failures.csv"
    )

    # Load results.
    df = pd.read_csv(input_file)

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

    # Convert detection values.
    df["watermarked_detected"] = (
        df["watermarked_detected"].apply(parse_detection)
    )

    df["unwatermarked_detected"] = (
        df["unwatermarked_detected"].apply(parse_detection)
    )

    # Determine validity independently for each detection stage.
    df["_watermarked_valid"] = df.apply(
        lambda row: is_stage_valid(row, "watermarked"),
        axis=1
    )

    df["_unwatermarked_valid"] = df.apply(
        lambda row: is_stage_valid(row, "unwatermarked"),
        axis=1
    )

    summary = []
    failures = []

    # Analyze each algorithm.
    for algorithm in df["algorithm"].dropna().unique():

        group = df[df["algorithm"] == algorithm].copy()

        valid_positive = group[
            group["_watermarked_valid"]
        ]["watermarked_detected"]

        valid_negative = group[
            group["_unwatermarked_valid"]
        ]["unwatermarked_detected"]

        # Count only valid results.
        TP = int((valid_positive == True).sum())
        FN = int((valid_positive == False).sum())

        FP = int((valid_negative == True).sum())
        TN = int((valid_negative == False).sum())

        valid_positive_total = TP + FN
        valid_negative_total = FP + TN

        valid_total = (
            valid_positive_total + valid_negative_total
        )

        # Missing and failed results are reported separately.
        missing_watermarked = int(
            group["watermarked_detected"].isna().sum()
        )

        missing_unwatermarked = int(
            group["unwatermarked_detected"].isna().sum()
        )

        failed_watermarked = int(
            (
                ~group["_watermarked_valid"]
                & group["watermarked_detected"].notna()
            ).sum()
        )

        failed_unwatermarked = int(
            (
                ~group["_unwatermarked_valid"]
                & group["unwatermarked_detected"].notna()
            ).sum()
        )

        detection_rate = (
            TP / valid_positive_total * 100
            if valid_positive_total else None
        )

        false_positive_rate = (
            FP / valid_negative_total * 100
            if valid_negative_total else None
        )

        accuracy = (
            (TP + TN) / valid_total * 100
            if valid_total else None
        )

        # Average generation time uses successful generations.
        generation_times = pd.to_numeric(
            group["watermarked_generation_seconds"],
            errors="coerce"
        )

        if "watermarked_generation_status" in group.columns:

            generation_times = generation_times[
                group["watermarked_generation_status"]
                .fillna("")
                .str.lower()
                .eq("success")
            ]

        avg_generation = generation_times.mean()

        # Average detection time uses valid detection stages.
        watermarked_times = pd.to_numeric(
            group["watermarked_detection_seconds"],
            errors="coerce"
        )

        watermarked_times = watermarked_times[
            group["_watermarked_valid"]
        ]

        unwatermarked_times = pd.to_numeric(
            group["unwatermarked_detection_seconds"],
            errors="coerce"
        )

        unwatermarked_times = unwatermarked_times[
            group["_unwatermarked_valid"]
        ]

        detection_times = pd.concat([
            watermarked_times,
            unwatermarked_times
        ])

        avg_detection = detection_times.mean()

        summary.append({
            "Algorithm": algorithm,
            "TP": TP,
            "FN": FN,
            "FP": FP,
            "TN": TN,

            "Missing_Watermarked": missing_watermarked,
            "Failed_Watermarked": failed_watermarked,

            "Missing_Unwatermarked": missing_unwatermarked,
            "Failed_Unwatermarked": failed_unwatermarked,

            "Valid_Watermarked_Results": valid_positive_total,
            "Valid_Unwatermarked_Results": valid_negative_total,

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

    # Identify failed or incomplete rows.
    for _, row in df.iterrows():

        if (
            not row["_watermarked_valid"]
            or not row["_unwatermarked_valid"]
        ):

            failure_row = row.drop(
                labels=[
                    "_watermarked_valid",
                    "_unwatermarked_valid"
                ]
            ).to_dict()

            failures.append(failure_row)

    # Count rows with both valid detection results.
    complete_rows = int(
        (
            df["_watermarked_valid"]
            & df["_unwatermarked_valid"]
        ).sum()
    )

    # Create output folders.
    for path in [output_file, failure_file]:

        directory = os.path.dirname(path)

        if directory:
            os.makedirs(directory, exist_ok=True)

    # Save summary.
    result = pd.DataFrame(summary)

    result.to_csv(
        output_file,
        index=False
    )

    # Save failure report.
    failure_df = pd.DataFrame(failures)

    if failure_df.empty:
        failure_df = pd.DataFrame(
            columns=[
                column for column in df.columns
                if not column.startswith("_")
            ]
        )

    failure_df.to_csv(
        failure_file,
        index=False
    )

    # Display final results.
    print("\nWATERMARK ALGORITHM PERFORMANCE")

    print(result.to_string(index=False))

    print("\nTOTAL RESULT ROWS:", len(df))

    print("COMPLETE ROWS:", complete_rows)

    print("INCOMPLETE OR FAILED ROWS:", len(failures))

    print("\nPerformance summary saved:", output_file)

    print("Failure report saved:", failure_file)


if __name__ == "__main__":
    main()
