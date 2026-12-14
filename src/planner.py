"""Day 6：Plan-and-Solve：先列计划，再逐步执行。

第四章 4.3.1 的两个公式，就是下面两个函数：
    P   = plan(q)                     → make_plan(task)           q 是原始任务，P 是计划
    s_i = solve(q, P, s_1 … s_i-1)    → execute_plan(task, steps)  每一步都看得到：任务、完整计划、前面各步的结果

每一步内部，仍然是 Day 3 的工具循环 run_agent()。
所以 Plan-and-Solve 没有替代 ReAct，而是套在它外面的一层。
"""
from assistant import run_agent
from llm import chat_json

PLAN_PROMPT = """你负责把用户的任务拆成一份步骤清单，之后会有一个助手按清单逐步执行。

助手的能力和限制：
- 能检索和阅读 Hello-Agents 教程，能把内容保存成 markdown 笔记
- 每一步最多用 8 次工具，读文件一次只能看 60 行（一章有 1000 多行，所以不要安排“通读全文”，要写明重点查哪几个主题）
- 后面的步骤能看到前面步骤的完整结果

要求：
- 2 到 4 步，每一步是一句具体、能独立执行的话，写清楚要产出什么
- 不要安排“核对”“检查”“润色”这类步骤
- 任务要求保存文件时，把保存单独作为最后一步，写明文件名
只输出 JSON，不要有其他文字，格式：{"steps": ["第一步做什么", "第二步做什么"]}"""

STEP_PROMPT = """【总任务】
{task}

【完整计划】
{plan}

【前面步骤的结果】
{done}

【你现在要做的】
只做第 {i} 步：{step}

要求：
- 只做这一步，不要提前做后面的步骤
- 前面步骤的结果已经查证过，直接拿来用，不要重新查一遍
- 这一步如果是保存文件，就立刻调用 write_note 保存
- 直接输出这一步的完整结果，后面的步骤要用；这不是用户在跟你聊天，不要用 remember"""


def make_plan(task):
    """规划：让模型把任务拆成步骤。返回一个列表，比如 ["阅读第四章", "出 5 道题", "存成笔记"]。"""
    # TODO 1：让模型出计划。
    # 提示：① 准备 messages，两条：system 放 PLAN_PROMPT，user 放 task（和 Day 1 一样）
    #       ② chat_json(messages) 会返回一个 dict：{"steps": ["…", "…"]}。我们只要里面的列表
    #       一共约 5 行。写好后把下面这行 raise 删掉。
    messages = []
    messages.append({"role": "system", "content": PLAN_PROMPT})
    messages.append({"role": "user", "content": task})
    result = chat_json(messages)
    return result["steps"]



def execute_plan(task, steps):
    """执行：按顺序做每一步，把结果传给下一步。返回最后一步的结果。"""
    plan = "\n".join(f"{i}. {s}" for i, s in enumerate(steps, start=1))
    results = []

    for i, step in enumerate(steps, start=1):
        print(f"\n▶▶▶ 第 {i}/{len(steps)} 步：{step}")
        # 把前面各步的结果拼成一段文字；第一步时 results 是空的，就用 or 后面那句
        done = "\n\n".join(results) or "（这是第一步，还没有结果）"
        # .format：把 STEP_PROMPT 里的 {task}、{plan} 等位置换成真正的内容
        prompt = STEP_PROMPT.format(task=task, plan=plan, done=done, i=i, step=step)

        # TODO 2：执行这一步，并且把结果留给后面的步骤。
        # 提示：① 用 run_agent(prompt) 执行，结果存进 result。不传 messages，每一步都是一段全新的对话
        #       ② 把 f"第 {i} 步的结果：\n{result}" 追加进 results（想一想：不追加会怎样？）
        #       一共 2 行。写好后把下面这行 raise 删掉。
        result = run_agent(prompt)
        results.append(f"第 {i} 步的结果：\n{result}")
        print(f"\n◀◀◀ 第 {i} 步完成：{result[:200]}")

    return result


def plan_and_solve(task):
    steps = make_plan(task)
    print("\n【计划】")
    for i, step in enumerate(steps, start=1):
        print(f"  {i}. {step}")
    return execute_plan(task, steps)


if __name__ == "__main__":
    # 只出计划，不执行。用来单独测试 TODO 1，很便宜
    for i, step in enumerate(make_plan("把第 4 章出成 5 道测验题，附答案和出处，存成笔记 第四章测验.md"), start=1):
        print(f"{i}. {step}")
