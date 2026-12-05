# Day 4 任务卡：检索（RAG）

**目标：** 让 Agent 不再一个关键词一个关键词地试，而是按**相关度**一次找出最相关的几段原文，并在回答里标注出处。

**档位：** 第二档（填空）→ 第三档（自己写一个工具）

---

## 先弄清三个词

| 词 | 意思 |
|---|---|
| **RAG** | Retrieval-Augmented Generation，检索增强生成：先**检索**相关资料，塞进 messages，再让模型**生成**回答。Day 1 的结论在这里又用上了：模型只知道 messages 里有什么 |
| **切块（chunk）** | 一个文件动辄上千行，整个塞给模型太贵，所以按标题切成小段，每段一千字左右，并记下出处 |
| **BM25** | 一种给“问题”和“段落”打相关度分数的经典算法。问题里的词在这段里出现得越多、越稀有，分数就越高 |

**和 grep 的区别：**
- grep 只回答“哪一行包含这个词”，结果只有包含和不包含，不分先后。
- BM25 会给每一段打分，然后**排序**。

---

## 今天的文件

| 文件 | 状态 | 作用 |
|---|---|---|
| [src/retrieval.py](../src/retrieval.py) | **2 个 TODO** | 切块、分词、BM25 打分和检索 |
| [src/toolbox.py](../src/toolbox.py) | **你来加一个工具** | 把检索包装成 `search_docs` 工具 |
| [src/assistant.py](../src/assistant.py) | **你来改提示词** | 要求回答里标注出处 |

---

## A. 先读，再预测（第一档）　约 30 分钟

读 [src/retrieval.py](../src/retrieval.py)，重点看 `split_into_chunks()` 和 `tokenize()`。不用每一行都懂，看懂它们**输入什么、输出什么**就够了。

然后回答 3 个预测：

1. `tokenize("ReAct 智能体")` 会输出什么？（看 docstring 里的例子）
2. 为什么中文要按“相邻两个字”切，而不是一个字一个字地切？如果一个字一个字地切，搜“范式”会匹配到哪些不相关的内容？
3. 搜一个教程里**完全没有**的东西，比如“怎么用 Rust 写 Agent”，BM25 会返回空结果，还是照样返回 5 段？

---

## B. 填空（第二档）　约 30 分钟

完成 [src/retrieval.py](../src/retrieval.py) 里 `search()` 的 2 个 TODO，一共约 4 行。

**验收：**

```bash
python src/retrieval.py "Plan-and-Solve 的工作原理"
```

排在前两名的应该是第四章 4.3.1 节。

---

## C. 自己写一个工具（第三档）　约 60 分钟

**1. 在 [src/toolbox.py](../src/toolbox.py) 里加一个 `search_docs` 工具**

- 照着 `grep` 的写法，用 `@tool(...)` 登记
- 参数：`query`（必填，用自然语言描述要找的内容）、`top_k`（选填，默认 5）
- 函数里调用 `retrieval.py` 的 `search(query, top_k)`，把结果拼成一段文字返回
- **每段都要带上出处**：文件路径、小节标题、行号
- 文件开头要导入：`from retrieval import search`
- 工具说明里写清楚它和 grep 的分工：
  - search_docs 适合“X 是什么”“X 和 Y 有什么区别”这类概念性问题
  - grep 适合“某个词出现在哪些地方”

**2. 改 [src/assistant.py](../src/assistant.py) 的 `SYSTEM_PROMPT`**

- 告诉模型优先用 `search_docs`
- 要求回答里的每个要点后面都标注出处，格式：`[来源: 文件路径#小节标题]`

**验收：**

```bash
python src/assistant.py "Reflection 和 ReAct 有什么区别？"
```

回答里的每个要点都带 `[来源: ...]`，而且来源是对的。

---

## D. 破坏实验　约 30 分钟

1. **问教程里没有的东西：** `python src/assistant.py "教程里怎么用 Rust 写 Agent？"`
   - 检索照样会返回几段不相关的内容，Agent 会不会被误导，硬编一个答案？
2. **同义词搜不到：** `python src/retrieval.py "ReAct 的局限性"`
   - 排第一的是哪一章？为什么？
   - 提示：BM25 只认字面上的词，不懂意思
3. **切块大小：** 把 `MAX_CHARS` 分别改成 `300` 和 `3000`，再跑一遍 B 的验收
   - 排名和每段的内容有什么变化？
4. **成本：** 用 search_docs 回答一道题，花的 token 比只用 grep 多还是少？为什么？

每个实验做完都要**改回原样**。

---

## E. 思考题　写进 NOTES.md 的 Day 4

- “固定 RAG”是每次都先检索、再回答；今天做的是“Agentic RAG”，让 Agent 自己决定要不要检索、检索什么。各有什么好处？
- 什么时候用 grep，什么时候用 search_docs？
- 为什么要求回答标注出处？对用户和对你（开发者）分别有什么用？
- BM25 搜不到同义词，有什么办法解决？（提示：embedding 向量检索）

---

## 完成后

告诉我 “Day 4 写完了”，我帮你跑验收，然后提交：

```
Day 4: BM25 检索与 search_docs 工具
```
