# Day 5 任务卡：记忆与上下文管理

**目标：** 解决前 4 天反复出现的问题：**步数一多，messages 越堆越长，每一步都要重发全部历史，越来越贵**。同时让 Agent 在程序退出后，下次启动还能记得你。

**档位：** 第一档（读懂摘要压缩）→ 第二档（填空）→ 第三档（自己写 remember 工具）

---

## 先弄清两种记忆

| | 短期记忆 | 长期记忆 |
|---|---|---|
| 存在哪 | `messages`（内存里的 list） | `memory.json`（硬盘上的文件） |
| 程序退出后 | 没了 | 还在 |
| 要解决的问题 | 太长了：贵、慢、可能超出上限 | 记不住：每次启动都从零开始 |
| 今天的做法 | ① 清理旧的工具结果 ② 把早期对话压缩成摘要 | 用 `remember` 工具写进文件，启动时放进 system prompt |

**“上下文工程”** 管理的就是这件事：每一步发给模型的 messages 里，**放什么、不放什么、用什么形式放**。

---

## 今天的文件

| 文件 | 状态 | 作用 |
|---|---|---|
| [src/memory.py](../src/memory.py) | **4 个 TODO** | 清理旧工具结果、摘要压缩、读写 memory.json |
| [src/assistant.py](../src/assistant.py) | 我已经改好了 | 支持连续聊多轮；每一步之前管理上下文；每一步打印输入了多少 tokens |
| [src/toolbox.py](../src/toolbox.py) | **你来加 remember 工具** | 让 Agent 能写长期记忆 |

`assistant.py` 现在可以这样用：

```bash
python src/assistant.py                               # 交互模式，输入 exit 退出
python src/assistant.py "问题1" "问题2" "问题3"          # 依次提问，共享同一段对话
```

---

## A. 先读，再预测（第一档）　约 30 分钟

1. 读 [src/memory.py](../src/memory.py) 的 `compress_history()`，重点看这几处：
   - 切分点 `cut` 是怎么选的，为什么**只能选在 user 消息前面**？
   - 摘要放在哪里？（提示：找 `SUMMARY_MARK`）
   - 为什么要把旧摘要和新内容合并？
2. 看 [src/assistant.py](../src/assistant.py) 的 `run_agent()`，找出“发请求之前，先管理一下上下文”那一段。

然后回答 3 个预测：

1. `clear_old_tool_results` 把旧的工具结果换成了一句话，但 `tool_call_id` 没动。如果把整条 tool 消息**删掉**而不是替换内容，会发生什么？（联系 Day 3 破坏实验 1）
2. 旧的工具结果被清理后，如果模型后面又需要那段内容，它会怎么办？这对成本有什么影响？
3. 摘要压缩要额外调用一次模型。为什么不每一步都压缩，而是超过 `COMPRESS_AT_TOKENS` 才压缩？

---

## B. 填空（第二档）　约 30 分钟

完成 [src/memory.py](../src/memory.py) 里的 4 个 TODO，一共约 7 行：

| TODO | 在哪个函数 | 做什么 | 行数 |
|---|---|---|---|
| 1 | `clear_old_tool_results` | 找出所有工具结果的下标 | 3 |
| 2 | `clear_old_tool_results` | 换成占位说明，记下省掉多少字 | 2 |
| 3 | `load_memory` | 读 memory.json，转成 dict | 1 |
| 4 | `save_memory` | 把 dict 转成文字，写进 memory.json | 1 |

**验收：**

```bash
python src/assistant.py "ReAct 的局限性有哪些？" "Plan-and-Solve 适合什么任务？"
```

能看到 `（清理了旧的工具结果，省掉 xxx 字）`，而且后面几步的输入 tokens 不再一路上涨。

---

## C. 自己写 remember 工具（第三档）　约 45 分钟

**1. 在 [src/toolbox.py](../src/toolbox.py) 里加 `remember` 工具**

- 参数：`key`（记忆的名字，比如“学习进度”“薄弱概念”）、`value`（要记住的内容）
- 做三件事：
  - 用 `load_memory()` 读出 dict
  - 设置 `memory[key] = value`
  - 用 `save_memory(memory)` 写回去
- 返回一句确认的话，比如 `已记住：学习进度 = 学完第四章`
- 文件开头要导入：`from memory import load_memory, save_memory`
- 工具说明里写清楚：**什么该记**（进度、偏好、没掌握的概念），**什么不该记**（一次性的问题）

**2. 在 [src/assistant.py](../src/assistant.py) 的 `SYSTEM_PROMPT` 里加一句**

告诉模型什么时候该用 remember。

**验收：两次运行，中间退出程序**

```bash
python src/assistant.py "我已经学完第四章了，不过 Reflection 还不太懂，帮我记一下"
```

```bash
python src/assistant.py "我现在学到哪了？哪个概念还没掌握？"
```

第二次是一个全新的进程，它应该能答出“第四章”和“Reflection”。

---

## D. 破坏实验　约 30 分钟

1. **从错误的位置切：** 把 `compress_history` 里的切分点改成 `cut = len(messages) - 3`（不管那里是什么消息），再跑一段会触发压缩的多轮对话。会发生什么？
2. **一条都不留：** 把 `KEEP_TOOL_RESULTS` 改成 `0`，Agent 还能正常回答吗？为什么？
3. **摘要太短：** 把摘要提示词里的“不超过 300 字”改成“不超过 20 字”，压缩之后再问前面聊过的细节。
4. **什么都记：** 让 Agent “把我说的每句话都记下来”，聊几轮后打开 memory.json 看看，再想想下次启动时 system prompt 会变成什么样。

每个实验做完都要**改回原样**。

---

## E. 思考题　写进 NOTES.md 的 Day 5

- 短期记忆和长期记忆分别存在哪？各自解决什么问题？
- “清理旧工具结果”和“摘要压缩”各有什么代价？
- 今天的长期记忆是“启动时全部放进 system prompt”。还有一种做法是只在需要时用 `recall` 工具去查。各有什么好坏？
- “上下文工程”到底在管理什么？

---

## 完成后

告诉我 “Day 5 写完了”，我帮你跑验收，然后提交：

```
Day 5: 记忆与上下文管理
```
