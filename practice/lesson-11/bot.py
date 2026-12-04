# 测试命令：在 NamiAgent 根目录复制执行，不需要真实 API Key。
# 完整测试：uv run --directory practice/lesson-11 python -m pytest -q
# 只测基础实现：uv run --directory practice/lesson-11 python -m pytest -q -k "not practice_exercise"


import os
import sys
import time

from agent import Session, run, make_client
import mcp_client
import planning
from context import SESSION_DIR
from permissions import REMEMBERABLE, render_call
import scheduler
from telegram import Telegram

ALLOWED = {int(x) for x in os.environ.get("TG_ALLOWED_USERS", "").split(",") if x.strip()}
CONFIRM_WAIT = 120
POLL_TIMEOUT = 10        # 第 7 课：缩短轮询，给调度器留出检查的机会

# 造一个「在 Telegram 里问用户 y/n」的函数
# 交给 PermissionManager 当 ask 用 -> 问用户是否允许允许 [name](args)
# channel 是 Telegram 实例
def make_chat_ask(channel, chat_id, wait = CONFIRM_WAIT):
    def ask(name, args):
        opts = "y 允许 / n 拒绝（可附原因，如：n 先列出来给我看）"
        if name in REMEMBERABLE:
            opts += " / a 本会话一直允许"
        channel.send(chat_id, f"⚠️ Agent 想执行：{name}\n{render_call(name, args)}\n\n"
                                      f"回复 {opts}\n{wait} 秒内不回复视为拒绝。")
        deadline = time.time() + wait
        while time.time() < deadline:
            left = max(1, int(deadline - time.time()))
            # chat_id, user_id, text
            for c, u, text in channel.fetch(timeout = min(20, left)):
                ans, _, note = text.strip().partition(" ")
                if c == chat_id and ans.lower() in ("y", "n", "a"):
                    return ans.lower(), note.strip()
                # 其他消息，暂存起来
                channel.pending.append((c, u, text))
        return "n", "确认超时"
    return ask


# 类比 run()
def handle_message(tg, client, sessions, chat_id, user_id, text):
    if user_id not in ALLOWED:
        print(f"[忽略] 非白名单用户 {user_id}")
        return
    
    cmd = text.strip()
    if cmd == "/reset":
        sessions.pop(chat_id, None)
        (SESSION_DIR / f"tg-{chat_id}.json").unlink(missing_ok = True)
        tg.send(chat_id, "会话已重置。")
        return

    if cmd == "/help":
            tg.send(chat_id, "[help 命令测试：/reset 重置会话，/help 显示帮助]")
            return

    if cmd == "/tasks":
        tg.send(chat_id, scheduler.format_tasks(
            [t for t in scheduler.get_scheduler().tasks if t["chat_id"] == chat_id]))
        return

    s = sessions.get(chat_id)
    if s is None:
        s = sessions[chat_id] = Session(f"tg-{chat_id}", ask = make_chat_ask(tg, chat_id))
    if cmd.startswith("/plan "):                      # 第 10 课
        text = planning.enter_plan_mode(s, cmd[len("/plan "):])
    # 备份当前会话
    backup = list(s.messages)
    scheduler.CURRENT["chat_id"] = chat_id  # 记录当前会话 ID，方便任务执行时使用 -> 避免污染 list_tasks()
    try:
        reply = run(s, text, client)        # 模型在里面可能调 schedule_task
    except Exception as e:
        # 回滚，避免留下没有配对的 tool_calls
        s.messages[:] = backup
        reply = f"[出错，本轮已撤销] {type(e).__name__}: {e}"
    finally:
        scheduler.CURRENT["chat_id"] = None # 重置当前会话 ID，避免影响其他会话
    s.save()
    # bot 发送回复
    tg.send(chat_id, reply)


# 运行过期的定时任务
def run_due_tasks(tg, client):
    sched = scheduler.get_scheduler()
    for task in sched.due():
        # 先调用 mark_started 修改下一次运行时间，再运行任务
        # 要不然如果 run 一直失败的话会进入死循环
        sched.mark_started(task)
        s = Session(f"task-{task['id']}", ask = scheduler.make_task_ask(task), persist = False)
        try:
            reply = run(s, scheduler.task_input(task), client)
        except Exception as e:
            reply = f"[定时任务出错] {type(e).__name__}: {e}"
        if task["kind"] == "heartbeat" and reply.strip() == scheduler.HEARTBEAT_OK:
            # 心跳任务且回复为 HEARTBEAT_OK，表示没有什么要报告的
            # 不发送回复给用户
            print(f"[心跳] {task['id']} 无事")
            continue
        tg.send(task["chat_id"], f"⏰ 任务 {task['id']}\n{reply}")


def main():
    if not ALLOWED:
        sys.exit("必须设置 TG_ALLOWED_USERS（逗号分隔的 Telegram 用户 ID），否则任何人都能操作你的电脑。")
    tg = Telegram(os.environ["TG_BOT_TOKEN"], timeout = POLL_TIMEOUT)
    client = make_client()
    mcp_client.load_servers()          # 第 8 课
    sessions = {}
    print("nami-agent 已启动")
    while True:
        try:
            batch = tg.poll()
        except Exception as e:
            print(f"[轮询出错] {e}，5 秒后重试")
            time.sleep(5)
            continue
        for chat_id, user_id, text in batch:
            handle_message(tg, client, sessions, chat_id, user_id, text)
        # 消息处理和任务执行在同一个线程里轮流进行
        # 所以不会出现"一个会话同时被两件事修改"的情况。
        run_due_tasks(tg, client)


if __name__ == "__main__":
    main()

