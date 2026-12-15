"""项目的主 Agent（Day 3 起）。

Day 3：原生 tool calling
Day 4：search_docs 检索 + 标注出处
Day 5：记忆与上下文管理
  - 可以连续聊多轮，messages 在多个问题之间共享
  - 每一步之前清理旧的工具结果；历史太长时压缩成摘要
  - 启动时把 memory.json 里的长期记忆放进 system prompt

用法：
  python src/assistant.py                         交互模式，输入 exit 退出
  python src/assistant.py "问题1" "问题2" ...      把每个参数当作一轮提问，依次发送
  加 --debug 打印每一步完整的请求和响应（会很长）
"""
import argparse
import json

from llm import chat
from memory import COMPRESS_AT_TOKENS, clear_old_tool_results, compress_history, memory_as_text
from toolbox import TOOL_SCHEMAS, TOOLS

MAX_STEPS = 10
last_input_tokens = 0    # 上一次请求的输入 tokens。放在函数外面，换一个问题也不会清零

SYSTEM_PROMPT = """你是一个帮助用户学习 Hello-Agents 教程的助手。
教程文档在一个目录里，你看不到它们，只能用工具去查，不要凭记忆回答。
回答时注明信息来自哪个文件。优先使用 search_docs 工具搜索关键词，返回最相关的 top_k 段内容。
要求每一个要点后面标注出处：[来源：文件路径#小节标题]
用户明确告诉你学习进度、学习偏好，或者你发现用户对某个概念理解有误时，用 remember 记下来。
用户只是问了某一章的问题，不代表学到了那里，不要因此更新学习进度。
remember 只是顺手做的事：记完之后要继续完整回答用户的问题，不能只说“已记下”。"""


def build_system_prompt():
    """Day 5：基础提示词 + 长期记忆。每次启动时调用一次。"""
    return SYSTEM_PROMPT + memory_as_text()


def run_tool(name, args_json):
    """执行一个工具，无论成功还是出错，都返回一段文字。"""
    if name not in TOOLS:
        return f"错误：没有名为 {name} 的工具。可用工具：{', '.join(TOOLS)}"
    try:
        args = json.loads(args_json or "{}")
        return str(TOOLS[name](**args))
    except Exception as e:
        # 出错不崩溃：把错误变成文字交给模型，让它自己换个办法
        return f"工具执行出错（{type(e).__name__}）：{e}"


def run_agent(question, messages=None, debug=False):
    """回答一个问题。

    messages（Day 5 新增）：传进来就在它后面接着聊，多个问题共享同一份历史；不传就新开一段对话。
    这个函数会直接修改传进来的 messages。
    """
    if messages is None:
        messages = [{"role": "system", "content": build_system_prompt()}]
    messages.append({"role": "user", "content": question})

    global last_input_tokens # 上一次请求的输入 tokens
    for step in range(1, MAX_STEPS + 1):

        # ── Day 5：发请求之前，先管理一下上下文 ──
        saved = clear_old_tool_results(messages)
        if saved:
            print(f"（清理了旧的工具结果，省掉 {saved} 字）")
        if last_input_tokens > COMPRESS_AT_TOKENS:
            before = len(messages)
            messages[:] = compress_history(messages)     # [:] 表示原地替换整个列表的内容，外面的人也能看到变化
            if len(messages) < before:
                print(f"（上一步输入 {last_input_tokens} tokens，超过 {COMPRESS_AT_TOKENS}，"
                      f"已把早期对话压缩成摘要：{before} 条消息 → {len(messages)} 条）")

        if step == MAX_STEPS:
            print(f"\n────── 第 {step} 步 ──────\n这是最后一步了，模型必须给出最终答案。")
            messages.append({"role": "user", "content": "请直接给出最终答案，不要再调用工具了。"})
            response = chat(messages, debug=debug)  # 让模型自己停下，别再调用工具了
        else:
            print(f"\n────── 第 {step} 步 ──────")
            response = chat(messages, debug=debug, tools=TOOL_SCHEMAS)  # 让模型调用工具

        last_input_tokens = response.usage.prompt_tokens
        print(f"（这一步输入 {last_input_tokens} tokens）")
        message = response.choices[0].message

        if message.content:
            print(f"模型说：{message.content.strip()[:200]}")  # 打印模型说的话，最多 200 个字符

        # 没有工具调用 → 这就是最终答案
        if not message.tool_calls:          # None 和 [] 都算“没有工具调用”
            answer = message.content or "（模型没有给出文字回答）"
            messages.append({"role": "assistant", "content": answer})   # Day 5：答案也要记进历史，下一轮才接得上
            return answer

        # 先追加“我要调用工具”（assistant + tool_calls），再追加每个结果（tool + tool_call_id），顺序不能反
        messages.append(message.model_dump(exclude_none=True))

        for call in message.tool_calls:
            name = call.function.name
            args_json = call.function.arguments
            print(f"调用工具：{name}({args_json})")

            result = run_tool(name, args_json)
            preview = result if len(result) <= 300 else result[:300] + " …（省略）"
            print(f"工具结果：{preview}")

            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    return f"走了 {MAX_STEPS} 步还没得出答案，停止。"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("questions", nargs="*", help="依次提出的问题；不给就进入交互模式")
    parser.add_argument("--debug", action="store_true", help="打印完整的请求和响应")
    args = parser.parse_args()

    # 整个会话共用这一份 messages，多个问题之间的上下文都在这里
    messages = [{"role": "system", "content": build_system_prompt()}]

    def ask(question):
        answer = run_agent(question, messages=messages, debug=args.debug)
        print(f"\n══════ 最终答案 ══════\n{answer}\n")

    if args.questions:
        for q in args.questions:
            print(f"\n████ 你：{q}")
            ask(q)
    else:
        while True:
            q = input("\n你：").strip()
            if q in ("exit", "quit"):
                break
            if q:
                ask(q)
