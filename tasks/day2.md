# Day 2 任务卡：手写 ReAct，让模型学会用工具

**目标：** 亲手写出 Agent 最核心的那个循环：

```
模型说要调用哪个工具 → 你的代码真的去执行 → 把结果放回 messages → 再问模型
```

**档位：** 第一档（预测）→ 第二档（填空）

这正是教程第四章 4.2 节讲的 ReAct。今天你不是在读它，而是在亲手写它。

---

## 今天的文件

| 文件 | 状态 | 作用 |
|---|---|---|
| [src/tools.py](../src/tools.py) | 已写好，读懂即可 | 三个工具：`list_dir`、`read_file`、`grep`，只能访问教程的 docs 目录 |
| [src/llm.py](../src/llm.py) | 新增了 `stop` 参数 | 模型一写出指定的字符串就立刻停下 |
| [src/agent.py](../src/agent.py) | **5 个 TODO 等你填** | ReAct 循环 |

---

## A. 先读，再预测（第一档）　约 30 分钟

1. 读 [src/tools.py](../src/tools.py)。注意：工具就是普通的 Python 函数，**输入一个字符串，返回一个字符串**。
2. 读 [src/agent.py](../src/agent.py) 里的 `SYSTEM_PROMPT` 和 `run_agent()` 的整体结构，TODO 先不用管。

然后在对话里回答下面 3 个预测：

1. 问 Agent “第四章讲了哪些智能体范式？”，你猜它**第 1 步**会写出什么 Action？
2. 如果模型写出 `Action: read_file[../../.env]`，想去读你的 API key，会发生什么？（答案在 `tools.py` 里）
3. 调用 `chat()` 时传了 `stop=["Observation:"]`。不传的话，你猜会出什么问题？

---

## B. 填空（第二档）　约 60 分钟

完成 [src/agent.py](../src/agent.py) 里的 5 个 TODO，一共大约 7 行：

| TODO | 做什么 | 行数 |
|---|---|---|
| 1 | 发现 `Final Answer:` 就把答案取出来 return | 2 |
| 2 | 用正则找出 Action | 1 |
| 3 | 取出工具名和参数 | 1 |
| 4 | **真正执行工具** | 1 |
| 5 | 把这一步的结果追加进 messages | 2 |

**验收：** 运行下面的命令，它能自己找到第四章的文件，答出三种范式，并注明出处：

```bash
python src/agent.py "第四章讲了哪些智能体范式？每种用一句话概括"
```

跑通后，再看一遍屏幕上每一步打印出来的 Thought / Action / Observation，这就是 ReAct 轨迹。

---

## C. 破坏实验　约 30 分钟

1. **去掉 stop：** 把 `stop=["Observation:"]` 删掉再跑。观察模型有没有**自己编造** Observation。
2. **步数太少：** 把 `MAX_STEPS` 改成 `2`，会发生什么？
3. **问教程里没有的东西：** 比如 “教程里怎么用 Rust 写 Agent？”。它会老实说找不到，还是会编一个答案？

每个实验做完都要**改回原样**。

---

## D. 思考题　写进 NOTES.md 的 Day 2

- “调用工具”这件事，到底是谁在调用？模型做了什么，你的代码又做了什么？
- 为什么 Observation 必须放回 messages？（联系 Day 1 的结论）
- Observation 为什么用 `role: "user"` 放回去？这样做有什么别扭的地方？（Day 3 会换成正式的做法）
- 正则解析模型的输出，有哪些地方可能出错？

---

## 完成后

告诉我 “Day 2 写完了”。我会帮你跑验收和破坏实验，看你的代码，然后提交：

```
Day 2: 手写 ReAct 循环
```
