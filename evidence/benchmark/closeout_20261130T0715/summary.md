id        : T-42
timestamp : 2026-11-30T07:18:13Z
commit    : 11db4ca
command   : python scripts/w2d_benchmark.py --steps api,inference,cadvisor --warmup 30 --output-dir evidence/benchmark/closeout_20261130T0715 --append
result    : PASS
owner     : lois

| scenario | run | requests | errors | throughput/s | p50 ms | p95 ms | p99 ms | status |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| dq-runtime | 1 | 1 | 0 |  | 41216.688900021836 | 41216.688900021836 | 41216.688900021836 | pass |
| training | 1 | 1 | 0 |  | 46165.409399895 | 46165.409399895 | 46165.409399895 | pass |
| api-latest | 1 | 100 | 0 | 40.697 | 22.874 | 36.779 | 38.887 | pass |
| api-latest | 2 | 100 | 0 | 35.038 | 24.216 | 44.689 | 79.083 | pass |
| api-latest | 3 | 100 | 0 | 35.739 | 25.509 | 40.005 | 67.565 | pass |
| api-range-14d | 1 | 100 | 0 | 7.043 | 130.225 | 212.405 | 382.943 | pass |
| api-range-14d | 2 | 100 | 0 | 7.239 | 117.966 | 239.609 | 383.18 | pass |
| api-range-14d | 3 | 100 | 0 | 6.644 | 135.058 | 251.557 | 381.16 | pass |
| inference | 1 | 100 | 0 | 30.575 | 30.722 | 42.337 | 57.702 | pass |
| cadvisor-host-cpu | 1 | 2 | 0 |  |  |  |  | pass |
| cadvisor-host-memory | 1 | 2 | 0 |  |  |  |  | pass |

Bottleneck conclusion: No measured target exceeded; closest row was dq-runtime runtime at 0.34x its target.

Partial rows are expected when the champion registry is empty or gold has fewer than three labelled event dates; the detail column records the measured cause.

Raw rows: `matrix.csv`, `matrix.json`; container samples: `resources.csv`.
