<div align="center">

# Hello-Agents 学习助手

**学完教程、却不知道自己会什么的时候，用 7 天从零手写一个 Agent**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![DeepSeek](https://img.shields.io/badge/%E6%A8%A1%E5%9E%8B-DeepSeek-4D6BFE)
![No framework](https://img.shields.io/badge/Agent%20%E6%A1%86%E6%9E%B6-%E4%B8%8D%E7%94%A8-0f172a)
![7 days](https://img.shields.io/badge/%E5%AD%A6%E4%B9%A0%E8%AE%B0%E5%BD%95-7%20%E5%A4%A9-f97316)

<img src="assets/journey.svg" alt="7 天学习路线" width="100%"/>

</div>

## 写在前面

学完 Datawhale 的 [Hello-Agents](https://github.com/datawhalechina/hello-agents) 教程以后，我其实挺迷茫的：

- 教程每一章都能看懂，可是合上书，让我自己写一个 Agent，不知道从哪下手
- AI 写代码越来越快，我常常怀疑：自己一行一行地学，还有没有意义

所以我给自己定了一个很小的目标：**一周，不用任何框架，亲手写一个真正能用的 Agent。** 每天只做一件事。每一步先猜结果，再动手写，最后故意把它弄坏，看看会发生什么。中间也停过好几天，看提交日期就知道。

这个仓库就是那一周的完整记录：代码、每天的任务卡、我自己写的笔记、踩过的坑，还有最后用数字给它打的分。

它不是一个多厉害的项目。如果你也正处在"学了很多，却说不清自己会什么"的阶段，希望它能让你相信：**从一个最小的循环开始，一天往前走一点，是能走出来的。**

> 关于 AI：学习过程中，我用 Claude Code 当老师。它负责出每天的任务卡和带 TODO 的代码骨架，我负责预测、填空、跑实验、写笔记。AI 没有让学习变得没意义，反而让我能更快地碰到真正的问题。

## 它能做什么

一个帮你学 Hello-Agents 教程本身的命令行 Agent：

- **回答教程里的问题，每个要点都注明出处**（哪个文件、哪个小节）
- 自己决定怎么查：按相关度检索、搜关键词、翻目录、读原文
- **记得你**：学到哪了、哪些概念还没掌握，下次启动还记得
- 能做多步任务，比如"把第 4 章出成 5 道测验题，存成笔记"
- 三种工作方式：**ReAct**（走一步看一步）、**Plan-and-Solve**（先列计划）、**Reflection**（答完先检查再改）

真实的一次运行（节选）：

```text
$ python src/app.py "ELIZA 是谁在哪一年发布的？"

────── 第 1 步 ──────
调用工具：search_docs({"query": "ELIZA 发布 年份", "top_k": 5})
工具结果：[1] 来源：chapter2/第二章 智能体发展史.md#… > 2.2.1 ELIZA 的设计思想
          第 123-132 行，相关度 12.11 …
调用工具：grep({"keyword": "ELIZA"})

────── 第 2 步 ──────
══════ 最终答案 ══════
ELIZA 由麻省理工学院的计算机科学家约瑟夫·魏泽鲍姆（Joseph Weizenbaum）于 1966 年发布……
[来源：chapter2/第二章 智能体发展史.md#2.2.1 ELIZA 的设计思想]
```

## 7 天学习路线

| Day | 主题 | 我写了什么 | 一句话收获 | 任务卡 |
|---|---|---|---|---|
| 1 | 地基 | 封装 `chat()`，命令行多轮对话 | 模型的全部认知，就是这次发给它的 messages | [day1](tasks/day1.md) |
| 2 | 手写 ReAct | 用正则解析 `Action:`，自己执行工具 | 模型只负责"说"，真正执行工具的是我的代码 | [day2](tasks/day2.md) |
| 3 | 原生工具调用 | `@tool` 装饰器自动生成工具说明书 | 原生 tool calling 带来的是可靠，不是省钱 | [day3](tasks/day3.md) |
| 4 | 检索 RAG | 按标题切块，BM25 检索，带出处返回 | 检索解决"去哪找"，不保证找得对、引用得对 | [day4](tasks/day4.md) |
| 5 | 记忆 | 清理旧工具结果、压缩摘要、长期记忆 | 上下文工程：决定每一步让模型看到什么 | [day5](tasks/day5.md) |
| 6 | 规划与反思 | Plan-and-Solve、两层检查的 Reflection | 能用代码检查的，就不要交给模型 | [day6](tasks/day6.md) |
| 7 | 评测 | 10 道固定的题，四项指标 | 改得好不好，要靠固定的题和数字来判断 | [day7](tasks/day7.md) |

每天的详细笔记、实验数据和当时想错的地方，都在 [NOTES.md](NOTES.md)。

## 架构

<img src="assets/architecture.svg" alt="架构图" width="100%"/>

三种范式里真正干活的都是同一个 `run_agent`。Plan-and-Solve 在它**前面**加了规划，Reflection 在它**后面**加了检查。

### 一次请求的完整流程（ReAct）

1. `app.py` 读到问题，调用 `run_agent(问题)`
2. 准备 messages：`[system, user]`。system 由基础提示词和 `memory.json` 里的长期记忆拼成
3. 循环，最多 10 步。每一步：
   1. **管理上下文**：把较早的工具结果换成一句占位说明（保留最近 6 条）；如果上一步输入超过 8000 tokens，就把早期对话压缩成摘要
   2. **发请求**：`chat(messages, tools=工具说明书)`
   3. **没有 tool_calls**：这就是最终答案，追加进 messages 后返回
   4. **有 tool_calls**：先追加 assistant 消息（里面带着 tool_calls），再逐个执行工具，每个结果追加成一条 `role: tool` 消息，用 `tool_call_id` 和调用对上。下一步把整份 messages 重新发给模型，它就"看到"了结果
4. 到了第 10 步还没答完：这一步不再给工具，要求模型直接给出最终答案

**出处是怎么来的：** 切块时每一段都记下了文件和小节 → `search_docs` 把出处和原文一起返回 → 系统提示词要求标注出处 → 模型从工具结果里照抄。Reflection 和评测再用代码检查这些出处是否真的存在。

## 评测结果

10 道固定的题，覆盖 8 个章节，题型包括问概念、问在哪里、跨章节、问细节，还有一道"教程里没有"的题，用来看它会不会编。判分全部用代码完成，不请模型当裁判。

| | ReAct ① | ReAct ② | Reflection ① | Reflection ② |
|---|---|---|---|---|
| 答对率 | 100% | 100% | 100% | 100% |
| 引用正确率 | 70% | 60% | **90%** | **80%** |
| 平均步数 | 4.9 | 3.6 | 5.4 | 9.2 |
| 平均输入 tokens | 2.0 万 | 1.3 万 | 3.1 万 | 6.0 万 |

Reflection 把引用正确率从平均 65% 提到 85%，代价是 tokens 多花约 2.7 倍，而且波动很大。题目在 [evals/questions.json](evals/questions.json)，每次运行的结果在 [evals/runs/](evals/runs/)。

## 这一周最意外的几件事

- **计划写不好，比没有计划更差。** 第一版规划让 Agent "通读全文"再"核对"，结果跑了 30 步、29 万 tokens，最后笔记也没存上。去掉核对步骤、把保存单独作为最后一步，之后 3 次都成功了
- **问一句，它就以为你学到那了。** 问了一道第六章的题，Agent 调用 `remember` 把学习进度改成了第六章，最后只回了一句"已记下你的进度"，问题本身没回答。改了提示词后，单独跑 5 次，一次也没再乱记
- **出处是"抄"出来的。** 模型从工具结果里照抄时，出处就对；凭印象写时，就会编出不存在的小节标题
- **上下文删得太狠，模型会回头重读。** 只保留最近 3 条工具结果时，模型要引用原文，只能把刚读过的文件再读一遍；改成 6 条后，重读从 10 次降到 5 次。代价是简单的题也变贵了，本质是用 tokens 换稳定
- **评审员没有证据，只能抓常识错误。** 不给原文时，Reflection 的评审员分不清哪句是编的、哪句是真的，漏掉的内容也一次都没发现；给了原文，这些都抓得到
- **花钱最多的，不一定是对的。** Reflection 在同一道题上，一次用了 3.2 万 tokens，另一次用了 13.8 万。花得多的那次改了两轮，最后出处还是错的

## 如果你也想这样学

每天的流程都一样：

1. **先预测**：动手之前，先猜代码会怎么跑、结果是什么
2. **填空**：难度分四档，从"预测再运行"到"填空""改功能"，最后"自己写"
3. **跑通**：满足当天的验收标准
4. **破坏实验**：故意弄坏一处（比如不传历史、删掉一段提示词），看 Agent 怎么反应
5. **写笔记**：用自己的话回答思考题，记进 [NOTES.md](NOTES.md)

Python 不熟也没关系：我把一周里用到的语法和踩过的报错整理成了 [PYTHON_CHEATSHEET.md](PYTHON_CHEATSHEET.md)。

完整的计划在 [PLAN.md](PLAN.md)。

## 快速开始

```bash
git clone https://github.com/Haoz-code/hello-agents-assistant.git
cd hello-agents-assistant

# 1. 环境
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. 知识库：把教程克隆到 data/hello-agents/
git clone https://github.com/datawhalechina/hello-agents.git data/hello-agents

# 3. 填入你的 DeepSeek API key
cp .env.example .env
```

然后：

```bash
python src/app.py "ReAct 有哪些局限性？"                                     # ReAct
python src/app.py --plan "把第 4 章出成 5 道测验题，存成笔记 第四章测验.md"     # Plan-and-Solve
python src/app.py --reflect "Reflection 和 ReAct 有什么区别？"                 # Reflection
python src/eval.py                                                          # 评测
```

## 项目结构

```text
├── src/
│   ├── llm.py          Day 1   全项目唯一和模型打交道的地方：chat()、chat_json()
│   ├── main.py         Day 1   最简单的多轮对话（保留作对比）
│   ├── agent.py        Day 2   手写 ReAct，正则解析 Action（保留作对比）
│   ├── tools.py        Day 2   手写版的工具（保留作对比）
│   ├── assistant.py    Day 3   主 Agent：核心循环 run_agent
│   ├── toolbox.py      Day 3   工具箱：@tool 登记工具，自动生成说明书
│   ├── retrieval.py    Day 4   按标题切块 + BM25 检索
│   ├── memory.py       Day 5   短期记忆（清理、压缩）和长期记忆（memory.json）
│   ├── planner.py      Day 6   Plan-and-Solve
│   ├── reflection.py   Day 6   Reflection：代码查出处 + 模型对照原文评审
│   ├── app.py          Day 6   总入口：--plan / --reflect
│   └── eval.py         Day 7   评测
├── evals/              Day 7   评测题目和每次的结果
├── tasks/                      每天的任务卡
├── notes/                      Agent 自己写的笔记（比如第四章测验题）
├── NOTES.md                    我的学习笔记
├── PLAN.md                     一周计划和进度
└── PYTHON_CHEATSHEET.md        Python 语法速查
```

## 致谢

- [Datawhale Hello-Agents](https://github.com/datawhalechina/hello-agents)：这个项目学的、查的都是这本教程
- [DeepSeek](https://www.deepseek.com/)：提供模型
- [Claude Code](https://claude.com/claude-code)：这一周的老师

## 许可证

本仓库的代码和笔记以 [MIT 许可证](LICENSE) 开源。用作知识库的教程内容版权归 [Datawhale Hello-Agents](https://github.com/datawhalechina/hello-agents) 所有，本仓库不包含教程原文。
