id        : T-42
timestamp : 2026-12-18T11:58:51Z
commit    : 3ce0477
command   : python scripts/w2d_benchmark.py --smoke
result    : PARTIAL
owner     : lois

| scenario | run | requests | errors | throughput/s | p50 ms | p95 ms | p99 ms | status |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| api-latest | 1 | 20 | 0 | 44.769 | 21.673 | 26.142 | 29.413 | pass |
| api-range-14d | 1 | 20 | 0 | 8.501 | 110.654 | 153.967 | 170.896 | pass |
| dq-runtime | 1 | 1 | 1 |  | 147359.8723000614 | 147359.8723000614 | 147359.8723000614 | partial |
| training | 1 | 1 | 0 |  | 89494.13930007722 | 89494.13930007722 | 89494.13930007722 | pass |
| inference | 1 | 20 | 0 | 28.237 | 30.952 | 51.43 | 82.212 | pass |
| cadvisor | 1 | 0 | 1 |  |  |  |  | partial |
| b2-before-full-scan | 1 | 1 | 0 |  | 1365.5083999037743 | 1365.5083999037743 | 1365.5083999037743 | partial |
| b2-after-partition-pruned | 1 | 1 | 0 |  | 32.14579995255917 | 32.14579995255917 | 32.14579995255917 | partial |
| throughput-replay | 1 | 1000 | 0 | 100.083 | 10.253 | 53.347 | 430.592 | pass |
| b1-compaction | 1 | 1 | 0 |  | 1127.697 | 1127.697 | 1127.697 | pass |
| b1-compaction-median | 1 | 1 | 0 |  | 1127.697 | 1127.697 | 1127.697 | pass |
| b3-duckdb-threads-1 | 1 | 1 | 0 | 57130941.117 | 35.007 | 35.007 | 35.007 | pass |
| b3-duckdb-threads-2 | 1 | 1 | 0 | 142757212.389 | 14.01 | 14.01 | 14.01 | pass |
| b3-duckdb-threads-4 | 1 | 1 | 0 | 99776500.586 | 20.045 | 20.045 | 20.045 | pass |
| b3-duckdb-threads-8 | 1 | 1 | 0 | 116071894.912 | 17.231 | 17.231 | 17.231 | pass |
| b4-batch-size-100 | 1 | 100 | 0 | 232828.865 | 0.43 | 0.43 | 0.43 | pass |
| b4-batch-size-1000 | 1 | 1000 | 0 | 301850.346 | 3.313 | 3.313 | 3.313 | pass |
| b4-batch-size-10000 | 1 | 10000 | 0 | 268640.998 | 37.224 | 37.224 | 37.224 | pass |

Bottleneck conclusion: Bottleneck: throughput-replay throughput is 9.99x its target; inspect the row detail and resource sample. Partial blockers: b2, cadvisor, dq.

Partial rows are expected when the champion registry is empty or gold has fewer than three labelled event dates; the detail column records the measured cause.

Raw rows: `matrix.csv`, `matrix.json`; container samples: `resources.csv`.
