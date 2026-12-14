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


def chat_json(messages, retries=1):
    """Day 6：要求模型只输出 JSON，并转成 dict 返回。

    模型有时会在 JSON 外面包一层 ```json ... ```，或者前后多说几句话，
    所以只取第一个 { 到最后一个 } 之间的部分。解析失败就再问一次，还不行就报错。
    """
    for _ in range(retries + 1):
        text = chat(messages).choices[0].message.content or ""
        try:
            return json.loads(text[text.index("{"):text.rindex("}") + 1])
        except ValueError:      # 没找到大括号，或者 JSON 格式不对（JSONDecodeError 也是一种 ValueError）
            print(f"（模型输出的不是合法 JSON：{text[:80]!r}）")
    raise ValueError("模型没有输出合法的 JSON")


if __name__ == "__main__":
    resp = chat([{"role": "user", "content": "用一句话介绍你自己"}], debug=True)
    print("=" * 20, "模型回复的文字", "=" * 20)
    print(resp.choices[0].message.content)
