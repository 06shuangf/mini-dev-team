# 单 agent vs 多 agent 对比

实验设置：10 个小编程任务（隐藏测试判分，模型看不到测试）、同一模型（glm-5.3）、单 agent 为一次生成基线，多 agent 为 Planner→Coder→Tester→Reviewer 完整流水线（最多 3 轮）。

| 任务 | 单 agent | 多 agent | 多 agent 轮数 |
|---|---|---|---|
| palindrome | ✅ | ✅ | 1 |
| fizzbuzz | ✅ | ✅ | 1 |
| word_frequency | ✅ | ✅ | 1 |
| matrix_transpose | ✅ | ✅ | 1 |
| roman_numerals | ✅ | ✅ | 1 |
| balanced_brackets | ✅ | ✅ | 1 |
| flatten | ✅ | ✅ | 1 |
| date_days | ✅ | ✅ | 1 |
| caesar_cipher | ✅ | ✅ | 1 |
| running_median | ✅ | ✅ | 1 |
| **合计** | **10/10** | **10/10** | |

## 结果解读（诚实版）

**在简单任务上，多 agent 没有优势。** 所有任务两种模式都一次通过，多 agent 的打回循环一次都没触发（全部 rounds=1）。这符合预期：glm-5.3 对 ≤100 行的标准库小题是"碾压级"难度，首错率接近零，而多 agent 的价值恰恰体现在**首错后靠客观反馈自我修复**——题目不够难时，这个机制根本没有上场机会。

同时也别忘了成本面：多 agent 每个任务的 LLM 调用次数是单 agent 的 4 倍以上（plan + code + test 总结 + review），简单任务上这是纯开销。

**结论：多 agent 的适用边界 = 首错率足够高的任务域。** 复现方法：把 `benchmarks/tasks/` 换成更难的任务（更长、更多边界条件、需要跨函数状态推理），单 agent 首次通过率下降后，打回循环的修复收益才会显现。这正是本对比框架要回答的问题——它不只给出胜者，还给出了"什么时候值得用哪种"。

## 复现

```bash
.venv\Scripts\python -m benchmarks.run_single --limit 10
.venv\Scripts\python -m benchmarks.run_multi  --limit 10
.venv\Scripts\python -m benchmarks.compare
```
