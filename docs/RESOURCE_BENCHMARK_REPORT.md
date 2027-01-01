# CareerLens AI — Local CPU Resource Benchmark Report

Measured locally on Windows CPU (`Python 3.12.10`, `torch-2.16.0+cpu`, `transformers-5.27.1`) in isolated processes.

## 1. Memory Consumption (Process Working Set / Peak RSS)
| Stage | RSS (MB) | Peak RSS (MB) | Private Bytes (MB) |
|---|---:|---:|---:|
| Baseline Python process | 12.5 | 12.5 | 7.4 |
| After FastAPI + ML imports | 116.9 | 116.9 | 318.8 |
| After DistilBERT (`distilbert`) load | 655.6 | 662.1 | 881.3 |
| After SBERT (`all-mpnet-base-v2`) load | 1103.5 | 1103.5 | 1326.0 |
| After classification + analysis inference | 1110.3 | 1110.3 | 1326.7 |

## 2. Startup & Inference Latencies (Local CPU)
| Configuration | Startup Load Time | Classification Latency | Semantic Latency | Complete Analysis Latency |
|---|---:|---:|---:|---:|
| **A: DistilBERT only** (`LOAD_PRETRAINED_SBERT=false`) | 6.26 s | 36.5 ms | — (TF-IDF fallback) | 11.1 ms |
| **B: DistilBERT + SBERT MPNet** (`LOAD_PRETRAINED_SBERT=true`) | 8.45 s (`6.31s + 2.15s`) | 30.3 ms | 131.0 ms | 115.5 ms |

## 3. Hosting RAM Conclusions
- **512 MB Free Tier:** Insufficient for DistilBERT (`655.6 MB` RSS) or DistilBERT + MPNet (`1,110.3 MB` Peak RSS).
- **Recommended Minimum for Full Production Serving:** **2 GB RAM** instance when serving DistilBERT + SBERT `all-mpnet-base-v2` simultaneously.
