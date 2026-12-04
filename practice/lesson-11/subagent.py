# 测试命令：在 NamiAgent 根目录复制执行，不需要真实 API Key。
# 完整测试：uv run --directory practice/lesson-11 python -m pytest -q
# 只测基础实现：uv run --directory practice/lesson-11 python -m pytest -q -k "not practice_exercise"


"""subagent.py —— 第 9 课：子 Agent

子 Agent 就是一个新的 Session：自己的 messages、自己的工具清单、自己的步数上限。
父 Agent 只拿回它最后的一段文字，中间读了多少文件、试错了多少次，都不进父 Agent 的上下文。
"""

from concurrent.futures import ThreadPoolExecutor

from permissions import TOOL_RISK, Risk
from tools import TOOLS, tool

# 只允许一层：子 Agent 不能再派子 Agent
MAX_DEPTH = 1
SUB_MAX_STEPS = 15
# 并行 Agent
MAX_PARALLEL = 3
# 子 Agent 交回来的结论最多这么长
RESULT_LIMIT = 3000

# 这些工具子 Agent 永远拿不到：派生、定时任务都只能由主 Agent 做
NEVER_FOR_SUB = {"delegate", "delegate_parallel", 
                 "schedule_task", "cancel_task", 
                 "list_tasks", "submit_plan",
                 # 第 11 课：记忆只能由主 Agent 提议
                 "remember"}

SUB_SYSTEM = ("你是一个子 Agent，被主 Agent 派来完成一件具体的事。"
              "你看不到主 Agent 和用户之前的对话，只能根据下面的任务说明行动。"
              "完成后用简洁的文字汇报结论，写清楚依据（读了哪些文件、看到了什么），"
              "不要贴大段原文。做不到就直接说明原因。")


def toolset(kind):
    """explore：只拿只读工具；worker：除了派生和定时之外的全部工具。"""
    names = set(TOOLS) - NEVER_FOR_SUB
    if kind == "explore":
        names = {n for n in names if TOOL_RISK.get(n) is Risk.SAFE}
    return names

def _spawn(task, kind, parent, client, model, log, idx = None):
    # 延迟导入，避免和 agent.py 循环引用
    from agent import Session, run
    tag = f"子Agent{'' if idx is None else idx}"
    sub = Session(f"{parent.name}/{tag}", ask = parent.perms.ask, persist = False,
                  tools = toolset(kind), system = SUB_SYSTEM, depth = parent.depth + 1)
    # 第 10 课：计划模式下派出去的子 Agent 也只能读
    sub.perms.mode = parent.perms.mode
    try:
        result = run(sub, task, client, model,
                     log = lambda m: log(f"  [{tag}] {m}"), max_steps = SUB_MAX_STEPS)
    except Exception as e:
        return f"[{tag} 出错] {type(e).__name__}: {e}"
    # 截断结果，防止过长
    if len(result) > RESULT_LIMIT:
        result = result[:RESULT_LIMIT] + "\n...（子 Agent 的结论过长，已截断）"
    return f"[{tag} 的结论]\n{result}"

# 返回当前运行的 Session，且检查是否超过最大深度 MAX_DEPTH
# 从 CURRENT 里取出主 Agent，并检查层数
def _current():
    from agent import CURRENT
    # 找到当前运行的 Session，作为父 Agent
    cur = CURRENT.get()
    if cur is None:
        raise RuntimeError("只能在 Agent 运行时调用")
    parent, client, model, log = cur
    if parent.depth >= MAX_DEPTH:
        raise RuntimeError("子 Agent 不能再派生子 Agent")
    return parent, client, model, log


# 描述里的"适合：要读很多内容但只需要结论的任务"是在教模型什么时候该派。
# 第 2 课说过，description 本质上是提示词。
@tool(
    name="delegate",
    description=("把一件边界清楚的子任务交给一个子 Agent。它有独立的上下文，看不到当前对话，"
                 "所以 task 里要写清目标、范围和希望交回的格式。"
                 "kind=explore 只能读（查资料、读代码、找文件），kind=worker 还能写文件和执行命令，"
                 "每个有副作用的操作照样需要用户确认。适合：要读很多内容但只需要结论的任务。"),
    parameters={"type": "object", "properties": {
        "task": {"type": "string", "description": "完整的任务说明"},
        "kind": {"type": "string", "enum": ["explore", "worker"]}},
        "required": ["task"]},
)
def delegate(task, kind = "explore"):
    # delegate -> 委派、授权、代理
    if kind not in {"explore", "worker"}:
        return f"Error: kind 只能是 explore 或 worker，收到 {kind!r}"
    try:
        parent, client, model, log = _current()
    except RuntimeError as e:
        return f"Error: {e}"
    # 返回子 Subagent 的回复
    return _spawn(task, kind, parent, client, model, log)


# 并行委派
@tool(
    name="delegate_parallel",
    description=(f"同时派出多个只读子 Agent（最多 {MAX_PARALLEL} 个），各自完成一件互不依赖的调查，"
                 "返回所有结论。tasks 是任务说明的列表。只能读，不能写。"),
    parameters={"type": "object", "properties": {
        "tasks": {"type": "array", "items": {"type": "string"}}},
        "required": ["tasks"]},
)
def delegate_parallel(tasks):
    try:
        parent, client, model, log = _current()
    except RuntimeError as e:
            return f"Error: {e}"
    if not tasks:
        return "Error: tasks 不能为空"
    if len(tasks) > MAX_PARALLEL:
        return f"Error: 一次最多 {MAX_PARALLEL} 个子 Agent，你给了 {len(tasks)} 个"
    with ThreadPoolExecutor(MAX_PARALLEL) as poll:
        futures = [poll.submit(_spawn, t, "explore", parent, client, model, log, i + 1)
                   for i, t in enumerate(tasks)]
        return "\n\n".join(f.result() for f in futures)
