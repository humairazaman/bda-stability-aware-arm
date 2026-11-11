
# BDA Stability-Aware ARM — Progress Tracker

## Environment Setup
Date: 11 November 2026

### System
- OS: Windows 11 + WSL2 Ubuntu 24.04.2 LTS
- CPU: Intel Core i5-1235U
- Physical RAM: 7.73 GB
- Ubuntu Python: 3.12.3
- Java: OpenJDK 17.0.21.0.3
- PySpark: 4.3.0
- NumPy: 2.2.6
- Py4J: 0.10.9.9

### Project
- Root: /home/humaira/projects/bda_stability_aware_arm
- Virtual environment: .venv
- Dependency snapshot: requirements.lock
- Configuration: configs/environment.yaml

### Spark Configuration
- Master: local[2]
- Driver memory: 2g
- Shuffle partitions: 4

### Completed Verification
- [x] Windows hardware and WSL2 verified
- [x] Ubuntu, Python and Java versions checked
- [x] OpenJDK 17 installed
- [x] Python virtual environment created
- [x] VS Code connected to WSL Ubuntu
- [x] PySpark installed
- [x] Hello PySpark test passed
- [x] DataFrame test passed
- [x] Parquet read/write test passed
- [x] FP-Growth frequent itemset test passed
- [x] FP-Growth association rules generated
- [x] Python dependency check passed
- [x] Six CSV files copied and byte-compared successfully
- [x] Temporary smoke-test scripts removed
- [x] Initial requirements.lock created

### Dataset
Source: Thailand TRAMS Road Accident Data
Years: 2019–2024
File count: 6
Location: data/raw/trams_2019_2024/

CSV schema, encoding and actual record counts:
NOT YET VERIFIED.

### Research Implementation
Status: NOT STARTED

### Pending
- [ ] Record requirements.lock SHA-256 hash
- [ ] Initialize Git repository and .gitignore
- [ ] Record dataset file hashes and provenance
- [ ] Profile CSV encoding, schema and row counts
- [ ] Resolve original-paper reproduction blockers
- [ ] Implement shared preprocessing
- [ ] Reproduce original Apriori methodology
- [ ] Implement Spark stability-aware extension
