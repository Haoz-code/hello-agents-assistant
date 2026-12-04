"""Day 1：命令行多轮对话。

用法：
  python src/main.py                          交互模式，输入 exit 退出
  python src/main.py "第一句" "第二句"          把每个参数当作一轮输入，依次发送
  加上 --debug，会打印每一轮完整的请求和响应
"""
import argparse

from llm import chat

SYSTEM_PROMPT = "你是一个耐心的 AI 助教，回答简洁。"


def main():
    parser = argparse.ArgumentParser() 
    parser.add_argument("turns", nargs="*", help="依次发送的若干轮输入；不给就进入交互模式")
    parser.add_argument("--debug", action="store_true", help="打印完整的请求和响应")
    args = parser.parse_args()

    # TODO 1：创建对话历史 messages。
    # 提示：它是一个 list，里面每一条都是一个 dict。
    #       第一条放 system 消息，内容用上面的 SYSTEM_PROMPT。
    #       格式参考 llm.py 最下面那条 user 消息，只是 role 不一样。
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    def one_turn(user_input):
        # TODO 2：把用户这一轮的输入追加到 messages。
        
        messages.append({"role": "user", "content": user_input})
        response = chat(messages, debug=args.debug)
        reply = response.choices[0].message.content

        # TODO 3：把模型的回复也追加到 messages。
        # 提示：role 应该填什么？去 --debug 打印的响应里找找答案。
        #       再想一想：如果不追加这一条，下一轮会发生什么？
        
        messages.append({"role": "assistant", "content": reply})

        print(f"助手：{reply}\n")

    if args.turns:
        for turn in args.turns:
            print(f"你：{turn}")
            one_turn(turn)
    else:
        while True:
            user_input = input("你：").strip()
            if user_input in ("exit", "quit"):
                break
            if user_input:
                one_turn(user_input)


if __name__ == "__main__":
    main()
