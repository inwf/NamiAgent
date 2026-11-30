# 第 08 课：MCP

学习日期：

对应课程：[MCP](../docs/08-mcp.md)

## 本课阅读的文件

- [docs/08-mcp.md](../docs/08-mcp.md)
- [lessons/lesson-08/mcp_client.py](../lessons/lesson-08/mcp_client.py)
- [lessons/lesson-08/demo_mcp_server.py](../lessons/lesson-08/demo_mcp_server.py)
- [lessons/lesson-08/tests/test_mcp.py](../lessons/lesson-08/tests/test_mcp.py)

## 本课编辑的文件

- `practice/lesson-08/demo_mcp_server.py`
- `notes/lesson-08.md`

## 本课练习目标

- [x] 增加 `echo(text)` MCP 工具，验证发现与调用过程。
- [x] 写下关键函数、数据结构或设计关系。
- [x] 完成下面的理解、改动和验证记录。

## 验证参考

完成练习后，从 NamiAgent 根目录先验证相关测试，再运行整课测试：

```bash
uv run --directory practice/lesson-08 python -m pytest -q tests/test_mcp.py
uv run --directory practice/lesson-08 python -m pytest -q
```

测试使用假模型、假渠道或临时文件，不需要加载真实 Key。

## 学习理解

- 本课解决的问题：
- 关键函数与数据结构：
- 用自己的话说明调用顺序或设计关系：

## 练习记录

- 实际修改或新增的文件：
- 修改原因：
- 这次想验证的行为：


### 了解

MCP 其实就是别人写的 tools
所以客户端要做的事情很清楚：把 MCP 服务器的工具，翻译成我们注册表里的工具
翻译完，主循环、权限、上下文管理，一行都不用改

客户端的本质是翻译：把 tools/list 的结果翻译成注册表里的工具，主循环和权限都不用改

工具一多，说明书就成了负担：主流的解法是延迟加载，或者让模型写代码来调用工具

### 一次 MCP 会话的 JSON 示例：

① 握手：initialize
客户端 → 服务器
```json
{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-11-25",
        "capabilities": {},
        "clientInfo": {
            "name": "nami-agent",
            "version": "0.8"}}
}
```
服务器 → 客户端
```json
{
    "jsonrpc": "2.0",
    "id": 1,
    "result": {
        "protocolVersion": "2025-11-25",
        "capabilities": {"tools": {}},
        "serverInfo": {"name": "demo", "version": "1.0"}}}
}
```
双方交换版本和能力。id: 1 一一对应。

② 通知：notifications/initialized
客户端 → 服务器
```json
{
    "jsonrpc": "2.0",
    "method": "notifications/initialized",
    "params": {}
}
```
没有 id，服务器不回复。 意思是「我准备好了」。

③ 列出工具：tools/list
客户端 → 服务器
```json
{
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/list",
    "params": {}
}
```
服务器 → 客户端
```json
{
    "jsonrpc": "2.0",
    "id": 2,
    "result": {"tools": [
        {"name": "now", "description": "返回当前的本地时间。", "inputSchema": {"type": "object", "properties": {}}},
  {"name": "word_count", "description": "统计一段文字的字符数和行数。", "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}
]}
```
注意 inputSchema——就是第 2 课的 JSON Schema，只是字段名叫 inputSchema 而不是 parameters。

④ 调用工具：tools/call
客户端 → 服务器
```json
{
    "jsonrpc": "2.0",
    "id": 3,
    "method": "tools/call",
    "params": {
        "name": "word_count",
        "arguments": {"text": "hello world\n第二行"}}}
```
 服务器 → 客户端
```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [
      { "type": "text", "text": "这是当前页面的截图：" },
      { "type": "image",
        "data": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
        "mimeType": "image/png" },
      { "type": "text", "text": "页面标题是「NamiAgent 文档」，有 3 个导航链接。" }
    ],
    "isError": false
  }
}
```

### 配置文件

为什么放在 ~/.nami-agent/ 而不是工作区？
配置里的 command 是一条会被执行的命令。 
如果配置在工作区里，Agent 用 write_file 改一下配置，下次启动就会运行它写的任意程序，第 3 课的所有确认都被绕过了。
这和第 4 课的会话记录、第 7 课的定时任务是同一个原则：
程序自己的状态，不放在 Agent 能碰的地方。


## 实际验证结果

实际运行的命令或检查方式：

```text
uv run --directory practice/lesson-08 python -m pytest -q
```

实际结果：

## 尚待理解的问题

-

## 本课提交记录

提交说明：
提交编号（可选）：

## 后续继续做什么

-
