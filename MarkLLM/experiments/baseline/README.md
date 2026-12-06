\# Baseline Watermark Detection Experiment



\## 1. Objective



The objective of this experiment is to compare three watermark detection algorithms:



\- KGW

\- Unigram

\- TextSeal



The algorithms are evaluated using C4 and WikiText samples.



\## 2. Dataset



\- Total samples: 60

\- C4 samples: 30

\- WikiText samples: 30

\- Prompt length: 50 tokens

\- Sampling seed: 42



\## 3. Experimental Methodology



For each dataset sample, one common unwatermarked text is generated.



The same unwatermarked text is passed to all three watermark detectors: KGW, Unigram, and TextSeal.



Each watermark algorithm separately generates its own watermarked text using the same prompt.



This approach provides a common negative example for comparing the false-positive behaviour of the three detectors.



\## 4. Experiment Configuration



\- Model: facebook/opt-1.3b

\- Device: CPU

\- Maximum new tokens: 100

\- Minimum new tokens: 100

\- Sampling: Enabled

\- No-repeat n-gram size: 4

\- Base random seed: 42



\## 5. Evaluation Metrics



The following metrics are calculated:



\- True Positive (TP)

\- False Negative (FN)

\- False Positive (FP)

\- True Negative (TN)

\- Detection Rate

\- False Positive Rate

\- Accuracy

\- Average Generation Time

\- Average Detection Time



\## 6. Baseline Experiment Results



| Algorithm | Detection Rate | False Positive Rate | Accuracy |

|---|---:|---:|---:|

| KGW | 73.33% | 0.00% | 86.67% |

| Unigram | 86.67% | 0.00% | 93.33% |

| TextSeal | 98.33% | 1.67% | 98.33% |



These results are based on 60 watermarked and 60 unwatermarked detection cases per algorithm.



\## 7. Result Validation



\- Total experiment rows: 180

\- Complete rows: 180

\- Failed or incomplete rows: 0

\- Algorithms evaluated: 3



\## 8. Reproducibility



The experiment pipeline records the random seed, model, tokenizer, software versions, device, generation parameters, dataset hash, algorithm configuration hashes, and output file hash.



The reproducibility manifest is saved separately for each run.



\## 9. Experimental Limitation



The shared unwatermarked generation method provides identical negative input to all detectors for each sample. However, the negative examples are not independent across algorithms.



Exact generated outputs may also vary across hardware and software environments.

