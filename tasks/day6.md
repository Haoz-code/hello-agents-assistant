# Day 6 任务卡：规划与反思

**目标：** 把第四章的 Plan-and-Solve 和 Reflection 写进自己的 Agent。

**档位：** 第二档（填空）→ 第三档（改）→ 第四档（自己写反思循环）

---

## 先弄清三种范式的关系

它们不是三选一，**Plan-and-Solve 和 Reflection 都是套在 ReAct 外面的一层**：

```
ReAct（已有的 run_agent）       想一步 → 用工具 → 看结果 → 再想一步 …… → 答案

Plan-and-Solve                 先列计划 → 第 1 步[run_agent] → 第 2 步[run_agent] → … → 答案
                               在 ReAct 的【前面】加了一次规划

Reflection                     [run_agent] → 检查 → 有问题？→ [run_agent 修改] → 再检查 → … → 答案
                               在 ReAct 的【后面】加了检查和修改
```

三种范式里真正干活的都是 Day 3 写的 `run_agent()`，所以今天不用改它。

---

## 今天的文件

| 文件 | 状态 | 作用 |
|---|---|---|
| [src/planner.py](../src/planner.py) | 新文件，**2 个 TODO** | Plan-and-Solve |
| [src/reflection.py](../src/reflection.py) | 新文件，**3 个 TODO** | Reflection |
| [src/app.py](../src/app.py) | 新文件，已写好 | 总入口，用 `--plan` / `--reflect` 选范式 |
| [src/llm.py](../src/llm.py) | 加了一个函数 | `chat_json()`：让模型输出 JSON，转成 dict 返回 |

还没写的 TODO 下面有一行 `raise NotImplementedError("TODO x 还没写")`，意思是“跑到这里就报错停下”。**写完一个，就删掉对应的那一行。**

---

## A. 先预测　约 15 分钟

1. `execute_plan` 里，每一步都调用 `run_agent(prompt)`，**没有传 messages**。那第 2 步是怎么知道第 1 步查到了什么的？（看 `STEP_PROMPT`）
2. 检查出处分了两层：`check_citations`（代码）和 `review`（模型）。“出处里的文件不存在”和“原文根本没这么说”，分别该由哪一层来查？为什么？
3. 检查出问题后，让模型去修改的那次 `run_agent`，**要不要传 messages**？不传会怎样？

---

## B. Plan-and-Solve（第二档）　约 30 分钟

完成 [src/planner.py](../src/planner.py)：

| TODO | 做什么 | 行数 |
|---|---|---|
| 1 | `make_plan`：准备 messages，让模型出计划 | 约 5 |
| 2 | `execute_plan`：执行一步，把结果留给后面的步骤 | 2 |

**测试 TODO 1**（只出计划，不执行）：

```bash
~/.venvs/hello-agents/bin/python src/planner.py
```

**B 部分验收**（大约要跑 2 分钟）：

```bash
~/.venvs/hello-agents/bin/python src/app.py --plan "把第 4 章出成 5 道测验题，附答案和出处，存成笔记 第四章测验.md"
```

跑完打开 `notes/第四章测验.md`，里面应该有 5 道题。

---

## C. Reflection（第二档 → 第四档）　约 60 分钟

完成 [src/reflection.py](../src/reflection.py)：

| TODO | 做什么 | 行数 | 档位 |
|---|---|---|---|
| 3 | `check_citations`：用代码检查出处存不存在 | 5 | 第三档 |
| 4 | `review`：让模型当评审员 | 约 5 | 第二档 |
| 5 | `answer_with_reflection`：反思循环 | 8–10 | **第四档** |

`extract_citations`（从回答里取出所有出处）和 `find_section`（去教程里找那一节的原文）已经写好，会用就行，不用读懂里面的正则。

**测试 TODO 3、4**（用一份故意写错的回答，不用跑 Agent）：

```bash
~/.venvs/hello-agents/bin/python src/reflection.py
```

**C 部分验收**：

```bash
~/.venvs/hello-agents/bin/python src/app.py --reflect "Reflection 和 ReAct 有什么区别？"
```

至少要看到一次 `🔍` 拦下了有问题的回答。模型每次的回答都不一样，一次没拦下就多跑几次，或者换个问题。

---

## D. 破坏实验　约 30 分钟

先猜结果，再跑（告诉我“跑破坏实验”，我在内存里打补丁跑，不动你的文件）：

1. **规划者不了解执行者：** 删掉 `PLAN_PROMPT` 里“助手的能力和限制”那一段，测验题任务还能完成吗？
2. **不传前面的结果：** 让 `done` 永远是空的，会怎样？
3. **某一步注定失败：** 在计划里插入一步“阅读 chapter99 的内容”。Agent 会停下、跳过，还是编一个结果出来？
4. **评审员看不到原文：** `review` 里不给原文，它还能发现“只调用一次模型”是错的吗？

---

## E. 思考题　写进 NOTES.md 的 Day 6

1. ReAct、Plan-and-Solve、Reflection 的循环结构分别长什么样？用自己的话画出来
2. 什么样的任务适合先规划？什么样的任务规划了反而是浪费？
3. 计划中的某一步失败了，应该重新规划，还是跳过？
4. 让模型检查自己的回答，靠得住吗？怎样让它更靠得住？

---

## 完成后

告诉我 “Day 6 写完了”，我帮你检查、跑验收，然后提交：

```
Day 6: 规划与反思
```
