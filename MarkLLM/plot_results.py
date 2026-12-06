
import pandas as pd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import os

file_path = "experiments/baseline/results/performance_summary.csv"
output_dir = "experiments/baseline/results"

df = pd.read_csv(file_path)

# Graph 1: Detection Rate
plt.figure(figsize=(8, 5))
plt.bar(df["Algorithm"], df["Detection_Rate_Percent"])
plt.title("Watermark Detection Rate Comparison")
plt.xlabel("Algorithm")
plt.ylabel("Detection Rate (%)")
plt.ylim(0, 100)
plt.tight_layout()
plt.savefig(os.path.join(output_dir, "detection_rate.png"))
plt.close()

# Graph 2: Accuracy
plt.figure(figsize=(8, 5))
plt.bar(df["Algorithm"], df["Accuracy_Percent"])
plt.title("Algorithm Accuracy Comparison")
plt.xlabel("Algorithm")
plt.ylabel("Accuracy (%)")
plt.ylim(0, 100)
plt.tight_layout()
plt.savefig(os.path.join(output_dir, "accuracy.png"))
plt.close()

# Graph 3: Detection Time
plt.figure(figsize=(8, 5))
plt.bar(df["Algorithm"], df["Avg_Detection_Seconds"])
plt.title("Average Detection Time Comparison")
plt.xlabel("Algorithm")
plt.ylabel("Detection Time (seconds)")
plt.tight_layout()
plt.savefig(os.path.join(output_dir, "detection_time.png"))
plt.close()

print("All three graphs saved successfully!")
