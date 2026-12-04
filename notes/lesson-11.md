# 第 11 课：记忆

学习日期：

对应课程：[记忆](../docs/11-memory.md)

## 本课阅读的文件

- [docs/11-memory.md](../docs/11-memory.md)
- [lessons/lesson-11/memory.py](../lessons/lesson-11/memory.py)
- [lessons/lesson-11/context.py](../lessons/lesson-11/context.py)
- [lessons/lesson-11/tests/test_memory.py](../lessons/lesson-11/tests/test_memory.py)

## 本课编辑的文件

- `practice/lesson-11/memory.py`
- `notes/lesson-11.md`

## 本课练习目标

- [x] 重复添加同一条长期记忆时返回提示，避免重复保存。
- [x] 写下关键函数、数据结构或设计关系。
- [x] 完成下面的理解、改动和验证记录。

## 验证参考

完成练习后，从 NamiAgent 根目录先验证相关测试，再运行整课测试：

```bash
uv run --directory practice/lesson-11 python -m pytest -q tests/test_memory.py
uv run --directory practice/lesson-11 python -m pytest -q
```

测试使用假模型、假渠道或临时文件，不需要加载真实 Key。

## 学习理解

- 本课解决的问题：
- 关键函数与数据结构：
- 用自己的话说明调用顺序或设计关系：

### 一些理解

代码不难，难的是三个设计问题：记什么、谁来写、怎么防止记错。

记忆长度有上限：（2000 字）。它每一轮都要发送，第 5 课讲过常驻内容的代价。上限还有一个副作用：逼着记忆保持精炼，满了就得合并或删除旧的，而不是无限堆积。

description 里写了"不要记一次性的任务进展"。这是记忆质量最常见的问题：Agent 什么都想记，"今天修好了登录 bug"这种事很快就会把记忆塞满，而且下次毫无用处。


### 「确认疲劳」在这里放大 3 倍——你很可能无脑按 y。

子 Agent 不能写记忆。remember 加进第 9 课的 NEVER_FOR_SUB，记忆只能由主 Agent 提议。

定时任务里不能写记忆。第 7 课规定预授权只能是 fetch_url 和 write_file，remember 不在其中，无人值守时提议记忆一律被拒。


### 为什么会话中途不更新记忆？

记忆在 system prompt 里，也就是 messages 的最前面。如果每记一条就改一次，整个前缀都会变，第 4 课提过的前缀缓存会全部失效。所以会话开始时拍一张快照，中途写的内容落到文件里，下一个会话再生效。这一轮刚记下的事，模型本来就在上下文里看得到，不会因此忘掉。


### 先分清三种"记忆" -> 前面两行其实都是 “短期记忆”

短期记忆 + 长期记忆 + 会话检索

| | 内容 | 谁写 | 怎么进入上下文 |
|---|---|---|---|
| 项目说明 `AGENTS.md`（第 5 课） | 项目约定、测试命令 | 你 | 每次都放进 system prompt |
| 会话记录（第 4 课） | 某一段对话的完整原文 | 程序自动保存 | 恢复同一个会话时整段加载 |
| **长期记忆**（本课） | 跨项目、跨会话都有用的少量事实 | Agent 提议，你确认 | 会话开始时放进 system prompt |
| **会话检索**（本课） | 过去所有对话的原文 | 已经存在 | 需要时用关键词搜，搜到的片段作为工具结果 |


## 练习记录

- 实际修改或新增的文件：
- 修改原因：
- 这次想验证的行为：

## 实际验证结果

实际运行的命令或检查方式：

```text
uv run --directory practice/lesson-11 python -m pytest -q
```

实际结果：

## 尚待理解的问题

-

## 本课提交记录

提交说明：
提交编号（可选）：

## 后续继续做什么

-
