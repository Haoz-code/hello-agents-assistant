# 一周 Agent 项目计划：Hello-Agents 学习助手

## 项目是什么

做一个命令行 Agent，让它帮你学 Hello-Agents 教程本身：

- 回答你关于教程内容的问题，并**注明出自哪一章、哪个文件**
- 能自己翻目录、读文件、搜索关键词
- 记得你学到哪了、哪些概念还没掌握
- 能完成多步任务，比如“把第 4 章出成 5 道测验题，写进笔记文件”

选这个项目，是因为它把 Agent 的模块都用上了：LLM 调用、工具、ReAct 循环、RAG、记忆、规划、反思、评测。用的又是你学过的教程，等于边做边复习。

**规则：不用任何 Agent 框架**，只用 Python + LLM 的 SDK。框架放到第二周再碰。

---

## 准备（Day 0，约 30 分钟）

**模型：DeepSeek**
- 接口兼容 OpenAI，直接用 `openai` 这个 Python SDK，把 `base_url` 指向 `https://api.deepseek.com`
- 默认模型 `deepseek-flash`（便宜、快），需要更强推理时换成 `deepseek-v4-pro`
- 模型名和地址写在 `.env` 里，换模型不用改代码

**步骤**
- [x] Python 3.13（本机已装）
- [x] 建虚拟环境并安装依赖。项目所在磁盘不支持符号链接，所以虚拟环境放在 `~/.venvs/hello-agents`：
  ```bash
  python3 -m venv ~/.venvs/hello-agents && source ~/.venvs/hello-agents/bin/activate && pip install -r requirements.txt
  ```
  以后每次开新终端，先运行 `source ~/.venvs/hello-agents/bin/activate`
- [ ] 复制 `.env.example` 为 `.env`，填入 DeepSeek API key（`.env` 已加入 `.gitignore`，不会上传到 GitHub）
- [x] 把 hello-agents 仓库克隆到 `data/hello-agents/`，当作知识库（这个目录不提交）
- [x] GitHub 同步：私有仓库 https://github.com/Haoz-code/hello-agents-assistant ，每完成一天提交一次 `Day N: …`
- [ ] 建好下面的目录结构

```
Agent Learning/
├── PLAN.md          ← 本文件，每天打勾
├── NOTES.md         ← 你自己的话写的笔记
├── data/hello-agents/
└── src/
    ├── llm.py        Day 1
    ├── tools.py      Day 2–3
    ├── agent.py      Day 2–6（核心循环）
    ├── retrieval.py  Day 4
    ├── memory.py     Day 5
    ├── main.py       命令行入口
    └── eval.py       Day 7
```

---

## 每天的固定流程（约 2–3 小时）

1. 读任务卡（我出）
2. 写代码，难度按档位来：
   - 第一档：预测再运行
   - 第二档：填空
   - 第三档：改功能
   - 第四档：自己写
3. 跑通，满足验收标准
4. **破坏实验**：故意弄坏一处，观察 Agent 的反应
5. 回答思考题，在 `NOTES.md` 写 3–5 行

**每天都要做：** 把每一轮发给模型的完整 `messages` 打印出来（加一个 `--debug` 开关）。

---

## Day 1　地基：和模型对话　　档位：一 → 二

**做什么**
- `llm.py`：封装一个 `chat(messages) -> response` 函数
- `main.py`：命令行多轮对话，每轮把历史消息追加进去

**验收**
- 能连续聊 3 轮，模型知道前面说过什么
- `--debug` 能打印完整的请求和响应 JSON

**破坏实验**
- 每轮只发当前这一句、不带历史，看模型还记不记得

**思考题**
- 模型的“记忆”存在哪里？
- token 数为什么一轮比一轮多？
- system prompt 和 user 消息有什么区别？

---

## Day 2　手写 ReAct：让它会用工具　　档位：二

**做什么**
- `tools.py` 写三个普通 Python 函数：
  - `list_dir(path)`
  - `read_file(path)`
  - `grep(keyword)`
- 用 **提示词** 规定输出格式：`Thought: … / Action: 工具名[参数] / Final Answer: …`
- `agent.py`：用正则解析 Action → 调用函数 → 把结果作为 `Observation:` 放回 → 循环
- 设置最大步数，比如 8

**验收**
- 问“教程第 4 章讲了哪些范式？”，它能自己找到文件、读完、回答

**破坏实验**
- 去掉最大步数限制
- 让工具返回一段错误信息
- 模型输出格式错了怎么办？

**思考题**
- “调用工具”这件事，到底是谁在调用？
- 为什么 Observation 必须放回 messages 里？

---

## Day 3　改成原生 Tool Calling + 工具注册　　档位：二 → 三

**做什么**
- 把 Day 2 的正则解析换成 API 原生的 tools / function calling
- 做一个简单的工具注册机制：一个装饰器或一个字典，能自动生成工具的 JSON schema
- 新增 `write_note(filename, content)`，只允许写进 `notes/` 目录
- 工具出错时，把异常信息作为工具结果返回给模型，程序不崩溃

**验收**
- Day 2 的问题照样能答对
- 能完成“读第 4 章，写一份 200 字摘要存成笔记”

**破坏实验**
- 把某个工具的 description 写得很含糊，看模型还会不会选对工具

**思考题**
- 原生 tool calling 比手写解析好在哪里？
- 工具描述写得好坏，为什么影响这么大？
- `write_note` 为什么要限制目录？

---

## Day 4　检索：让它更快找到对的内容（RAG）　　档位：三

**做什么**
- `retrieval.py`：
  - 把教程的 markdown 按标题或长度切块
  - 每块记下 来源文件 + 标题
- 先用 BM25（`rank_bm25` 库）做检索，不依赖 embedding API
  - 有余力再加一版 embedding 检索做对比
- 包装成工具 `search_docs(query)`，返回 top-k 片段和来源
- 要求回答必须附引用：`[来源: 文件名#标题]`

**验收**
- 问 5 个教程里的概念问题，回答都带正确的来源

**破坏实验**
- 切块切得很大或很小，回答质量怎么变？
- 问一个教程里根本没有的问题，它会不会编？

**思考题**
- “每次先检索再回答”和“让 Agent 自己决定要不要检索”有什么区别？
- 后者就是 Agentic RAG

---

## Day 5　记忆与上下文管理　　档位：三

**做什么**
- **短期记忆**
  - 历史超过 N 轮或 N 个 token 时，用 LLM 把早期对话压缩成摘要
  - 用摘要替换掉原来的早期对话
- **长期记忆**
  - `memory.json` 存你的学习状态：学过的章节、答错的概念、偏好
  - 提供两个工具：`remember(key, value)` 和 `recall(key)`
  - 每次启动时，把相关记忆注入 system prompt

**验收**
- 退出程序再进来，它记得你上次学到哪
- 长对话不会因为超出上下文而报错

**破坏实验**
- 摘要写得太短，后面会丢掉哪些信息？
- 什么都往长期记忆里存，会发生什么？

**思考题**
- 短期记忆和长期记忆分别存在哪？
- “上下文工程”到底在管理什么？

---

## Day 6　规划与反思　　档位：三 → 四

**做什么**
- **Plan-and-Solve**
  - 遇到复杂任务时，先让模型输出一份步骤清单
  - 再逐步执行，每一步都走 Day 3 的工具循环
  - 例子：“把第 4 章出成 5 道测验题，附答案和出处，存成笔记”
- **Reflection**
  - 回答生成后，用另一个提示词检查答案：
    - 每个结论都有引用吗？
    - 引用的内容真的支持这个结论吗？
  - 检查不过就修改，最多 2 轮

**验收**
- 测验任务能一次完成
- 反思环节至少拦下过一次有问题的回答（在 debug 输出里看得到）

**破坏实验**
- 计划中某一步失败了怎么办？
- 是重新规划，还是跳过这一步？

**思考题**
- ReAct、Plan-and-Solve、Reflection 的循环结构，分别长什么样？
- 画出来写进笔记

---

## Day 7　评测、收尾、复盘　　档位：四

**做什么**
- `eval.py`：写 10 道带标准答案和出处的问题，批量跑一遍
- 统计四项指标：
  - 答对率
  - 引用正确率
  - 平均步数
  - 平均 token 数
- 挑一个失败的用例，定位原因，修好它，再跑一遍对比
- 写 `README.md`：画架构图，说明每个模块干什么
- 在 `NOTES.md` 写一页复盘：
  - 一个 Agent 由哪些部分组成？
  - 每部分是你哪天写的？
  - 最容易出问题的是哪里？

**验收**
- 不看代码，能对着架构图把一次完整请求的流程讲清楚

---

## 第二周可选扩展

- 把 `search_docs` 做成一个 **MCP server**，接进 Claude Code 里用
- 用 **LangGraph** 把整个 Agent 重写一遍，对比框架帮你省了什么、藏了什么
- 多 Agent：拆成“出题 Agent”和“批改 Agent”，让它们协作

---

## 进度

| Day | 状态 | 日期 | 一句话收获 |
|---|---|---|---|
| 0 准备 | ✅ | 2026-12-03 | 环境、GitHub 私有仓库、DeepSeek 接通 |
| 1 地基 | ✅ | 2026-12-04 | 模型的全部认知就是这次发给它的 messages |
| 2 手写 ReAct | ✅ | 2026-12-04 | 模型只负责“说”，真正执行工具的是我的代码 |
| 3 原生工具调用 | ✅ | 2026-12-05 | 原生 tool calling 带来的是可靠，不是省钱 |
| 4 检索 RAG | ✅ | 2026-12-05 | 检索解决“去哪找”，不保证找得对、引用得对 |
| 5 记忆 | ✅ | 2026-12-08 | 上下文工程：决定每一步让模型看到什么，在 token 开销和信息之间取平衡 |
| 6 规划与反思 | ✅ | 2026-12-14 | Plan-and-Solve 在 ReAct 前面加规划，Reflection 在后面加检查；检查要靠证据，能用代码查的就用代码查 |
| 7 评测与复盘 | ☐ | | |
