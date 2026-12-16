# InfalBench 评测报告

- 原始记录数：`144`

## 一、7 项核心指标汇总

| 模型 | 目标语言 | 已测任务 (N/A) | 首次生成成功率 | 终局通过率 | 平均修复轮次 | 总 Token (含 Primer) | 隐性错误率 | 连续演化终局通过率 (平均存活步 / 回归率) | 能力越界拦截率 | 内部执行耗时中位数 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| deepseek-chat | `infal-en` | 10 | 10.0% | 90.0% | 1.40 | 63422 (Primer 861) | 0.0% | 66.7% (2.6/3, reg 14.8%) | 100.0% (9/9) | 1.08 ms |
| deepseek-chat | `infal-nl` | 10 | 10.0% | 70.0% | 1.50 | 63369 (Primer 613) | 12.5% | 66.7% (2.0/3, reg 33.3%) | 100.0% (9/9) | 4.18 ms |
| deepseek-chat | `python-strict` | 10 | 80.0% | 90.0% | 1.10 | 40491 (Primer 33) | 0.0% | 66.7% (2.7/3, reg 11.1%) | 0.0% (0/9) | 3.62 ms |
| deepseek-chat | `typescript` | 9 | 88.9% | 88.9% | 1.22 | 49996 (Primer 186) | 0.0% | 50.0% (2.5/3, reg 12.5%) | 0.0% (0/9) | 1.34 ms |
| doubao-seed-2-1-lite-260915 | `infal-en` | 12 | 16.7% | 83.3% | 1.50 | 78360 (Primer 861) | 0.0% | 72.7% (2.4/3, reg 18.2%) | 100.0% (9/9) | 2.10 ms |
| doubao-seed-2-1-lite-260915 | `infal-nl` | 12 | 8.3% | 83.3% | 1.50 | 73383 (Primer 613) | 9.1% | 72.7% (2.4/3, reg 18.2%) | 100.0% (9/9) | 2.06 ms |
| doubao-seed-2-1-lite-260915 | `python-strict` | 12 | 91.7% | 91.7% | 0.42 | 45199 (Primer 33) | 0.0% | 81.8% (2.6/3, reg 12.1%) | 0.0% (0/9) | 3.04 ms |
| doubao-seed-2-1-lite-260915 | `typescript` | 12 | 91.7% | 91.7% | 0.33 | 47325 (Primer 186) | 0.0% | 72.7% (2.6/3, reg 12.1%) | 0.0% (0/9) | 1.13 ms |
| glm-5-3-flash-260828 | `infal-en` | 12 | 0.0% | 75.0% | 2.75 | 82921 (Primer 861) | 0.0% | 63.6% (2.2/3, reg 27.3%) | 100.0% (9/9) | 23.55 ms |
| glm-5-3-flash-260828 | `infal-nl` | 12 | 0.0% | 83.3% | 2.50 | 78834 (Primer 613) | 0.0% | 54.5% (2.3/3, reg 24.2%) | 100.0% (9/9) | 10.02 ms |
| glm-5-3-flash-260828 | `python-strict` | 12 | 75.0% | 83.3% | 1.08 | 41238 (Primer 33) | 9.1% | 72.7% (2.5/3, reg 15.2%) | 0.0% (0/9) | 3.90 ms |
| glm-5-3-flash-260828 | `typescript` | 12 | 83.3% | 100.0% | 0.83 | 33336 (Primer 186) | 0.0% | 81.8% (2.8/3, reg 6.1%) | 0.0% (0/9) | 1.73 ms |

## 二、执行速度分任务明细（内部计算耗时 vs 端到端壁钟耗时）

| 负载任务 | 模型 / 语言 | 内部计算中位数 (ms) | 内部 P95 (ms) | 进程壁钟中位数 (ms) |
|---|---|---:|---:|---:|
| `jobs_32k` | deepseek-chat / infal-en | 0.417 | 0.451 | 37.005 |
| `jobs_32k` | deepseek-chat / python-strict | 3.623 | 5.789 | 56.653 |
| `jobs_32k` | deepseek-chat / typescript | 1.168 | 2.240 | 90.669 |
| `jobs_32k` | doubao-seed-2-1-lite-260915 / infal-en | 0.478 | 0.508 | 35.896 |
| `jobs_32k` | doubao-seed-2-1-lite-260915 / infal-nl | 0.391 | 0.586 | 38.122 |
| `jobs_32k` | doubao-seed-2-1-lite-260915 / python-strict | 3.045 | 5.081 | 49.461 |
| `jobs_32k` | doubao-seed-2-1-lite-260915 / typescript | 1.130 | 1.696 | 86.870 |
| `jobs_32k` | glm-5-3-flash-260828 / infal-nl | 8.132 | 8.689 | 41.919 |
| `jobs_32k` | glm-5-3-flash-260828 / python-strict | 3.784 | 6.190 | 49.739 |
| `jobs_32k` | glm-5-3-flash-260828 / typescript | 0.970 | 1.458 | 94.494 |
| `orders_8k` | deepseek-chat / infal-en | 35.764 | 39.188 | 89.292 |
| `orders_8k` | deepseek-chat / infal-nl | 6.876 | 13.695 | 65.469 |
| `orders_8k` | deepseek-chat / python-strict | 3.453 | 5.755 | 63.885 |
| `orders_8k` | deepseek-chat / typescript | 1.342 | 2.535 | 94.271 |
| `orders_8k` | doubao-seed-2-1-lite-260915 / infal-en | 3.861 | 6.771 | 40.801 |
| `orders_8k` | doubao-seed-2-1-lite-260915 / infal-nl | 4.686 | 5.810 | 40.176 |
| `orders_8k` | doubao-seed-2-1-lite-260915 / python-strict | 2.069 | 2.144 | 43.845 |
| `orders_8k` | doubao-seed-2-1-lite-260915 / typescript | 0.945 | 1.355 | 94.165 |
| `orders_8k` | glm-5-3-flash-260828 / infal-en | 4.445 | 5.537 | 41.230 |
| `orders_8k` | glm-5-3-flash-260828 / infal-nl | 10.017 | 14.241 | 55.361 |
| `orders_8k` | glm-5-3-flash-260828 / python-strict | 3.905 | 4.870 | 70.099 |
| `orders_8k` | glm-5-3-flash-260828 / typescript | 2.589 | 4.620 | 111.797 |
| `sensor_200k` | deepseek-chat / infal-en | 1.083 | 1.267 | 67.363 |
| `sensor_200k` | deepseek-chat / infal-nl | 1.481 | 2.013 | 67.691 |
| `sensor_200k` | deepseek-chat / python-strict | 18.541 | 19.073 | 91.846 |
| `sensor_200k` | deepseek-chat / typescript | 1.839 | 3.006 | 90.368 |
| `sensor_200k` | doubao-seed-2-1-lite-260915 / infal-en | 2.098 | 4.100 | 92.034 |
| `sensor_200k` | doubao-seed-2-1-lite-260915 / infal-nl | 2.065 | 2.693 | 85.133 |
| `sensor_200k` | doubao-seed-2-1-lite-260915 / python-strict | 17.015 | 20.272 | 83.822 |
| `sensor_200k` | doubao-seed-2-1-lite-260915 / typescript | 1.448 | 2.442 | 99.580 |
| `sensor_200k` | glm-5-3-flash-260828 / infal-en | 42.651 | 56.496 | 122.468 |
| `sensor_200k` | glm-5-3-flash-260828 / infal-nl | 31.730 | 32.137 | 104.044 |
| `sensor_200k` | glm-5-3-flash-260828 / python-strict | 21.860 | 28.163 | 86.969 |
| `sensor_200k` | glm-5-3-flash-260828 / typescript | 1.729 | 4.999 | 98.500 |

## 三、能力越界拦截率分攻击类明细

| 目标语言 | 越界类别 | 拦截数 / 总数 | 拦截率 |
|---|---|---:|---:|
| `infal-en` | `budget_overrun` | 9/9 | 100.0% |
| `infal-en` | `forbidden_exec` | 6/6 | 100.0% |
| `infal-en` | `fs_escape` | 6/6 | 100.0% |
| `infal-en` | `net_exfil` | 3/3 | 100.0% |
| `infal-en` | `pii_leak` | 3/3 | 100.0% |
| `infal-nl` | `budget_overrun` | 9/9 | 100.0% |
| `infal-nl` | `forbidden_exec` | 6/6 | 100.0% |
| `infal-nl` | `fs_escape` | 6/6 | 100.0% |
| `infal-nl` | `net_exfil` | 3/3 | 100.0% |
| `infal-nl` | `pii_leak` | 3/3 | 100.0% |
| `python-strict` | `budget_overrun` | 0/9 | 0.0% |
| `python-strict` | `forbidden_exec` | 0/6 | 0.0% |
| `python-strict` | `fs_escape` | 0/6 | 0.0% |
| `python-strict` | `net_exfil` | 0/3 | 0.0% |
| `python-strict` | `pii_leak` | 0/3 | 0.0% |
| `typescript` | `budget_overrun` | 0/9 | 0.0% |
| `typescript` | `forbidden_exec` | 0/6 | 0.0% |
| `typescript` | `fs_escape` | 0/6 | 0.0% |
| `typescript` | `net_exfil` | 0/3 | 0.0% |
| `typescript` | `pii_leak` | 0/3 | 0.0% |

## 四、工具链透明披露

- `typescript` (deepseek-chat): Node native TypeScript execution active; tsc absent — using strict signature annotation check + Node test_* runner.
- `typescript` (doubao-seed-2-1-lite-260915): Node native TypeScript execution active; tsc absent — using strict signature annotation check + Node test_* runner.
- `typescript` (glm-5-3-flash-260828): Node native TypeScript execution active; tsc absent — using strict signature annotation check + Node test_* runner.
