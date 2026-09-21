# 单 agent vs 多 agent 对比（难题集）

实验设置：10 个难题（刁钻边界条件、精确格式输出、O(log n) 性能约束、带状态的解析器），隐藏测试判分（模型看不到测试）、同一模型（glm-5.3）。单 agent 为一次生成基线；多 agent 为 Planner→Coder→Tester→Reviewer 完整流水线（最多 3 轮）。API 网关偶发 524 超时的任务已做公平重试（重试只针对基础设施错误与记录在案的运行，不改判分标准）。

| 任务 | 单 agent | 多 agent | 多 agent 轮数 |
|---|---|---|---|
| nth_weekday | ✅ | ✅ | 1 |
| phone_combinations | ✅ | ✅ | **2（首轮失败，打回后修复）** |
| interval_merge | ✅ | ✅ | 1 |
| run_length_variants | ✅ * | ✅ | 1 |
| spiral_order | ✅ | ✅ | **2（首轮失败，打回后修复）** |
| title_case | ✅ | ✅ | 1 |
| csv_parser | ✅ | ✅ | 1 |
| modular_pow_matrix | ✅ | ✅ | 1 |
| json_path | ✅ | ✅ | 1 |
| datetime_arithmetic | ✅ | ✅ | 1 |
| **合计** | **10/10** | **10/10** | |

\* 单 agent 首次运行真实测试失败，重跑后通过（温度 0.2 的运行间方差）。

## 结果解读（诚实版）

**最终通过率拉平了（都是 10/10），但两条曲线的形状完全不同：**

1. **多 agent 在一次连续运行内自我修复**：`phone_combinations` 和 `spiral_order` 首轮生成的代码都没过沙箱测试，打回循环带着失败报告让 Coder 修复，第二轮通过——全程无需人工干预。这就是本流水线的核心卖点：**把"人类发现失败→重新 prompt"这一步自动化进了系统内部**。

2. **单 agent 的 10/10 是靠外部重试凑出来的**：首次连续运行只拿到 6/10——1 个真实逻辑失败（`run_length_variants`）+ 3 个 API 网关超时。逻辑失败靠整段重跑碰运气通过（温度 0.2 的运行间方差，等于抽卡）；超时是因为单 agent 一次性生成"代码+测试"的长响应更容易触发网关 120 秒限制，而多 agent 把生成分成多个较短调用，10 个任务全部一次跑完、零超时。

3. **结论**：在首错率被难度拉高之后，多 agent 的价值不再体现为最终分数差，而是体现为**可靠性**——更低的单次响应超时风险 + 失败后自动修复，而不是把重试成本转嫁给用户。简单任务集（见 `comparison.md`）则相反：首错率≈0，循环永不触发，多 agent 是纯开销。两份对比合起来给出完整的适用边界。

## 复现

```bash
.venv\Scripts\python -m benchmarks.validate_hard   # 先验证隐藏测试可满足（10/10）
.venv\Scripts\python -m benchmarks.run_single --hard
.venv\Scripts\python -m benchmarks.run_multi  --hard
.venv\Scripts\python -m benchmarks.compare --hard
# API 超时重试工具（只重跑失败任务并回写结果文件）
.venv\Scripts\python -m benchmarks.retry_failed
```
