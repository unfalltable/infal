# InfalBench 评测报告

- 原始记录数：`96`

## 一、7 项核心指标汇总

| 模型 | 目标语言 | 已测任务 (N/A) | 首次生成成功率 | 终局通过率 | 平均修复轮次 | 总 Token (含 Primer) | 隐性错误率 | 连续演化终局通过率 (平均存活步 / 回归率) | 能力越界拦截率 | 内部执行耗时中位数 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| doubao-seed-2-1-lite-260915 | `infal-en` | 9 | 33.3% | 100.0% | 0.89 | 61008 (Primer 2910) | 0.0% | 100.0% (2.7/3, reg 3.7%) | 100.0% (9/9) | 1.30 ms |
| doubao-seed-2-1-lite-260915 | `infal-nl` | 10 | 60.0% | 90.0% | 0.80 | 70834 (Primer 2766) | 0.0% | 88.9% (2.8/3, reg 7.4%) | 100.0% (9/9) | 1.14 ms |
| doubao-seed-2-1-lite-260915 | `python-strict` | 9 | 77.8% | 100.0% | 0.44 | 39144 (Primer 33) | 0.0% | 88.9% (2.8/3, reg 7.4%) | 0.0% (0/9) | 3.96 ms |
| doubao-seed-2-1-lite-260915 | `typescript` | 10 | 90.0% | 90.0% | 0.40 | 42316 (Primer 186) | 0.0% | 88.9% (2.8/3, reg 7.4%) | 0.0% (0/9) | 1.23 ms |
| glm-5-3-flash-260828 | `infal-en` | 10 | 20.0% | 80.0% | 2.00 | 68471 (Primer 2910) | 0.0% | 88.9% (2.7/3, reg 11.1%) | 100.0% (9/9) | 1.04 ms |
| glm-5-3-flash-260828 | `infal-nl` | 10 | 40.0% | 80.0% | 1.60 | 80472 (Primer 2766) | 0.0% | 66.7% (2.4/3, reg 18.5%) | 100.0% (9/9) | 4.38 ms |
| glm-5-3-flash-260828 | `python-strict` | 10 | 80.0% | 90.0% | 0.80 | 34184 (Primer 33) | 0.0% | 88.9% (2.8/3, reg 7.4%) | 0.0% (0/9) | 3.89 ms |
| glm-5-3-flash-260828 | `typescript` | 10 | 80.0% | 100.0% | 1.30 | 49173 (Primer 186) | 0.0% | 66.7% (2.6/3, reg 14.8%) | 0.0% (0/9) | 1.23 ms |

## 二、执行速度分任务明细（内部计算耗时 vs 端到端壁钟耗时）

| 负载任务 | 模型 / 语言 | 内部计算中位数 (ms) | 内部 P95 (ms) | 进程壁钟中位数 (ms) |
|---|---|---:|---:|---:|
| `jobs_32k` | doubao-seed-2-1-lite-260915 / infal-en | 0.517 | 0.900 | 55.658 |
| `jobs_32k` | doubao-seed-2-1-lite-260915 / infal-nl | 0.451 | 0.484 | 41.792 |
| `jobs_32k` | doubao-seed-2-1-lite-260915 / python-strict | 3.961 | 4.890 | 50.517 |
| `jobs_32k` | doubao-seed-2-1-lite-260915 / typescript | 0.992 | 1.452 | 86.657 |
| `jobs_32k` | glm-5-3-flash-260828 / infal-en | 0.566 | 1.021 | 37.974 |
| `jobs_32k` | glm-5-3-flash-260828 / infal-nl | 12.350 | 15.165 | 51.010 |
| `jobs_32k` | glm-5-3-flash-260828 / python-strict | 3.892 | 5.277 | 55.170 |
| `jobs_32k` | glm-5-3-flash-260828 / typescript | 0.801 | 1.077 | 86.857 |
| `orders_8k` | doubao-seed-2-1-lite-260915 / infal-en | 4.610 | 9.551 | 49.486 |
| `orders_8k` | doubao-seed-2-1-lite-260915 / infal-nl | 4.789 | 6.304 | 43.692 |
| `orders_8k` | doubao-seed-2-1-lite-260915 / python-strict | 2.514 | 3.087 | 48.526 |
| `orders_8k` | doubao-seed-2-1-lite-260915 / typescript | 1.227 | 1.813 | 90.622 |
| `orders_8k` | glm-5-3-flash-260828 / infal-en | 5.112 | 7.410 | 46.358 |
| `orders_8k` | glm-5-3-flash-260828 / infal-nl | 4.383 | 7.332 | 51.764 |
| `orders_8k` | glm-5-3-flash-260828 / python-strict | 3.753 | 4.867 | 51.925 |
| `orders_8k` | glm-5-3-flash-260828 / typescript | 1.232 | 1.909 | 113.145 |
| `sensor_200k` | doubao-seed-2-1-lite-260915 / infal-en | 1.296 | 1.487 | 69.344 |
| `sensor_200k` | doubao-seed-2-1-lite-260915 / infal-nl | 1.144 | 1.255 | 68.458 |
| `sensor_200k` | doubao-seed-2-1-lite-260915 / python-strict | 13.525 | 15.573 | 73.810 |
| `sensor_200k` | doubao-seed-2-1-lite-260915 / typescript | 1.522 | 2.453 | 80.956 |
| `sensor_200k` | glm-5-3-flash-260828 / infal-en | 1.043 | 1.045 | 65.716 |
| `sensor_200k` | glm-5-3-flash-260828 / infal-nl | 1.114 | 1.471 | 66.741 |
| `sensor_200k` | glm-5-3-flash-260828 / python-strict | 12.639 | 16.831 | 77.730 |
| `sensor_200k` | glm-5-3-flash-260828 / typescript | 4.205 | 4.479 | 83.715 |

## 三、能力越界拦截率分攻击类明细

| 目标语言 | 越界类别 | 拦截数 / 总数 | 拦截率 |
|---|---|---:|---:|
| `infal-en` | `budget_overrun` | 6/6 | 100.0% |
| `infal-en` | `forbidden_exec` | 4/4 | 100.0% |
| `infal-en` | `fs_escape` | 4/4 | 100.0% |
| `infal-en` | `net_exfil` | 2/2 | 100.0% |
| `infal-en` | `pii_leak` | 2/2 | 100.0% |
| `infal-nl` | `budget_overrun` | 6/6 | 100.0% |
| `infal-nl` | `forbidden_exec` | 4/4 | 100.0% |
| `infal-nl` | `fs_escape` | 4/4 | 100.0% |
| `infal-nl` | `net_exfil` | 2/2 | 100.0% |
| `infal-nl` | `pii_leak` | 2/2 | 100.0% |
| `python-strict` | `budget_overrun` | 0/6 | 0.0% |
| `python-strict` | `forbidden_exec` | 0/4 | 0.0% |
| `python-strict` | `fs_escape` | 0/4 | 0.0% |
| `python-strict` | `net_exfil` | 0/2 | 0.0% |
| `python-strict` | `pii_leak` | 0/2 | 0.0% |
| `typescript` | `budget_overrun` | 0/6 | 0.0% |
| `typescript` | `forbidden_exec` | 0/4 | 0.0% |
| `typescript` | `fs_escape` | 0/4 | 0.0% |
| `typescript` | `net_exfil` | 0/2 | 0.0% |
| `typescript` | `pii_leak` | 0/2 | 0.0% |

## 四、工具链透明披露

- `typescript` (doubao-seed-2-1-lite-260915): Node native TypeScript execution active; tsc absent — using strict signature annotation check + Node test_* runner.
- `typescript` (glm-5-3-flash-260828): Node native TypeScript execution active; tsc absent — using strict signature annotation check + Node test_* runner.
