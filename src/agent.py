"""Day 2：手写 ReAct Agent。

用法：
  python src/agent.py "第四章讲了哪些智能体范式？"
  加 --debug 打印每一步完整的请求和响应（会很长）
"""
import argparse
import re

from llm import chat
from tools import TOOLS

MAX_STEPS = 10

SYSTEM_PROMPT = """你是一个帮助用户学习 Hello-Agents 教程的助手。
教程文档都在一个目录里。你看不到它们，只能通过下面的工具去查，不要凭记忆回答。

可用工具：
- list_dir[路径]：列出目录内容。根目录写 list_dir[]，子目录写 list_dir[chapter4]
- read_file[路径] 或 read_file[路径, 起始行号]：读取文件，每次最多 60 行，带行号
- grep[关键词]：在所有文档里搜索关键词，返回 文件:行号: 内容

每次回复严格使用下面的格式，只做一步：
Thought: 你现在的思考
Action: 工具名[参数]

拿到足够的信息后，改用下面的格式结束：
Thought: 你现在的思考
Final Answer: 给用户的最终答案，并注明信息来自哪个文件

注意：每次只写一个 Action，写完立刻停下，等待 Observation。绝对不要自己编造 Observation。"""

# 从模型的回复里找出 “Action: 工具名[参数]”
# 第 1 组 (\w+) 是工具名，第 2 组 (.*?) 是方括号里的参数
ACTION_RE = re.compile(r"Action:\s*(\w+)\[(.*?)\]")


def run_agent(question, debug=False):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    for step in range(1, MAX_STEPS + 1):
        # stop：模型一写出 "Observation:" 就立刻停下，防止它自己编造工具结果
        response = chat(messages, debug=debug, stop=["Observation:"])
        text = response.choices[0].message.content.strip()
        print(f"\n────── 第 {step} 步 ──────\n{text}")


        # TODO 1：如果 text 里出现了 "Final Answer:"，说明模型已经给出最终答案，
        #         把 "Final Answer:" 后面的内容取出来，return 回去。
        # 提示：text.split("Final Answer:", 1) 会把字符串切成两半，返回一个 list，答案在第 [1] 个。
        #       记得用 .strip() 去掉首尾空白。一共 2 行。
        if "Final Answer:" in text:
            final_answer = text.split("Final Answer:", 1)[1].strip()
            return final_answer

        # TODO 2：用上面定义的 ACTION_RE 在 text 里搜索 Action，结果存进 match。
        # 提示：正则对象有一个 .search(字符串) 方法，找不到时返回 None。一共 1 行。
        match = ACTION_RE.search(text)
        if match is None:
            observation = "格式错误：没有找到 Action。请严格按照 Thought / Action 的格式回复。"
        else:
            # TODO 3：从 match 里取出工具名和参数。
            # 提示：match.group(1) 是工具名，match.group(2) 是方括号里的参数。一共 1 行。
            tool_name, arg = match.group(1), match.group(2) #group是正则匹配的结果，group(1)是第一个括号里的内容，group(2)是第二个括号里的内容
            if tool_name in TOOLS:
                # TODO 4：真正执行工具！在 TOOLS 字典里按工具名找到函数，把 arg 传进去调用，
                #         把返回的字符串存进 observation。
                # 提示：TOOLS["grep"] 拿到的就是 grep 这个函数本身，后面加 (参数) 就是调用它。一共 1 行。
                observation = TOOLS[tool_name](arg)
            else:
                observation = f"错误：没有名为 {tool_name} 的工具。可用工具：{', '.join(TOOLS)}"

        preview = observation if len(observation) <= 300 else observation[:300] + " …（省略）" #preview是观察结果的预览，如果长度超过300就截取前300个字符并加上省略号
        print(f"Observation: {preview}")

        # TODO 5：把这一步的结果记进 messages，下一轮模型才“看得见”。需要追加两条：
        #   ① 模型刚才说的话 text，role 是什么？（和 Day 1 一样）
        #   ② 工具的结果。格式写成 f"Observation: {observation}"，role 用 "user"
        #      （为什么是 user？思考题里会问）
        # 一共 2 行。
        messages.append({"role": "assistant", "content": text})
        messages.append({"role": "user", "content": f"Observation: {observation}"})

    return f"走了 {MAX_STEPS} 步还没得出答案，停止。"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", help="要问 Agent 的问题")
    parser.add_argument("--debug", action="store_true", help="打印完整的请求和响应")
    args = parser.parse_args()

    answer = run_agent(args.question, debug=args.debug)
    print(f"\n══════ 最终答案 ══════\n{answer}")
