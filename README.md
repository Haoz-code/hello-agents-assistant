# Hello-Agents 学习助手

一周时间，不用任何 Agent 框架，从零手写一个完整的 Agent，用来巩固 [Hello-Agents](https://github.com/datawhalechina/hello-agents) 教程里学到的概念。

- 模型：DeepSeek（OpenAI 兼容接口）
- 计划与进度：[PLAN.md](PLAN.md)
- 学习笔记：[NOTES.md](NOTES.md)
- Python 语法速查：[PYTHON_CHEATSHEET.md](PYTHON_CHEATSHEET.md)

## 运行

```bash
python3 -m venv ~/.venvs/hello-agents && source ~/.venvs/hello-agents/bin/activate
pip install -r requirements.txt
cp .env.example .env   # 然后填入你的 DeepSeek API key
```

然后：

```bash
python src/app.py "ReAct 有哪些局限性？"              # ReAct：走一步看一步
python src/app.py --plan "把第 4 章出成 5 道测验题，存成笔记 第四章测验.md"   # 先规划再执行
python src/app.py --reflect "Reflection 和 ReAct 有什么区别？"              # 答完先检查再改
python src/eval.py                                    # 用 10 道固定的题评测
```

## 架构

```mermaid
flowchart TD
    U["用户在命令行提问"] --> APP["app.py 总入口"]

    APP -->|默认| RA
    APP -->|--plan| PL["planner.py<br/>Plan-and-Solve<br/>先列计划，每一步调用一次 run_agent"]
    APP -->|--reflect| RF["reflection.py<br/>Reflection<br/>答完检查出处，有问题带着 messages 再改"]
    PL --> RA
    RF --> RA

    subgraph CORE["assistant.py：核心循环 run_agent，最多 10 步"]
        RA["① 管理上下文<br/>② 发请求<br/>③ 有 tool_calls 就执行工具，结果追加进 messages<br/>④ 没有 tool_calls 就是最终答案"]
    end

    RA <-->|"messages + 工具说明书<br/>⇄ tool_calls 或答案"| LLM["llm.py<br/>chat() → DeepSeek"]
    RA -->|"run_tool(名字, 参数)"| TB["toolbox.py 工具箱<br/>search_docs · grep · list_dir · read_file<br/>write_note · remember"]

    MEMPY["memory.py<br/>短期：清理旧工具结果、压缩摘要<br/>长期：读写 memory.json"] -.->|"每一步之前整理 messages"| RA
    MEMPY -.->|"启动时把长期记忆放进 system prompt"| RA

    TB --> RET["retrieval.py<br/>按标题切块 + BM25 检索"]
    RET --> DOCS[("教程 docs")]
    TB --> DOCS
    TB --> NOTES[("notes/ 笔记")]
    TB --> MEMJSON[("memory.json")]
    MEMPY --> MEMJSON
```

三种范式里真正干活的都是同一个 `run_agent`。Plan-and-Solve 在它**前面**加了规划，Reflection 在它**后面**加了检查。

## 一次请求的完整流程（ReAct）

1. `app.py` 读到问题，调用 `run_agent(问题)`
2. 准备 messages：`[system, user]`。system 由基础提示词和 `memory.json` 里的长期记忆拼成
3. 循环，最多 10 步。每一步：
   1. **管理上下文**：把较早的工具结果换成一句占位说明（保留最近 6 条）；如果上一步输入超过 8000 tokens，就把早期对话压缩成摘要
   2. **发请求**：`chat(messages, tools=工具说明书)`
   3. **没有 tool_calls**：这就是最终答案，追加进 messages 后返回
   4. **有 tool_calls**：先追加 assistant 消息（里面带着 tool_calls），再逐个执行工具，每个结果追加成一条 `role: tool` 消息，用 `tool_call_id` 和调用对上
4. 到了第 10 步还没答完：这一步不再给工具，要求模型直接给出最终答案

## 模块说明

| 文件 | 干什么 | 哪天写的 |
|---|---|---|
| `src/llm.py` | 全项目唯一和模型打交道的地方：`chat()`、`chat_json()` | Day 1，Day 6 加 `chat_json` |
| `src/main.py` | 最简单的多轮对话，保留作对比 | Day 1 |
| `src/agent.py` + `src/tools.py` | 手写 ReAct：靠正则解析 `Action:`，保留作对比 | Day 2 |
| `src/assistant.py` | 主 Agent，核心循环 `run_agent`，原生 tool calling | Day 3，Day 5 加记忆 |
| `src/toolbox.py` | 工具箱：`@tool` 装饰器登记工具、自动生成说明书 | Day 3，Day 4、5 加工具 |
| `src/retrieval.py` | 按标题切块，BM25 检索，返回带出处的段落 | Day 4 |
| `src/memory.py` | 短期记忆（清理工具结果、压缩摘要）和长期记忆（`memory.json`） | Day 5 |
| `src/planner.py` | Plan-and-Solve：`make_plan` → `execute_plan` | Day 6 |
| `src/reflection.py` | Reflection：代码查出处是否存在，模型对照原文评审 | Day 6 |
| `src/app.py` | 总入口，用 `--plan` / `--reflect` 选范式 | Day 6 |
| `src/eval.py` | 评测：10 道题，算答对率、引用正确率、平均步数、平均 tokens | Day 7 |
| `evals/questions.json` | 评测题目、关键词、标准出处 | Day 7 |
