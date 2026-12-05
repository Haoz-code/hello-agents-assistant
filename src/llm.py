"""Day 1：对 DeepSeek 的最薄封装。

整个项目里，只有这个文件直接和模型打交道。
后面几天的 Agent 再复杂，最终都是在调用这里的 chat()。
"""
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # 从项目根目录的 .env 读取 key、地址和模型名

client = OpenAI(
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
)
MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-flash")


def chat(messages, debug=False, stop=None, tools=None):
    """把 messages 原样发给模型，返回完整的响应对象。

    stop（Day 2 新增）：一个字符串列表。模型一写出其中任何一个，就立刻停止输出。
    tools（Day 3 新增）：工具说明书（JSON schema 列表）。传了它，模型就能返回结构化的 tool_calls。
    """
    request = {"model": MODEL, "messages": messages}
    if stop:
        request["stop"] = stop
    if tools:
        request["tools"] = tools

    if debug:
        print("=" * 20, "发出去的请求", "=" * 20)
        print(json.dumps(request, ensure_ascii=False, indent=2))

    response = client.chat.completions.create(**request)

    if debug:
        print("=" * 20, "收到的响应", "=" * 20)
        print(json.dumps(response.model_dump(), ensure_ascii=False, indent=2))

    return response


if __name__ == "__main__":
    resp = chat([{"role": "user", "content": "用一句话介绍你自己"}], debug=True)
    print("=" * 20, "模型回复的文字", "=" * 20)
    print(resp.choices[0].message.content)
