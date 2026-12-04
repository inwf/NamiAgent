# 测试命令：在 NamiAgent 根目录复制执行，不需要真实 API Key。
# 完整测试：uv run --directory practice/lesson-11 python -m pytest -q
# 只测基础实现：uv run --directory practice/lesson-11 python -m pytest -q -k "not practice_exercise"


"""mcp_client.py —— 第 8 课：最小的 MCP 客户端（stdio 传输，不依赖 SDK）

MCP 服务器是一个独立进程。我们通过它的 stdin/stdout 收发 JSON-RPC 2.0 消息，
每条消息一行。握手之后问它有哪些工具，再把每个工具注册进第 2 课的注册表。
"""


# MCP Client 就是把 MCP Server 的工具注册成 tools
# 后面直接用 fastMCP 了，不用手搓协议
# 真实项目里一般用官方 SDK 写服务器，几行就够

import json
import os
import subprocess
import threading
from context import STATE_DIR
from permissions import TOOL_RISK, Risk
from tools import TOOLS

PROTOCOL_VERSION = "2025-11-25"
# 配置放在状态目录，不在工作区：能改配置，就能让 Agent 启动任意程序
CONFIG_FILE = STATE_DIR / "mcp.json"
TIMEOUT = 30

class MCPError(Exception):
    """MCP 协议错误。"""
    pass

class MCPServer:
    """一个 MCP 服务器进程，以及和它说话的方法。"""

    # 启动子进程，拿到 proc。
    def __init__(self, name, command, args = (), env = None):
        self.name = name
        # proc就是子进程
        # subprocess.Popen 是「启动一个外部程序作为子进程，并保持和它通信」的底层接口
        self.proc = subprocess.Popen(
            [command, *args], stdin = subprocess.PIPE, stdout = subprocess.PIPE, 
            stderr=subprocess.DEVNULL,              # 服务器的日志走 stderr，这里直接丢掉
            text = True, encoding = "utf-8", bufsize = 1,
            env = {**os.environ, **(env or {})}
        )
        # next_id = 0 是请求编号的起点——每个请求一个唯一 id，用来配对响应。
        self.next_id = 0
        self.lock = threading.Lock()                # 第 9 课的子 Agent 可能并发调用

    # ---------- JSON-RPC ----------
    # 发送请求到子进程
    def _send(self, msg):
        # 一条消息一行
        self.proc.stdin.write(json.dumps(msg, ensure_ascii = False) + "\n")
        self.proc.stdin.flush()

    # 加锁 -> 一次只有一个 agent 可以给 mcp-server 发送请求
    # 要不然 A 读了 B 的请求的回复后直接 continue了，导致 B 以为自己没收到回复
    # 发送请求到子进程，并等待响应
    def request(self, method, params = None):
        with self.lock:
            # rid -> Request ID
            # rid 是这次请求的编号，用来在响应里认出「这是我发的那个」
            # 服务器返回的时候也带上 id，如果 id 与我请求的 rid 一致，说明这是我的响应
            self.next_id += 1
            rid = self.next_id
            self._send({
                "jsonrpc": "2.0",
                "id": rid,
                "method": method,
                "params": params or {}
            })
            # 等待响应
            while True:
                line = self._readline()
                msg = json.loads(line)
                # 服务器主动发来的通知，这一版先忽略
                if msg["id"] != rid:
                    continue
                if "error" in msg:
                    raise MCPError(f"{msg['error'].get('code')}: {msg['error'].get('message')}")
                return msg["result"]


    # 发送没有 id 的通知到子进程（没有 id 所以就没有响应）
    def notify(self, method, params = None):
        with self.lock:
            self._send({
                "jsonrpc": "2.0",
                "method": method,
                "params": params or {}
            })


    # 问题：readline() 会永久阻塞，直到有响应
    # 解决：用 _readline() 封装一层
    # readline() 一次读一行，然后将读取位置移动到下一行的开头
    def _readline(self):
        result = []
        t= threading.Thread(target = lambda: result.append(self.proc.stdout.readline()))
        t.start()
        t.join(TIMEOUT)
        if not result or not result[0]:
            raise MCPError(f"MCP 服务器 {self.name} 没有响应或已退出")
        return result[0]


    # ---------- MCP ----------

# 下面是一次完整 MCP 会话的实际消息流，每行一条 JSON。
# ① 握手：initialize
# 客户端 → 服务器
# {
#     "jsonrpc": "2.0",
#     "id": 1,
#     "method": "initialize",
#     "params": {
#         "protocolVersion": "2025-11-25",
#         "capabilities": {},
#         "clientInfo": {
#             "name": "nami-agent",
#             "version": "0.8"}}
# }
# 服务器 → 客户端
# {
#     "jsonrpc": "2.0",
#     "id": 1,
#     "result": {
#         "protocolVersion": "2025-11-25",
#         "capabilities": {"tools": {}},
#         "serverInfo": {"name": "demo", "version": "1.0"}}}
# }
# 双方交换版本和能力。id: 1 一一对应。

# ② 通知：notifications/initialized
# 客户端 → 服务器
# {
#     "jsonrpc": "2.0",
#     "method": "notifications/initialized",
#     "params": {}
# }
# 没有 id，服务器不回复。 意思是「我准备好了」。

# ③ 列出工具：tools/list
# 客户端 → 服务器
# {
#     "jsonrpc": "2.0",
#     "id": 2,
#     "method": "tools/list",
#     "params": {}
# }
# 服务器 → 客户端
# {
#     "jsonrpc": "2.0",
#     "id": 2,
#     "result": {"tools": [
#         {"name": "now", "description": "返回当前的本地时间。", "inputSchema": {"type": "object", "properties": {}}},
#   {"name": "word_count", "description": "统计一段文字的字符数和行数。", "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}
# ]}
# }
# 注意 inputSchema——就是第 2 课的 JSON Schema，只是字段名叫 inputSchema 而不是 parameters。

# ④ 调用工具：tools/call
# 客户端 → 服务器
# {
#     "jsonrpc": "2.0",
#     "id": 3,
#     "method": "tools/call",
#     "params": {
#         "name": "word_count",
#         "arguments": {"text": "hello world\n第二行"}}
# }
# 服务器 → 客户端
# {
#   "jsonrpc": "2.0",
#   "id": 3,
#   "result": {
#     "content": [
#       { "type": "text", "text": "这是当前页面的截图：" },
#       { "type": "image",
#         "data": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
#         "mimeType": "image/png" },
#       { "type": "text", "text": "页面标题是「NamiAgent 文档」，有 3 个导航链接。" }
#     ],
#     "isError": false
#   }
# }

    def initialize(self):
        info = self.request("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {
                "name": "nami-agent",
                "version": "0.8"}}
        )
        self.notify("notifications/initialized")
        return info

    def list_tools(self):
        tools, cursor = [], None
        while True:
            # 工具多时会分页
            result = self.request("tools/list", {"cursor": cursor} if cursor else {})
            tools += result.get("tools", [])
            cursor = result.get("nextCursor")
            if not cursor:
                return tools

    def call_tool(self, tool, arguments):
        result = self.request("tools/call", {
            "name": tool,
            "arguments": arguments
        })
        parts = []
        for block in result.get("content", []):
            if block.get("type") == "text":
                parts.append(block.get("text"))
            else:
                # 图片、音频等，这一版先占位，只告诉模型有这么个东西
                parts.append(f"[{block.get('type')} 内容，已省略]")
        text = "\n".join(parts) or "(空结果)"
        return f"Error: {text}" if result.get("isError") else text

    def close(self):
        try:
            # 规范建议：先关输入流，让服务器自己退出
            self.proc.stdin.close()
            self.proc.wait(timeout = 3)
        except Exception:
            self.proc.kill()


SERVERS = {}


def register_server(server, safe = ()):
    """把一个服务器的全部工具注册成 mcp__服务器__工具。"""
    for t in server.list_tools():
        full = f"mcp__{server.name}__{t['name']}"
        # 描述也是提示词，限制长度
        desc = (t.get("description") or "")[:1000]
        TOOLS[full] = {
            "schema": {"type": "function", "function": {
                "name": full,
                "description": f"[MCP:{server.name}] {desc}",
                "parameters": t.get("inputSchema") or {"type": "object", "properties": {}}
            }},
            # 这行是给每个 MCP 工具造一个「可调用的包装函数」
            # 让第 2 课的 execute() 能像调本地工具一样调它。
            "func": lambda _s=server, _t=t["name"], **args: _s.call_tool(_t, args),
        }
        # 默认不登记风险 = 按 CONFIRM 处理；只有配置里点名的工具才算只读
        if t["name"] in safe:
            TOOL_RISK[full] = Risk.SAFE
    SERVERS[server.name] = server

def load_servers(config_file = CONFIG_FILE, log = print):
    """读取 ~/.nami-agent/mcp.json，启动并注册里面的每个服务器。"""
    if not config_file.exists():
        return
    config = json.loads(config_file.read_text(encoding = "utf-8"))
    for name, spec in config.get("servers", {}).items():
        try:
            s = MCPServer(name, spec["command"],spec.get("args", []),spec.get("env"))
            s.initialize()
            register_server(s, safe = set(spec.get("safe_tools", [])))
            log(f"[MCP] {name}：已接入 {sum(k.startswith(f'mcp__{name}__') for k in TOOLS)} 个工具")
        except Exception as e:
            # 一个服务器起不来，不影响其他的
            log(f"[MCP] {name} 启动失败：{e}")


def close_all():
    for s in SERVERS.values():
        s.close()
    SERVERS.clear()


