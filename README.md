# Stability-Aware and Cross-Regional Analysis of Road-Accident Association Rules

## Overview

This repository contains the implementation and evaluation of a Big Data Analytics project focused on the **regional and temporal reliability of road-accident association rules**.

The project reproduces and extends two published road-safety studies:

1. **Study 1:** *Association Rule Mining of Road Traffic Accidents in Thailand*The baseline Apriori workflow is reconstructed using Thailand Road Traffic Accident Management System (TRAMS) records and extended with a **stability-aware cross-regional evaluation framework** using Apache Spark FP-Growth.
2. **Study 2:** *Improving Road Safety in Smart Cities Using Machine Learning Techniques*
   The reproduced workflow includes predictive modelling and association-rule mining. The BDA extension focuses on **Spark FP-Growth**, direct cross-regional comparison between Rawalpindi and Toronto, and temporal consistency analysis.

The main objective is to move beyond discovering locally strong rules and evaluate whether road-accident associations remain reliable across **different regions and time periods**.

## Project Objectives

- Reproduce the methodology of the selected baseline road-accident studies.
- Build a clean and reproducible preprocessing pipeline for multi-source road-accident data.
- Implement association-rule mining using **Apriori**.
- Implement mandatory Big Data Analytics processing using **Apache Spark / PySpark FP-Growth**.
- Evaluate association rules across multiple geographical regions.
- Introduce a **stability-aware rule-selection strategy** for Study 1.
- Perform leakage-safe leave-one-region-out held-out evaluation.
- Evaluate temporal persistence of selected rules.
- Compare stability-aware ranking with conventional rule-selection methods.
- Examine cross-regional and temporal consistency in Study 2.

## Big Data Analytics Techniques

The project implements multiple BDA techniques studied in the course:

### 1. Apriori Association Rule Mining

Used for baseline reproduction and frequent-itemset / association-rule generation.

### 2. Apache Spark FP-Growth

Used for scalable frequent-pattern mining, regional rule discovery, transaction processing, and cross-regional evaluation.

### Additional Analytical Components

- Class association rule analysis
- Rule pruning
- Cross-regional validation
- Stability-aware rule ranking
- Sensitivity analysis
- Temporal validation
- Coefficient-of-variation based temporal consistency analysis
- Machine-learning and deep-learning reproduction in Study 2

## Study 1 — Thailand Road-Accident ARM Reproduction and Stability-Aware Extension

### Baseline Paper

**S. Kuptabut and S. Songleknok, “Association Rule Mining of Road Traffic Accidents in Thailand,” 2025.**

### Dataset

Thailand Road Traffic Accident Management System (**TRAMS**) records covering **2019–2024**.

Historical source records:

- Total parsed records: **149,906**
- Records from Bangkok, Chonburi, and Nakhon Ratchasima: **23,862**
- Final eligible mining transactions: **10,656**

Regional distribution:

| Province          | Eligible Transactions |
| ----------------- | --------------------: |
| Bangkok           |                 5,112 |
| Chonburi          |                 3,140 |
| Nakhon Ratchasima |                 2,404 |
| **Total**   |      **10,656** |

### Baseline Apriori Results

Primary configuration:

- Minimum support: **0.01**
- Minimum confidence: **0.40**
- Lift filter: **> 1**

| Stage                 |  Count |
| --------------------- | -----: |
| Frequent itemsets     | 20,308 |
| Raw association rules | 57,769 |
| Rules with lift > 1   | 48,458 |
| Pruned rules          | 33,365 |

RandomOverSampler and recovered-date branches were evaluated separately as sensitivity analyses.

## Stability-Aware Cross-Regional Extension

Study 1 uses a **leave-one-region-out** protocol.

For every fold:

- Two provinces are used as discovery regions.
- The third province is held out.
- The held-out region is not used during FP-Growth mining, metric calculation, ranking, or rule selection.
- Selected rule IDs are locked before held-out evaluation.

### Discovery Folds

| Held-Out Region   | Discovery Transactions | Frequent Itemsets | Candidate Rules |
| ----------------- | ---------------------: | ----------------: | --------------: |
| Bangkok           |                  5,544 |             6,773 |           1,422 |
| Chonburi          |                  7,516 |             6,517 |           1,352 |
| Nakhon Ratchasima |                  8,252 |             6,758 |           1,364 |
| **Total**   |                     — |  **20,048** | **4,138** |

### Stability Score

```text
Stability Score =
Mean Discovery Confidence
− λ × Confidence Range
```

Primary configuration:

```text
λ = 0.5
K = 25 selected rules per method
```

Evidence requirements in each discovery region:

- Antecedent count ≥ 20
- Joint count ≥ 5
- Support ≥ 0.002
- Lift > 1

### Compared Rule-Selection Methods

1. Stability-aware ranking
2. Pooled confidence
3. Pooled lift
4. Confidence-filter / support ranking

### Primary Held-Out Retention

| Method                      | Bangkok | Chonburi | Nakhon Ratchasima |   Mean Retention |
| --------------------------- | ------: | -------: | ----------------: | ---------------: |
| Stability-Aware             |   21/25 |    15/25 |             16/25 | **69.33%** |
| Pooled Confidence           |   21/25 |    15/25 |             15/25 |           68.00% |
| Pooled Lift                 |   13/25 |    18/25 |             15/25 |           61.33% |
| Confidence-Filter / Support |   15/25 |    25/25 |             18/25 | **77.33%** |

The stability-aware selector slightly outperformed pooled confidence under the primary configuration, but confidence-filter/support achieved the highest overall mean retention.

### Sensitivity Analysis

| Configuration                             |   Mean Retention |
| ----------------------------------------- | ---------------: |
| Primary: support = 0.01, K = 25, λ = 0.5 |           69.33% |
| minSupport = 0.005                        |           68.00% |
| minSupport = 0.02                         | **94.67%** |
| K = 50                                    |           78.00% |
| λ = 0                                    |           66.67% |
| λ = 1                                    |           73.33% |
| Stronger evidence requirements            |           81.33% |
| Discovery-size-weighted confidence        |           70.67% |

The **94.67%** result is the best tested sensitivity setting, not a universal optimum.

## Temporal Validation — Study 1

The locked historical rule sets were evaluated on later accident records without reselection.

### Temporal Retention

| Method                      | 2025 Full Year | 2026 Jan–Oct |
| --------------------------- | -------------: | ------------: |
| Stability-Aware             |          39/75 |         22/75 |
| Pooled Confidence           |          35/75 |         18/75 |
| Pooled Lift                 |          38/75 |         29/75 |
| Confidence-Filter / Support |          52/75 |         59/75 |

### Matched January–October Windows

| Method                      | Historical |  2025 |  2026 |
| --------------------------- | ---------: | ----: | ----: |
| Stability-Aware             |      51/75 | 32/75 | 22/75 |
| Pooled Confidence           |      49/75 | 30/75 | 18/75 |
| Pooled Lift                 |      44/75 | 35/75 | 29/75 |
| Confidence-Filter / Support |      59/75 | 55/75 | 59/75 |

The spatial-temporal analysis contained **190 fold-rule records**:

- 47 regionally and temporally stable
- 5 regionally stable but temporally unstable
- 36 regionally unstable but temporally stable
- 36 unstable on both dimensions
- 66 with insufficient temporal evidence

These results show that **regional stability does not automatically imply temporal stability**.

## Study 2 — Smart-City Road-Safety Reproduction and Cross-Regional Analysis

### Baseline Paper

**M. S. Abid et al., “Improving Road Safety in Smart Cities Using Machine Learning Techniques,” 2026.**

### Reproduction Datasets

#### Toronto KSI Classification Dataset

- File: `KSILatest (1).csv`
- Records: **16,578**
- Columns: **43**
- Source identified in the notebook: Toronto Public Safety Data Portal

#### Rawalpindi Association-Rule Dataset

- File: `RTA Data 2020 to July 2023.xlsx`
- Records: **46,189**
- Columns: **25**
- Source identified in the notebook: District Emergency Office, Rawalpindi

### Reproduced Predictive Models

Machine-learning models:

- Random Forest
- Support Vector Machine
- XGBoost

Deep-learning models:

- BiLSTM
- ATTR-LSTM
- KNN-LSTM
- W-CNN-LSTM

The predictive models are included as reproduction evidence. The main BDA contribution of Study 2 focuses on association-rule mining and Spark FP-Growth.

## Study 2 — Spark FP-Growth Extension

Regional transaction populations:

- Rawalpindi: **33,962**
- Toronto: **1,870**

Common transaction categories:

- Motorcycle
- Car
- Bicycle
- Truck

FP-Growth configuration:

```text
minSupport = 0.02
minConfidence = 0.50
```

### Main Regional Rules

| Region / Rule                 | Support | Confidence |   Lift |
| ----------------------------- | ------: | ---------: | -----: |
| Rawalpindi: Car → Motorcycle |  0.1516 |     0.6223 | 0.7037 |
| Toronto: Motorcycle → Car    |  0.1203 |     0.7705 | 0.8305 |
| Toronto: Bicycle → Car       |  0.0850 |     0.8112 | 0.8743 |

Although some rules have relatively high confidence, their lift values remain below 1. This shows why confidence should not be interpreted independently of regional marginal distributions.

## Study 2 — Temporal Consistency

The Car–Motorcycle relationship was evaluated over **2020–2022**.

### Transaction Counts

| Region     |   2020 |   2021 |   2022 |
| ---------- | -----: | -----: | -----: |
| Rawalpindi | 10,358 | 11,585 | 12,019 |
| Toronto    |    612 |    581 |    677 |

### Temporal Summary

| Region     | Mean Pair Support | Mean Confidence | Confidence CV | Mean Lift | Lift CV |
| ---------- | ----------------: | --------------: | ------------: | --------: | ------: |
| Rawalpindi |            0.1514 |          0.6215 |       1.7398% |    0.7029 | 1.4509% |
| Toronto    |            0.1201 |          0.7697 |       4.7206% |    0.8295 | 5.1778% |

The selected vehicle relationship remained observable across all three years, while its strength and direction remained region-dependent.

## Cross-Study Interpretation

The two studies use complementary evaluation designs.

**Study 1 focuses on:**

- Stability-aware rule selection
- Leakage-safe leave-one-region-out validation
- Held-out regional transferability
- Later temporal persistence

**Study 2 focuses on:**

- Direct cross-regional comparison
- Regional support, confidence, and lift
- Rawalpindi–Toronto differences
- Within-region temporal consistency

The two studies are **not treated as identical experimental protocols**. Instead, they jointly demonstrate that association-rule reliability should be evaluated across geography, time, and mining configurations.

## Repository Structure

```text
bda-stability-aware-arm/
├── configs/
├── experiments/
├── src/
│   └── bda_arm/
├── stability_aware_extension/
├── .gitignore
├── AGENTS.md
├── requirements.lock
└── README.md
```

## Experimental Environment — Study 1

| Component          | Configuration        |
| ------------------ | -------------------- |
| Operating System   | Windows 11 with WSL2 |
| WSL Distribution   | Ubuntu 24.04.2       |
| Processor          | Intel Core i5-1235U  |
| Physical Memory    | 7.73 GB RAM          |
| Python             | 3.12.3               |
| Java               | OpenJDK 17           |
| PySpark            | 4.3.0                |
| Spark Master       | `local[2]`         |
| Driver Memory      | 2 GB                 |
| Shuffle Partitions | 4                    |

Study 2 reproduction was executed in Google Colab with Python 3.13.16 and PyCaret 4.0.0a8. Its Spark extension used Spark 4.0.5.

## Installation

Clone the repository:

```bash
git clone https://github.com/humairazaman/bda-stability-aware-arm.git
cd bda-stability-aware-arm
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project dependencies using the versions recorded in `requirements.lock`.

The project also requires:

- Java 17
- Apache Spark / PySpark
- Python 3.x

Because the baseline reproduction and extension experiments are stored in separate project folders, consult the corresponding source files before executing a specific workflow.

## Reproducibility Notes

- Primary Study 1 mining uses **observed, unresampled transactions**.
- RandomOverSampler experiments are reported as sensitivity analyses.
- Held-out regions are excluded before FP-Growth fitting and rule selection.
- Rule IDs are locked before held-out evaluation.
- The 2025 and 2026 temporal cohorts are evaluated without reselection.
- Study 2 uses direct regional comparison rather than leave-one-region-out validation.
- Numerical results from Study 1 and Study 2 are not interpreted as directly comparable performance scores.

## Key Findings

- Stability-aware selection achieved **69.33%** mean held-out retention under the primary Study 1 setting.
- Pooled confidence achieved **68.00%**.
- Confidence-filter/support achieved the highest primary mean retention at **77.33%**.
- The best tested Study 1 sensitivity setting reached **94.67%** retention with `minSupport = 0.02`.
- Regional transferability did not guarantee temporal persistence.
- Rawalpindi and Toronto showed substantially different vehicle distributions and association-rule directions.
- Study 2 temporal CV values showed lower within-region variation in Rawalpindi than Toronto.
- Strong confidence alone was insufficient to establish a positive association when lift remained below 1.

## Deliverables

This repository supports the required project deliverables:

- Clean source-code repository
- Python preprocessing pipelines
- Apache Spark / PySpark FP-Growth implementation
- Multiple BDA techniques
- Baseline-paper reproduction
- Cross-regional analysis
- Stability-aware evaluation
- Temporal validation
- Sensitivity analysis
- Comparative project report
- Presentation slides

## Authors

**Humaira Zaman — 538707**
**Hamna Zaheer — 538979**

Department of Computer Science

## References

1. M. S. Abid, M. Hussain, S. Nabi, T. Sehar, D. Hussain, and Y. H. Gu, *Improving Road Safety in Smart Cities Using Machine Learning Techniques*, Scientific Reports, 2026.
2. R. Agrawal and R. Srikant, *Fast Algorithms for Mining Association Rules in Large Databases*, Proceedings of the 20th International Conference on Very Large Data Bases, 1994.
3. J. Han, J. Pei, and Y. Yin, *Mining Frequent Patterns without Candidate Generation*, Proceedings of the ACM SIGMOD International Conference on Management of Data, 2000.
4. S. Kuptabut and S. Songleknok, *Association Rule Mining of Road Traffic Accidents in Thailand*, Engineering, Technology & Applied Science Research, 2025.

## Data Notice

This repository is intended for academic coursework and research reproduction.

Road-accident datasets may be subject to the terms and redistribution policies of their original providers. Large or restricted raw datasets should be obtained from the original data sources rather than redistributed through this repository.
