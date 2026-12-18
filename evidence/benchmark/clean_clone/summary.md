id        : T-42
timestamp : 2026-12-18T14:48:07Z
commit    : 752b76e
command   : python scripts/w2d_benchmark.py --smoke --steps api,inference,throughput --output-dir evidence/benchmark/clean_clone
result    : PARTIAL
owner     : lois

| scenario | run | requests | errors | throughput/s | p50 ms | p95 ms | p99 ms | status |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| api-latest | 1 | 20 | 0 | 43.084 | 22.68 | 25.71 | 30.571 | pass |
| api-range-14d | 1 | 20 | 0 | 19.007 | 50.907 | 61.617 | 64.027 | pass |
| inference | 1 | 20 | 0 | 38.81 | 24.271 | 35.053 | 36.195 | partial |
| throughput-replay | 1 | 1000 | 0 | 100.073 | 10.097 | 47.7 | 440.101 | pass |

Bottleneck conclusion: Bottleneck: throughput-replay throughput is 9.99x its target; inspect the row detail and resource sample. Partial blockers: inference.

Partial rows are expected when the champion registry is empty or gold has fewer than three labelled event dates; the detail column records the measured cause.

Raw rows: `matrix.csv`, `matrix.json`; container samples: `resources.csv`.
