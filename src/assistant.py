"""Day 3：用原生 tool calling 实现的 Agent。从今天起，这就是项目的主 Agent。

用法：
  python src/assistant.py "第四章讲了哪些智能体范式？"
  加 --debug 打印每一步完整的请求和响应（会很长）
"""
import argparse
import json

from llm import chat
from toolbox import TOOL_SCHEMAS, TOOLS

MAX_STEPS = 10

# 和 Day 2 比：提示词里不再需要介绍工具、规定输出格式了。
# 工具说明书通过 tools 参数单独发送，输出格式由 API 保证。
SYSTEM_PROMPT = """你是一个帮助用户学习 Hello-Agents 教程的助手。
教程文档在一个目录里，你看不到它们，只能用工具去查，不要凭记忆回答。
回答时注明信息来自哪个文件。优先使用 search_docs 工具搜索关键词，返回最相关的 top_k 段内容。
要求每一个要点后面标注出处：[来源：文件路径#小节标题]"""


def run_tool(name, args_json): #是
    """执行一个工具，无论成功还是出错，都返回一段文字。"""
    if name not in TOOLS:
        return f"错误：没有名为 {name} 的工具。可用工具：{', '.join(TOOLS)}"
    try:
        args = json.loads(args_json or "{}")
        return str(TOOLS[name](**args))
    except Exception as e:
        # 出错不崩溃：把错误变成文字交给模型，让它自己换个办法
        return f"工具执行出错（{type(e).__name__}）：{e}"


def run_agent(question, debug=False):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]

    for step in range(1, MAX_STEPS + 1):

        if step == MAX_STEPS:
            print(f"\n────── 第 {step} 步 ──────\n这是最后一步了，模型必须给出最终答案。")
            messages.append({"role": "user", "content": "请直接给出最终答案，不要再调用工具了。"})
            response = chat(messages, debug=debug)  # 让模型自己停下，别再调用工具了
        else:
            print(f"\n────── 第 {step} 步 ──────")
            response = chat(messages, debug=debug, tools=TOOL_SCHEMAS)  # 让模型调用工具
            
        message = response.choices[0].message
        
        if message.content:
            print(f"模型说：{message.content.strip()[:200]}") #这是打印模型的回答，最多 200 个字符

        # TODO 1：如果这一轮模型没有要调用任何工具，说明它已经给出最终答案，把回复文字 return 回去。
        # 提示：message.tool_calls 在不调用工具时是 None。回复文字在 message.content。
        #       和 Day 2 比一比：以前要找 "Final Answer:" 字符串，现在看什么？一共 2 行。
        if not message.tool_calls:          # None 和 [] 都算“没有工具调用”
            return message.content or "（模型没有给出文字回答）"

        # TODO 2：把模型这条消息（里面带着 tool_calls）原样追加进 messages。
        # 提示：message 是一个对象，要先转成 dict：message.model_dump(exclude_none=True)
        #       exclude_none=True 的意思是去掉值为 None 的字段。一共 1 行。
        #       思考：为什么这一条必须放在工具结果前面？（破坏实验 1 会揭晓）
        messages.append(message.model_dump(exclude_none=True))

        for call in message.tool_calls:
            # TODO 3：从 call 里取出工具名和参数。
            # 提示：用 --debug 跑一次，在响应的 tool_calls 里找到它们的位置。
            #       工具名在 call.function 下面的某个字段，参数也在 call.function 下面，是一个 JSON 字符串。
            #       一共 2 行。
            name = call.function.name
            args_json = call.function.arguments
            print(f"调用工具：{name}({args_json})")

            result = run_tool(name, args_json)
            preview = result if len(result) <= 300 else result[:300] + " …（省略）"
            print(f"工具结果：{preview}")

            # TODO 4：把工具结果追加进 messages。和 Day 2 不同，这次有专门的格式：
            #   role 是 "tool"；
            #   多一个字段 "tool_call_id"，值是 call.id，告诉模型“这是哪一次调用的结果”；
            #   content 是 result。
            # 一共 1 行。
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    return f"走了 {MAX_STEPS} 步还没得出答案，停止。"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question", help="要问 Agent 的问题")
    parser.add_argument("--debug", action="store_true", help="打印完整的请求和响应")
    args = parser.parse_args()

    answer = run_agent(args.question, debug=args.debug)
    print(f"\n══════ 最终答案 ══════\n{answer}")
