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

架构图和模块说明会在 Day 7 补上。
