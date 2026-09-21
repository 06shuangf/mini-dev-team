# Mini Dev Team

一个基于 **GLM + LangGraph** 的多 Agent 迷你开发团队：Planner 拆解任务 → Coder 实现并写测试 → Tester 在沙箱里跑测试 → Reviewer 审查，不通过就带着具体意见打回 Coder 重写，循环直到通过或到达轮数上限。

> 多 Agent 示例（LangGraph 编排 + 打回循环 + 对比实验）。姊妹项目 `github-copilot-assistant`（单 Agent GitHub 助手）见：https://github.com/06shuangf/github-copilot-assistant
> 架构细节与设计决策：[ARCHITECTURE.md](ARCHITECTURE.md)

## 架构

```
            ┌──────────────────────────────────────────────┐
            │                                              │
            ▼                                              │
任务 ──▶ Planner ──▶ Coder ──▶ Tester ──▶ Reviewer ──┬──▶ ✅ END (accepted)
        (拆解验收   (实现+写   (沙箱执行   (对照计划    │
         标准/步骤/  pytest     pytest,得   审查代码/   └──▶ ❌ rounds >= MAX
         测试清单)   测试)      客观报告)    测试质量)          └──▶ END (放弃并报告)
                                    ▲                       │
                                    └──── 带意见打回 ◀──────┘
```

四个角色各司其职，全部由 GLM-4.6 驱动（不同温度：Planner 0.1 / Coder 0.2 / Tester 0.0 / Reviewer 0.1）：

| 角色 | 职责 | 输出 |
|---|---|---|
| **Planner** | 把任务拆成验收标准、实现步骤、测试清单 | markdown 计划 |
| **Coder** | 按计划实现 `solution.py` + `test_solution.py`；修订轮只修复被点名的问题 | 严格 JSON |
| **Tester** | 在沙箱中执行 pytest，汇总客观的通过/失败事实（不给修复建议） | 文本报告 |
| **Reviewer** | 对照计划逐条检查实现与测试覆盖，APPROVE/REJECT + 可执行的意见 | 严格 JSON |

**打回循环**是本项目的核心：Reviewer 的 REJECT 意见会作为 Coder 下一轮的输入，Coder 被要求"只修复被点名的问题，不重写正常部分"，防止循环空转。轮数上限（默认 3，`.env` 的 `MAX_ROUNDS`）保证必然终止。

## 对比实验：为什么需要多 Agent？

`benchmarks/` 提供 10 个带**隐藏测试**（模型永远看不到）的小任务，同一批任务跑两种模式：

- **单 agent 基线**：一次 GLM 调用直接生成代码
- **多 agent 团队**：本项目完整流水线

两种模式都用同一套隐藏测试在沙箱里判定 PASS/FAIL，`compare.py` 汇总成对比表（`benchmarks/comparison.md`）。这直接回答面试必问的"多 agent 到底值不值"。

**实测结果（glm-5.3）**：

| 题集 | 单 agent 首次连续运行 | 多 agent | 打回循环触发 |
|---|---|---|---|
| 简单（10 题） | 10/10 | 10/10 | 0 次 |
| 难题（10 题） | 6/10（1 逻辑失败 + 3 网关超时） | 10/10（单次运行全过） | 2 次，全部第 2 轮修复 |

结论不是"多 agent 没用"或"多 agent 分数更高"，而是：**简单任务首错率≈0，循环永不触发，多 agent 是纯开销；难题首错率升高后，多 agent 把"失败→修复"自动化进了系统内部（单 agent 只能靠人工重跑碰运气），且分段短调用规避了长响应超时**。完整数据与解读见 `benchmarks/comparison.md`（简单集）和 `benchmarks/comparison_hard.md`（难题集）。两份对比合起来给出完整的适用边界——这种"正/负结果都讲清楚"的表达本身就是评估思维的展示。

```bash
# 先配好 .env（GLM_API_KEY），然后：
cd src && python -m team.main "实现函数 is_palindrome(s: str) -> bool：忽略大小写和非字母数字字符后判断回文"

# 对比实验（会消耗较多 token，可先用 --limit 3 试跑）
cd ..
.venv\Scripts\python -m benchmarks.run_single --limit 10
.venv\Scripts\python -m benchmarks.run_multi  --limit 10
.venv\Scripts\python -m benchmarks.compare

# 难题集对比（--hard；先离线验证隐藏测试可满足）
.venv\Scripts\python -m benchmarks.validate_hard
.venv\Scripts\python -m benchmarks.run_single --hard
.venv\Scripts\python -m benchmarks.run_multi  --hard
.venv\Scripts\python -m benchmarks.compare --hard
```

## 快速开始

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

copy .env.example .env          # 填入 GLM_API_KEY（https://open.bigmodel.cn/）
                                # MAX_ROUNDS 默认 3

.venv\Scripts\python -m team.main "你的编程任务"     # 在 src/ 目录下运行
```

退出码：`0` = 最终通过；`2` = 到达轮数上限仍未通过。每次运行的完整状态（每轮代码、测试报告、审查意见）写入 `runs/run_XXX.json`，方便复盘。

## 测试

```bash
pytest          # 13 个离线测试：沙箱（通过/失败/危险代码拦截/死循环超时）、
                # JSON 解析容错、状态 reducer、图结构（含打回边）
```

## 项目结构

```
src/team/
├── config.py        # .env 加载、Settings
├── state.py         # DevTeamState（含 history reducer）
├── llm.py           # GLM 客户端工厂（OpenAI 兼容接口）
├── prompts/         # 四个角色的 system prompt
├── parsing.py       # 模型输出 JSON 提取（容错围栏/杂文）
├── agents.py        # planner/coder/tester/reviewer 节点
├── graph.py         # LangGraph 状态图 + 条件路由（打回循环）
├── sandbox.py       # 临时目录 + subprocess + 超时 的隔离执行器
└── main.py          # CLI 入口
benchmarks/
├── tasks/           # 10 个任务 + 人工编写的隐藏测试
├── run_single.py    # 单 agent 基线
├── run_multi.py     # 多 agent 流水线
└── compare.py       # 汇总对比表
tests/test_unit.py   # 离线单元测试
```

## 设计要点

- **客观反馈闭环**：Tester 的信号来自沙箱里真实跑过的 pytest，不是模型的自我评估——这是打回循环有意义的前提
- **评审必须可执行**：Reviewer 的 prompt 强制输出"具体到 Coder 无需猜测就能修"的编号意见
- **轮数上限 + 递归限制**：双重保险防止无限循环
- **沙箱安全**（demo 级，非加固）：静态扫描拦截 `subprocess`/`os.remove`/绝对路径等危险模式，30 秒超时杀掉死循环，临时目录用后即删；生产环境应换 Docker/ WASM 隔离（README 明示此边界）

## 与 github-copilot-assistant 的关系

`github-copilot-assistant`（单 agent，tool use）与本项目（多 agent，编排与循环）互补，覆盖 agent 工程的两类核心能力；两者共享 GLM 接入、`.env` 约定与"结构化输出 + 容错解析"的设计模式。
