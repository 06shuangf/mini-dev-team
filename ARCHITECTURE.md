# 架构文档 — Mini Dev Team

## 1. 系统总览

Mini Dev Team 是一个 **LangGraph 多 agent 编排系统**：把一个编程任务交给四个专职 agent（Planner / Coder / Tester / Reviewer）组成的流水线，其中 Tester 在沙箱中执行真实 pytest 提供客观反馈，Reviewer 不通过则打回 Coder 重写，循环直到通过或到达轮数上限。

```
                        ┌────────────────────────────────────────────────────┐
                        │              LangGraph StateGraph                 │
                        │                                                    │
  task ──▶ START ──▶ planner ──▶ coder ──▶ tester ──▶ reviewer ──┬─▶ finish_accepted ──▶ END
                        │           ▲    │   │(沙箱执行pytest)     │        (✅ accepted)
                        │           │    │   ▼                   │
                        │           │    └─ 真实测试报告           ├─▶ finish_review_rejected ──▶ END
                        │           │                              │        (❌ rounds >= MAX_ROUNDS)
                        │           └──── REJECT: 带意见打回 ◀─────┘
                        └────────────────────────────────────────────────────┘
```

## 2. 状态设计（核心数据结构）

整个流水线围绕一个共享状态对象 `DevTeamState`（`src/team/state.py`）流转，这是 LangGraph 的推荐模式——**agent 之间不直接对话，而是读写共享状态**：

```python
class DevTeamState(TypedDict, total=False):
    task: str                  # 输入：编程任务
    plan: str                  # planner → coder：实现计划
    code: str                  # coder 写入：solution.py 源码
    test_code: str             # coder 写入：test_solution.py 源码
    test_passed: bool          # tester 写入：沙箱判定
    test_report: str           # tester 写入：pytest 输出摘要
    review_passed: bool        # reviewer 写入：APPROVE / REJECT
    review_comments: str       # reviewer 写入：打回时的具体意见
    rounds: int                # 当前编码轮次（防死循环计数器）
    final_status: str          # 终态：accepted / review_rejected_max_rounds
    history: Annotated[list, append_history]   # reducer：记录每步的完整轨迹
```

**设计决策：**

- **`history` 用 reducer 而非覆盖**（`Annotated[list[dict], append_history]`）。LangGraph 的默认行为是新值覆盖旧值；reducer 让每个节点只追加自己的条目，任何时刻状态里都保留完整执行轨迹——这是事后复盘（`runs/run_XXX.json`）和面试演示"系统可解释性"的基础。
- **`total=False`**：所有字段可选，图可以从只含 `task` 的最小状态启动，节点按需写入。
- **职责边界靠字段划分**：每个节点只写自己的字段（planner→plan, coder→code/test_code/rounds, tester→test_*, reviewer→review_*），状态对象本身就是接口契约。

## 3. 节点与控制流

### 3.1 图的构建（`src/team/graph.py`）

```python
builder = StateGraph(DevTeamState)
builder.add_node("planner", planner_node(settings))
...
builder.add_edge(START, "planner")
builder.add_edge("planner", "coder")      # 线性段：计划好才动手
builder.add_edge("coder", "tester")       # 写完必须测，不允许跳过
builder.add_edge("tester", "reviewer")    # 测试结果作为审查输入
builder.add_conditional_edges(            # 唯一的分支点：审查裁决
    "reviewer", _route_after_reviewer,
    {"coder": "coder",                    # REJECT 且未到上限 → 打回
     "end_accepted": "finish_accepted",   # APPROVE → 结束
     "end_review_rejected": "finish_review_rejected"},  # 到上限 → 放弃并报告
)
```

路由函数是循环的唯一决策点：

```python
def _route_after_reviewer(state) -> str:
    if state["review_passed"]:                      return "end_accepted"
    if state["rounds"] >= MAX_ROUNDS:               return "end_review_rejected"
    return "coder"                                   # 打回重写
```

**双保险防死循环**：业务层的 `rounds >= MAX_ROUNDS` 路由 + LangGraph 的 `recursion_limit`（`invoke` 时显式传入 `4 + max_rounds * 3`）。前者保证语义正确（最多 N 轮编码），后者是框架级兜底。

### 3.2 四个 agent 节点（`src/team/agents.py`）

所有节点是「系统提示词（角色契约）+ 用户消息（状态注入）→ 单次 LLM 调用 → 解析 → 写回状态」的同构模式：

| 节点 | 温度 | 输出格式 | 为什么这么设计 |
|---|---|---|---|
| planner | 0.1 | markdown 计划 | 低温求稳定；计划是自由文本，不需要结构化 |
| coder | 0.2 | 严格 JSON `{"code", "test_code"}` | 代码必须可提取；修订轮的 prompt 里注入上一轮测试报告+审查意见，并约束"只修复被点名的问题" |
| tester | 0.0 | 文本摘要 | 纯事实转述，0 温度消除改写噪音 |
| reviewer | 0.1 | 严格 JSON `{"verdict", "comments"}` | 裁决必须可机读（驱动路由）；意见必须具体到可执行 |

**为什么 Tester 不是"LLM 写测试"而是"沙箱跑测试"**：多 agent 系统最怕的是反馈回路里全是 LLM 的主观判断（模型之间会互相客气，循环空转）。本项目把"客观信号"这一环交给确定性代码：pytest 在沙箱里的 exit code 是 0 就是非 0，没有任何解释空间。LLM 在 tester 节点只做一件事——把原始 pytest 输出压缩成 Coder/Reviewer 易读的摘要，不参与判定。

### 3.3 沙箱执行器（`src/team/sandbox.py`）

```
生成的 code + test_code
        │
        ▼
[静态扫描] 匹配危险模式(subprocess/os.remove/绝对路径/socket...) ──命中──▶ 直接 REJECT
        │ 通过
        ▼
[临时目录] 写入 solution.py + test_solution.py
        │
        ▼
[subprocess] python -m pytest -q, 30s 超时, 捕获 stdout/stderr
        │
        ▼
TestResult(passed=exit_code==0, report=输出尾部4000字符)
```

- **静态扫描先行**：危险模式在写盘前就被拦截，返回 `SANDBOX REJECTED`，不进 subprocess。
- **超时即杀**：`while True: pass` 这类死循环 30 秒后被 kill，报告 `TIMEOUT`——这也是为什么基线任务的反馈信号永远可信。
- **诚实边界**：这是 demo 级隔离（黑名单 + 超时），不是加固沙箱；README 明示生产应换 Docker/WASM。黑名单可被绕过（如 `getattr` 间接调用），但作为"给 LLM 生成代码提供客观反馈"的用途足够，且成本只有 Docker 方案的 1/10。

### 3.4 输出解析（`src/team/parsing.py`）

模型偶尔会无视"只输出 JSON"的指令，套 markdown 围栏或夹带前后语。解析器做三层容错：直接 `json.loads` → 剥围栏再解析 → 正则提取第一个 `{...}` 块。这层看似琐碎，实际是流水线稳定性的关键——没有它，Coder 约 5-10% 的输出会导致整个任务崩溃（实测难题集 20 次 Coder 调用零解析失败）。

## 4. 对比实验架构（`benchmarks/`）

```
                    ┌─ run_single.py ── 单次 LLM 调用生成代码 ─┐
任务池(简单/难题) ──┤                                          ├──▶ 同一套隐藏测试(沙箱判分) ──▶ compare.py
                    └─ run_multi.py ─── 完整四 agent 流水线 ───┘                                    │
                                                                                                    ▼
                                                                                          comparison(_hard).md
```

**关键设计：判分与被测系统隔离。**

- 隐藏测试（`tasks/__init__.py`、`hard_tasks.py`）模型永远看不到——它只出现在判分侧 `run_tests(model_code, hidden_tests)`。模型自己写的测试只用于流水线内部的反馈回路，两种测试互不污染。
- `validate_hard.py` 用手写参考实现验证每个隐藏测试套件本身可满足（防止"题目无解"污染数据）。这是基准测试容易被忽略的一步：一次坏基准毁掉所有结论。
- `retry_failed.py` 只对**基础设施错误**（API 网关 524 超时）做公平重试并回写结果文件，逻辑失败不重试——避免"重试到通过"的美化偏差（单 agent 的逻辑失败仅重跑一次以测量运行方差，并在报告里如实标注）。

## 5. 数据流示例（一次完整运行）

以难题 `spiral_order`（首轮失败、打回修复）为例，`runs/run_XXX.json` 记录的轨迹：

```
1. planner   → 计划：边界收缩法，验收标准含单行/单列/空矩阵
2. coder#1   → 首版代码（漏了单列场景）
3. tester    → 沙箱跑模型自测：test_single_col FAIL → test_passed=False
4. reviewer  → REJECT："test_single_col 失败：单列时 right 边界处理错误，修复 while 条件"
5. coder#2   → 只改边界条件，其余不动（rounds=2）
6. tester    → 全绿 → review=APPROVE → finish_accepted
```

## 6. 技术栈与依赖

| 层 | 选型 | 理由 |
|---|---|---|
| 编排 | LangGraph 1.2 `StateGraph` | 显式状态图 + 条件边天然表达打回循环；工业界主流，图结构可导出 |
| LLM | glm-5.3（OpenAI 兼容接口，`langchain-openai` 接入） | 换模型只改 `.env`，零代码改动 |
| 判分/沙箱 | pytest + subprocess + tempfile | 标准库，客观、可复现 |
| 配置 | python-dotenv | key 不进仓库 |

## 7. 已知限制与演进方向

1. **沙箱是黑名单级**：换 Docker 每任务一容器是正解（增加约 2s/任务的冷启动成本）。
2. **无并行**：多任务基准是串行跑的；LangGraph 支持 fan-out（如多个 Reviewer 并行审不同维度），是自然的下一步。
3. **上下文不跨任务**：每个任务独立状态，团队不"学习"上一次的教训；可加一个跨任务的 memory 节点。
4. **Reviewer 的判断仍是 LLM**：测试全过时 Reviewer 偶尔会漏掉"测试没覆盖验收标准"的情况；可加一个确定性的覆盖率检查器（比对计划里的测试清单 vs 实际测试名）。
