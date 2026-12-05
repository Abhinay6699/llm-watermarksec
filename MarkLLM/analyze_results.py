
import pandas as pd

file_path = "experiments/baseline/results/batch_results.csv"

df = pd.read_csv(file_path)

# Convert detection results into Boolean values
def to_bool(value):
    return str(value).strip().lower() == "true"

df["watermarked_detected"] = df["watermarked_detected"].apply(to_bool)
df["unwatermarked_detected"] = df["unwatermarked_detected"].apply(to_bool)

summary = []

for algorithm in df["algorithm"].unique():

    group = df[df["algorithm"] == algorithm]

    # Confusion matrix values
    TP = group["watermarked_detected"].sum()
    FN = len(group) - TP

    FP = group["unwatermarked_detected"].sum()
    TN = len(group) - FP

    total = TP + FN + FP + TN

    detection_rate = TP / (TP + FN) * 100 if TP + FN else 0
    false_positive_rate = FP / (FP + TN) * 100 if FP + TN else 0
    accuracy = (TP + TN) / total * 100 if total else 0

    avg_generation_time = group["watermarked_generation_seconds"].mean()

    avg_detection_time = (
        group["watermarked_detection_seconds"].mean()
        + group["unwatermarked_detection_seconds"].mean()
    ) / 2

    summary.append({
        "Algorithm": algorithm,
        "TP": TP,
        "FN": FN,
        "FP": FP,
        "TN": TN,
        "Detection_Rate_Percent": round(detection_rate, 2),
        "False_Positive_Rate_Percent": round(false_positive_rate, 2),
        "Accuracy_Percent": round(accuracy, 2),
        "Avg_Watermarked_Generation_Seconds": round(avg_generation_time, 3),
        "Avg_Detection_Seconds": round(avg_detection_time, 3)
    })

result = pd.DataFrame(summary)

print("\nWATERMARK ALGORITHM PERFORMANCE")
print(result.to_string(index=False))

result.to_csv(
    "experiments/baseline/results/performance_summary.csv",
    index=False
)

print("\nSummary saved successfully!")
