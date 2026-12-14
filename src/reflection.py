"""Day 6：Reflection：答完先检查，有问题就改。

第四章 4.4.1 的三步循环：执行 → 反思 → 优化
    O_0   = 执行(q)                → run_agent(question)
    F_i   = 反思(q, O_i)           → find_problems(question, answer)
    O_i+1 = 优化(q, O_i, F_i)      → run_agent(反馈, messages=messages)    在原来的对话后面接着改

反思分两层：
    check_citations：用代码查，出处里的文件和小节存不存在。快、免费、不会错
    review：        用模型查，原文是不是真的支持这个结论、有没有答非所问。要花钱，可能判断错
原则：能用代码检查的，就不要交给模型。
"""
import re

from assistant import build_system_prompt, run_agent
from llm import chat_json
from retrieval import DOCS_ROOT

MAX_ROUNDS = 2              # 最多修改几轮
MAX_SECTION_CHARS = 6000    # 每一段原文最多给评审员看多少字

REVIEW_PROMPT = """你是一个严格的评审员，检查学习助手的回答。你会看到：用户的问题、助手的回答、回答里引用的教程原文。
只检查两件事：
1. 回答有没有真正回答用户的问题（答非所问、没答完，都算问题）
2. 回答里标了出处的结论，能不能从对应的原文里找到依据（和原文矛盾、原文里根本没提，都算问题）
不要管文笔、格式、详略。原文可能被截断，拿不准的不算问题。
回答说“教程里没有相关内容”是可以的，不算问题。
只输出 JSON，不要有其他文字：{"problems": ["问题1：哪句话、错在哪", ...]}。没有问题就输出 {"problems": []}"""


# ───────────────────── 读出处 ─────────────────────

def extract_citations(answer):
    """取出回答里的所有出处，返回 [(文件路径, 小节标题), ...]，去掉重复的。

    "[来源：chapter4/xx.md#4.2.4 局限性]" → ("chapter4/xx.md", "4.2.4 局限性")
    一个方括号里可能用 ；隔开写了好几个。
    """
    found = []
    for inside in re.findall(r"\[来源[：:](.+?)\]", answer):
        for one in re.split(r"[；;]", inside):
            path, _, heading = one.strip().partition("#")
            pair = (path.strip(), heading.strip())
            if pair not in found:
                found.append(pair)
    return found


def _normalize(text): # 去掉空格、#、*、`，小写化。用于匹配标题
    return re.sub(r"[\s#*`]", "", text).lower()


def find_section(path, heading):
    """在教程里找到这个小节的原文。文件不存在、或者没有这个小节，返回 None。"""
    file = (DOCS_ROOT / path).resolve()
    if DOCS_ROOT not in file.parents or not file.is_file():
        return None
    lines = file.read_text(encoding="utf-8").splitlines()

    headings = []           # [(行下标, 级别, 去掉空格的标题), ...]
    in_code_block = False
    for i, line in enumerate(lines):
        if line.strip().startswith("```"):
            in_code_block = not in_code_block
        m = None if in_code_block else re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            headings.append((i, len(m.group(1)), _normalize(m.group(2))))

    want = _normalize(heading)
    if not want:
        return None
    # 模型写的标题可能多一点或少一点字，只要一个包含另一个就算对上；有好几个对上的，取标题最长的
    matches = [h for h in headings if want in h[2] or (len(h[2]) >= 4 and h[2] in want)]
    if not matches:
        return None
    start, level, _ = max(matches, key=lambda h: len(h[2]))
    end = next((i for i, lv, _ in headings if i > start and lv <= level), len(lines))
    return "\n".join(lines[start:end]) #返回


# ───────────────────── 反思 ─────────────────────

def check_citations(answer):
    """第一层：用代码检查出处是不是真的存在。返回问题列表，没问题就是空列表。"""
    problems = []
    # TODO 3：逐个检查出处，有问题就往 problems 里加一句话。
    # 提示：for path, heading in extract_citations(answer): 一次取出一个出处，然后分两种情况：
    #       ① path 是空的 → 加一句 f"出处“#{heading}”没有写文件路径"
    #       ② 否则，如果 find_section(path, heading) 返回 None → 加一句 f"出处“{path}#{heading}”不存在"
    #       用 if / elif，一共 5 行。写好后把下面这行 raise 删掉。
    for path, heading in extract_citations(answer):
        if not path:
            problems.append(f"出处“#{heading}”没有写文件路径")
        elif find_section(path, heading) is None:
            problems.append(f"出处“{path}#{heading}”不存在")
    

    return problems


def review(question, answer):
    """第二层：让模型当评审员，对照原文检查回答。返回问题列表，没问题就是空列表。"""
    sources = ""
    for path, heading in extract_citations(answer): 
        section = find_section(path, heading)
        if section:
            sources += f"\n=== {path}#{heading} ===\n{section[:MAX_SECTION_CHARS]}\n"

    content = f"【用户的问题】\n{question}\n\n【助手的回答】\n{answer}\n\n【引用的原文】\n{sources or '（没有）'}"
    # TODO 4：让模型当评审员。
    # 提示：和 planner.py 的 TODO 1 几乎一样：system 放 REVIEW_PROMPT，user 放上面拼好的 content，
    #       返回 dict 里的 "problems"。一共约 5 行。写好后把下面这行 raise 删掉。
    messages = []
    messages.append({"role": "system", "content": REVIEW_PROMPT})
    messages.append({"role": "user", "content": content})
    result = chat_json(messages)
    return result["problems"]


def find_problems(question, answer):
    return check_citations(answer) + review(question, answer) 


# ───────────────────── 反思循环 ─────────────────────

FEEDBACK_PROMPT = """【自动检查的反馈，不是用户说的话，不要用 remember 记下来】
你上面的回答有这些问题：
{problems}

请改正这些问题，需要的话用工具重新查教程，然后输出修改后的完整回答（不要只写改动的部分，也不用解释改了什么）。
如果教程里确实没有依据，就删掉那个结论，不要换一个编造的出处。
原来的问题是：{question}"""


def answer_with_reflection(question, messages=None): #是 run_agent 的升级版：答完先检查，有问题就改
    """回答一个问题，答完先检查，有问题就改。返回最终答案。 """
    if messages is None:
        messages = [{"role": "system", "content": build_system_prompt()}]

    answer = run_agent(question, messages=messages)
    # TODO 5：反思循环（第四档，自己写）。最多 MAX_ROUNDS 轮，每一轮：
    #
    #     用 find_problems(question, answer) 检查
    #     没有问题 → 打印“✅ 第几轮检查通过”，直接返回 answer
    #     有问题   → 把每个问题打印出来，前面加上 🔍，方便认
    #              → 用 FEEDBACK_PROMPT.format(problems=…, question=question) 拼出反馈
    #              → 再调用一次 run_agent，让它改，得到新的 answer
    #
    # 想清楚两件事再动手：
    #   ① 让它改的那次 run_agent，要不要传 messages？不传会怎样？（Day 1：模型只知道 messages 里有什么）
    #   ② problems 是一个列表，要变成一段文字才能放进提示词。怎么拼？（速查表第 2 节 join）
    for round in range(1, MAX_ROUNDS + 1):
        problems = find_problems(question, answer)
        if not problems:
            print(f"✅ 第 {round} 轮检查通过")
            return answer
        print(f"\n⚠️ 第 {round} 轮检查发现问题：")
        for p in problems:
            print(f"🔍 {p}")
        feedback = FEEDBACK_PROMPT.format(problems="\n".join(problems), question=question)
        answer = run_agent(feedback, messages=messages) #传 messages，模型才能知道之前的回答是什么
    

    print(f"\n⚠️ 反思：已经改了 {MAX_ROUNDS} 轮，最后一版没有再检查")
    return answer


if __name__ == "__main__":
    # 拿一份故意写错的回答，测试 TODO 3 和 TODO 4，不用跑 Agent
    CH4 = "chapter4/第四章 智能体经典范式构建.md"
    question = "ReAct 的局限性有哪些？"
    bad_answer = f"""ReAct 有这些局限性：
- 强依赖 LLM 自身的能力 [来源：{CH4}#4.2.4 ReAct 的特点、局限性与调试技巧]
- 整个过程只调用一次模型，所以速度太快 [来源：{CH4}#4.2.4 ReAct 的特点、局限性与调试技巧]
- 在基准测试里只得了 60 分 [来源：{CH4}#4.9 ReAct 性能测试]
- 会忘记用户的偏好 [来源：#系统记忆规则]"""

    print("【出处】")
    for path, heading in extract_citations(bad_answer):
        print(f"  {path} | {heading} | {'找到了' if find_section(path, heading) else '找不到'}")
    print("\n【TODO 3：代码检查】应该有 2 个问题")
    for problem in check_citations(bad_answer):
        print(f"  - {problem}")
    print("\n【TODO 4：模型评审】至少应该指出“只调用一次模型”不对")
    for problem in review(question, bad_answer):
        print(f"  - {problem}")
