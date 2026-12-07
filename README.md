# Mini Dev Team：带反馈回路的多角色代码生成实验

Mini Dev Team 用 Planner、Coder、Tester、Reviewer 四个角色完成小型编程任务。项目的重点不是“多个角色一定优于一个模型”，而是让计划、生成、测试和审查有明确交接点，并把失败后的修复过程保留下来。

## 项目亮点

- **可回退的工作流**：LangGraph 组织 Planner → Coder → Tester → Reviewer；测试或审查不通过时将意见返回 Coder，在轮数上限内重试。
- **执行反馈而非自评**：Tester 在临时目录运行 `pytest`，将测试结果交给后续节点；流程会区分通过、未通过和异常退出。
- **留痕便于复盘**：每次运行的结构化结果写入项目根目录的 `runs/run_XXX.json`，可查看各轮产物与反馈。

## 实现方式

命令入口为 `team.main`，源码在 `src/team`；节点、状态和交接详见[架构说明](ARCHITECTURE.md)。Planner 拆解需求，Coder 编写实现，Tester 执行检查，Reviewer 决定接收或继续修改。默认最多 3 轮，`--max-rounds` 可调整上限；达到上限并不意味着任务一定通过。

Tester 包含静态正则检查和执行超时，但临时目录、正则与超时**不构成强安全隔离**。请只运行可信的输入和生成代码，不要把它当作执行不可信代码的沙箱。

## 快速开始

以下命令在 **Windows PowerShell、项目根目录**执行。需要 Python 3、可用的 pip 和读者自己的 `GLM_API_KEY`；默认使用智谱模型网关（`glm-4.6`）。安装依赖及在线调用可能产生下载、请求与费用。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# 在本地 .env 中填写 GLM_API_KEY，不要提交密钥
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m team.main "实现函数 is_palindrome(s: str) -> bool：忽略大小写和非字母数字字符后判断回文"
```

`src/team/config.py` 从项目根目录读取 `.env`。退出码为 `0`（通过）、`2`（未通过）或 `1`（异常）；可用 `--no-report` 关闭报告输出，用 `--max-rounds N` 控制轮次。只看帮助而不调用模型：

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m team.main --help
```

安装上述依赖后，可只运行离线单元测试（不调用模型，不运行代码生成流程）：

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m pytest -q tests/test_unit.py
```

## 历史对比与口径

历史[简单题对比](benchmarks/comparison.md)中两种方案均为 **10/10**；[难题对比](benchmarks/comparison_hard.md)最终也均为 **10/10**。多角色方案有两题首轮失败、第二轮修复；单角色方案首次连续运行是 **6/10**，其中一次为逻辑失败，三次为网关超时，重试后达到 **10/10**。这些是历史实验记录，尚未重新调用模型验证。

网关超时属于可用性/运行条件问题，不能直接算作回答质量差。样本量、重试和调用条件均限制了结论：该记录展示反馈回路如何修复个别任务，**不能证明多角色方案普遍优于单角色方案**。对比实验会调用真实模型，不属于低成本的快速演示。

## 局限

- 生成结果受模型、提示、测试设计及外部网关影响；测试通过不等于实现满足所有隐含需求。
- 执行环境不是安全沙箱，不能处理来源不可信的代码。
- 多轮协作增加延迟和调用成本，适合用任务质量与资源消耗一起评估。
