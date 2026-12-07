\# Baseline Watermark Detection Experiment



\## 1. Objective



The objective of this experiment is to compare three watermark detection algorithms:



\- KGW

\- Unigram

\- TextSeal



The algorithms are evaluated using C4 and WikiText samples. This baseline experiment establishes their detection performance before applying manipulation attacks.



\## 2. Dataset



\- Total samples: 60

\- C4 samples: 30

\- WikiText samples: 30

\- Prompt length: 50 tokens

\- Sampling seed: 42



The dataset is stored at:



`experiments/baseline/dataset/samples.jsonl`



\## 3. Experimental Methodology



For each dataset sample:



1\. One common unwatermarked text is generated using the shared `BaseWatermark` method.

2\. The same unwatermarked text is evaluated by KGW, Unigram, and TextSeal.

3\. Each watermark algorithm independently generates its own watermarked text using the same prompt.

4\. Each detector evaluates its corresponding watermarked text and the common unwatermarked text.



This shared negative-control approach ensures that all three detectors are tested against the same unwatermarked input for each sample.



\*\*Important:\*\* The 60 unwatermarked texts are shared across the three algorithms. They are repeated in the CSV rows for convenient comparison; they are not 180 independent negative examples.



\## 4. Experiment Configuration



\- Model: `facebook/opt-1.3b`

\- Device: CPU

\- Maximum new tokens: 100

\- Minimum new tokens: 100

\- Sampling: Enabled

\- No-repeat n-gram size: 4

\- Base random seed: 42



The experiment pipeline records the model, tokenizer, software versions, device, generation parameters, dataset hash, algorithm configuration hashes, and output file hash.



\## 5. Baseline Run History



Three result files represent different stages of the experiment.



| Run | Result file | Purpose |

|---|---|---|

| Historical baseline | `batch\_results.csv` | Original baseline results |

| Reproducibility baseline | `batch\_results\_reproducible.csv` | Seed-controlled experiment with a manifest |

| Official baseline | `official\_text\_preserving\_baseline.csv` | Final baseline with generated texts preserved for manipulation attacks |



The historical and reproducibility results are retained for comparison. They are separate experiment runs and their metrics should not be combined.



The official text-preserving baseline is the reference dataset for the next manipulation-attack stage.



\## 6. Official Text-Preserving Baseline Results



The official baseline contains 180 result rows: 60 samples evaluated by each of the three algorithms.



| Algorithm | Detection Rate | False Positive Rate | Accuracy |

|---|---:|---:|---:|

| KGW | 81.67% | 0.00% | 90.83% |

| Unigram | 88.33% | 0.00% | 94.17% |

| TextSeal | 98.33% | 0.00% | 99.17% |



\### Additional performance metrics



| Algorithm | TP | FN | FP | TN | Avg. Generation Time (s) | Avg. Detection Time (s) |

|---|---:|---:|---:|---:|---:|---:|

| KGW | 49 | 11 | 0 | 60 | 32.357 | 0.101 |

| Unigram | 53 | 7 | 0 | 60 | 35.932 | 0.007 |

| TextSeal | 59 | 1 | 0 | 60 | 33.789 | 3.176 |



TextSeal achieved the highest detection rate and accuracy in this official baseline run.



\## 7. Text Preservation



The official CSV preserves the following text fields:



\- `prompt\_text`

\- `watermarked\_text`

\- `unwatermarked\_text`



This allows the generated texts to be reused for manipulation attacks without generating the original baseline texts again.



The same unwatermarked text for each sample is repeated across algorithm rows. Each algorithm has its own watermarked text.



The original baseline output should remain unchanged when generating attacked versions.



\## 8. Result Validation



Official text-preserving baseline validation:



\- Total experiment rows: 180

\- KGW rows: 60

\- Unigram rows: 60

\- TextSeal rows: 60

\- Complete rows: 180

\- Failed or incomplete rows: 0

\- Missing prompt texts: 0

\- Missing watermarked texts: 0

\- Missing unwatermarked texts: 0

\- Shared unwatermarked controls: 1 per sample



All 180 experiment rows completed successfully.



\## 9. Output Files



The official experiment produces:



\- `official\_text\_preserving\_baseline.csv` — complete experiment results and generated texts.

\- `official\_text\_preserving\_baseline\_manifest.json` — experiment configuration and reproducibility metadata.

\- `official\_text\_preserving\_baseline\_performance\_summary.csv` — calculated performance metrics.

\- `official\_text\_preserving\_baseline\_failures.csv` — failure report.



\## 10. How to Run



From the `MarkLLM` project directory, run the official experiment:



```powershell

python run\_batch\_experiments.py --limit 60 --output experiments/baseline/results/official\_text\_preserving\_baseline.csv

```



Analyze the results:



```powershell

python analyze\_results.py --input experiments/baseline/results/official\_text\_preserving\_baseline.csv

```



\## 11. Reproducibility and Limitations



The pipeline resets random seeds before generation and records experiment metadata in a separate manifest.



Exact generated outputs may still vary across hardware, software versions, or implementations.



The shared unwatermarked control provides the same negative input to all three detectors for each sample. Therefore, negative examples are shared across algorithms rather than independently generated for each one.



The official baseline is the reference for subsequent manipulation-attack experiments.

