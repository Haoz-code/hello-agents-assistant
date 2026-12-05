# Day 3 任务卡：原生 Tool Calling + 工具注册

**目标：** 把 Day 2 “靠提示词规定格式、靠正则解析”的做法，换成 API 原生支持的工具调用，并亲眼对比两者的差别。

**档位：** 第二档（填空）→ 第三档（改功能）

---

## 今天的文件

| 文件 | 状态 | 作用 |
|---|---|---|
| [src/toolbox.py](../src/toolbox.py) | 已写好，读懂即可 | 新工具箱：`@tool` 装饰器自动生成说明书；新增 `write_note` 工具 |
| [src/llm.py](../src/llm.py) | 新增 `tools` 参数 | 把工具说明书发给模型 |
| [src/assistant.py](../src/assistant.py) | **4 个 TODO 等你填** | 原生 tool calling 版的 Agent，从今天起它就是主 Agent |
| `src/agent.py`、`src/tools.py` | 不动 | Day 2 的版本，留着做对比 |

---

## A. 先读，再预测（第一档）　约 30 分钟

1. 读 [src/toolbox.py](../src/toolbox.py)。重点看两处：
   - `tool()` 装饰器怎么把一个函数变成“说明书”
   - 四个工具是怎么用 `@tool(...)` 登记的
2. 对比 Day 2 和 Day 3 的 `SYSTEM_PROMPT`，看看 Day 3 的短了多少。

然后在对话里回答 3 个预测：

1. `list_dir` 自动生成的说明书里，`"required"` 会是什么？`read_file` 的呢？（提示：看函数参数有没有默认值）
2. Day 2 提示词里那一大段“可用工具”和“回复格式”，到 Day 3 去哪儿了？
3. 模型想调用 `read_file`，从第 136 行开始读第四章。你猜 `call.function.arguments` 长什么样？

运行下面的命令，可以验证第 1 题：

```bash
python src/toolbox.py
```

---

## B. 填空（第二档）　约 45 分钟

完成 [src/assistant.py](../src/assistant.py) 里的 4 个 TODO，一共约 6 行：

| TODO | 做什么 | 行数 |
|---|---|---|
| 1 | 模型不调用工具了，就返回最终答案 | 2 |
| 2 | 把模型带着 `tool_calls` 的那条消息追加进 messages | 1 |
| 3 | 取出工具名和参数 | 2 |
| 4 | 用 `role: "tool"` 把工具结果追加进 messages | 1 |

**验收（两条都要过）：**

```bash
python src/assistant.py "第四章讲了哪些智能体范式？每种用一句话概括"
```

```bash
python src/assistant.py "读第四章 Plan-and-Solve 那一节，写一份 200 字左右的摘要，保存成笔记 第四章-Plan-and-Solve.md"
```

第二条跑完后，打开 `notes/第四章-Plan-and-Solve.md`，看看 Agent 写的笔记。

---

## C. 破坏实验 + 改功能　约 45 分钟

1. **删掉 TODO 2 那一行**再跑。API 会怎么反应？和 Day 2 少追加一条消息时的反应比，有什么不同？
2. **把工具说明写含糊：** 把 `grep` 的说明改成 `"搜索"`，参数说明改成 `""`，再问 Day 2 那道 Rust 的问题。看它还会不会搜两遍大小写。
3. **Day 2 vs Day 3：** 同一个问题，分别用 `agent.py` 和 `assistant.py` 各跑一次，对比步数和过程。

每个实验做完都要**改回原样**。

**改功能（第三档）：最后一步提醒**

Day 2 的破坏实验里，Agent 刚找到文件夹就被强行停下了。现在来修这个问题：

- 当 `step == MAX_STEPS` 时，先往 messages 里追加一条提醒，比如“这是最后一步了，不能再调用工具，请根据已有信息直接回答”
- 这一轮调用 `chat()` 时**不传 tools**，模型就无法再调用工具，只能回答

怎么验证：把 `MAX_STEPS` 临时改成 `3`，Agent 应该在第 3 步给出一个回答，而不是“走了 3 步还没得出答案”。

---

## D. 思考题　写进 NOTES.md 的 Day 3

- 原生 tool calling 解决了 Day 2 正则解析的哪些问题？
- 为什么工具结果要带 `tool_call_id`？（提示：模型一次可能同时调用好几个工具）
- 工具的 description 写得好坏，为什么影响这么大？模型选工具的依据到底是什么？
- `write_note` 为什么要限制文件名，不许带目录？

---

## 完成后

告诉我 “Day 3 写完了”，我会帮你跑验收，然后提交：

```
Day 3: 原生 tool calling 与工具注册
```
