# 第 09 课：子 Agent

学习日期：

对应课程：[子 Agent](../docs/09-subagents.md)

## 本课阅读的文件

- [docs/09-subagents.md](../docs/09-subagents.md)
- [lessons/lesson-09/subagent.py](../lessons/lesson-09/subagent.py)
- [lessons/lesson-09/agent.py](../lessons/lesson-09/agent.py)
- [lessons/lesson-09/tests/test_subagent.py](../lessons/lesson-09/tests/test_subagent.py)

## 本课编辑的文件

- `practice/lesson-09/subagent.py`
- `notes/lesson-09.md`

## 本课练习目标

- [x] 为 `delegate()` 添加 `kind` 校验，拒绝非法类型。
- [x] 写下关键函数、数据结构或设计关系。
- [x] 完成下面的理解、改动和验证记录。

## 验证参考

完成练习后，从 NamiAgent 根目录先验证相关测试，再运行整课测试：

```bash
uv run --directory practice/lesson-09 python -m pytest -q tests/test_subagent.py
uv run --directory practice/lesson-09 python -m pytest -q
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

### 一些理解

它解决的是上下文问题：查资料的过程留在子 Agent 里，主 Agent 只拿结论

token 就是 saved 的自动化版本——你不用自己记旧值，set() 帮你记了，存在 token 里。

为什么项目里用 token 而不是手动存

 手动存（可以，但啰嗦）
```python
old = CURRENT.get()
CURRENT.set(new)
try:
    ...
finally:
    CURRENT.set(old)          # ← 手动恢复
```

token（项目里的写法）
```python
token = CURRENT.set(new)
try:
    ...
finally:
    CURRENT.reset(token)      # ← 自动恢复，就是自动恢复成 token 的上一个版本
```

### 出现的提示词

SUB_SYSTEM = ("你是一个子 Agent，被主 Agent 派来完成一件具体的事。"
              "你看不到主 Agent 和用户之前的对话，只能根据下面的任务说明行动。"
              "完成后用简洁的文字汇报结论，写清楚依据（读了哪些文件、看到了什么），"
              "不要贴大段原文。做不到就直接说明原因。")

两句话最重要
- "看不到之前的对话" 让它不去假设上下文
- "不要贴大段原文" 保证交回去的是结论，不然把原文搬回主 Agent，子 Agent 就白派了。

_current() 从 CURRENT 里取出主 Agent，并检查层数，超过 MAX_DEPTH 就拒绝。描述里的"适合：要读很多内容但只需要结论的任务"是在教模型什么时候该派。第 2 课说过，description 本质上是提示词。



### 多Agent 的探索

子 Agent 是多 Agent 最简单的形态：一个管理者，几个干完活就走的帮手。再往前一步，就是几个 Agent 长期共存、互相发消息、分工协作。听起来很强大，但业界在这件事上踩过不少坑，结论值得先知道。

1. 多 Agent 很贵。 Anthropic 2025 年公开过他们的多 Agent 研究系统：一个主 Agent 规划，多个子 Agent 并行搜索。在内部的研究类评测上，它比单个 Agent 的表现高出 90.2%。但代价是：Agent 一般比普通聊天多用约 4 倍的 token，多 Agent 系统约 15 倍。他们还发现，在一个浏览类评测里，token 用量本身就能解释 80% 的表现差异。换句话说，多 Agent 好用，很大程度上是因为它允许在一个问题上花更多的 token。

2. 编码这类任务，可并行的部分不多。 同一篇文章写道：需要所有 Agent 共享同一份上下文、或者 Agent 之间依赖很多的任务，不适合多 Agent，而大部分编码任务真正能并行的部分比研究任务少。他们早期的版本还出现过一个简单问题派出 50 个子 Agent 的情况，后来在提示词里写明了"什么规模的问题派几个"。

3. 写操作要保持单线程。 做 Devin 的 Cognition 2025 年写过一篇《Don't Build Multi-Agents》，核心论点是：每一次修改都隐含着决定（代码风格、边界情况怎么处理），几个 Agent 同时写，这些隐含的决定会互相冲突。今年 4 月他们发了续篇，结论更新了，但方向没变：多个 Agent 同时写代码的方案，至今没有真正被用起来；行得通的模式是写操作保持单线程，其他 Agent 贡献"智力"而不是"动作"。比如一个 Agent 写代码，另一个用干净的上下文做代码评审；或者一个管理者拆任务、派出子 Agent、汇总结果。

这也是本课设计的依据：并行的只读，写入的单线程。


#### 一些局限性

子 Agent 看不到主对话，全靠任务说明。 主 Agent 写的任务说明不清楚，子 Agent 就会做偏，而且主 Agent 很难察觉。Anthropic 的经验是，给子 Agent 的说明要写清目标、输出格式、可用的工具和任务边界。

多 Agent 的收益很大程度来自花了更多 token


## 实际验证结果

实际运行的命令或检查方式：

```text
uv run --directory practice/lesson-09 python -m pytest -q
```

实际结果：

## 尚待理解的问题

-

## 本课提交记录

提交说明：
提交编号（可选）：

## 后续继续做什么

-
