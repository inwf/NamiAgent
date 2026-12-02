# 第 10 课：计划

学习日期：

对应课程：[计划](../docs/10-planning.md)

## 本课阅读的文件

- [docs/10-planning.md](../docs/10-planning.md)
- [lessons/lesson-10/planning.py](../lessons/lesson-10/planning.py)
- [lessons/lesson-10/tests/test_planning.py](../lessons/lesson-10/tests/test_planning.py)

## 本课编辑的文件

- `practice/lesson-10/planning.py`
- `notes/lesson-10.md`

## 本课练习目标

- [x] 拒绝内容重复的计划步骤，并验证拒绝后原计划保留。
- [x] 写下关键函数、数据结构或设计关系。
- [x] 完成下面的理解、改动和验证记录。

## 验证参考

完成练习后，从 NamiAgent 根目录先验证相关测试，再运行整课测试：

```bash
uv run --directory practice/lesson-10 python -m pytest -q tests/test_planning.py
uv run --directory practice/lesson-10 python -m pytest -q
```

测试使用假模型、假渠道或临时文件，不需要加载真实 Key。

## 学习理解

- 本课解决的问题：
- 关键函数与数据结构：
- 用自己的话说明调用顺序或设计关系：

### 几家 Agent 的设计哲学

Claude Code：计划模式 + 待办工具。 它的计划模式是六种权限模式之一，在这个模式下 Claude 只调查、出方案，批准后才开始改。它也有待办清单工具，长任务里你会看到它一边做一边勾掉。

有意思的是实现方式。Flask 的作者 Armin Ronacher 去年底专门研究过 Claude Code 的计划模式，结论是：只读主要靠注入的一段提醒告诉模型"除了计划文件什么都不能改"，写文件的工具其实还在，他没找到别的强制手段；计划本身是模型写到一个计划目录里的 Markdown 文件，退出计划模式的工具读取这个文件，交给你审批。他的观点是，计划模式的效果大部分来自提示词，框架提供的主要是交互体验。这和本课"只读由代码强制"是两种取舍：靠提示词更灵活，模型可以在计划阶段写草稿文件；靠代码更可靠，但限制也更死。

Codex：update_plan。 Codex 给模型的计划工具就叫 update_plan，本课的待办清单借用了它的名字和思路：模型维护一份带状态的步骤列表。

Grok Build：计划可以逐条改。 它的计划模式里，你不只是批准或拒绝，还可以对某一步批注、改写某一步，再让它执行。这比本课的 y/n 加一句原因更细。

Pi：没有计划模式。 Pi 的文档明确列出不做计划模式，也不做内置的待办清单。用 Ronacher 的话，他自己的做法是让 Agent 先问清问题，在编辑器里回答，再迭代一个 Markdown 交接文件，效果相当，而且文件就在眼前，可以直接改。他还提到另一个编码 Agent Amp 也在去掉计划模式。这代表了一种观点：计划不需要专门的模式，一个文件加一句提示就够了。

DeepSeek Harness：计划和目标是工具。 它的 Standard 模式里，计划（planning）和目标（goals）是给模型的工具之一，和本课的 update_plan 是同一类东西。

几家的分歧，归结起来是一个问题：计划要多正式？ 从"一个 Markdown 文件"（Pi）到"一种权限模式"（Claude Code），再到"由代码强制的只读加审批"（本课），越正式越可靠，也越笨重。对一个能执行命令的 Agent，本课选了可靠。


### update_plan 后的历史计划怎么办？

旧版本替换成一句话（OLD_PLAN 占位符）。 十个步骤更新十次，就有十份几乎一样的清单躺在上下文里。只保留最新一版，旧的换成"已被取代"。代价是改动了历史消息，第 4 课说过这会影响前缀缓存。这里的取舍是：计划很短，被替换的位置分散，和反复堆积相比，这点缓存损失可以接受。

### 计划模式：计划是给人看的

待办清单解决的是"忘"。"理解偏了"要靠另一个办法：在动手之前，强制有一个人看方案的环节。



## 练习记录

- 实际修改或新增的文件：
- 修改原因：
- 这次想验证的行为：

## 实际验证结果

实际运行的命令或检查方式：

```text
uv run --directory practice/lesson-10 python -m pytest -q
```

实际结果：

## 尚待理解的问题

-

## 本课提交记录

提交说明：
提交编号（可选）：

## 后续继续做什么

-
