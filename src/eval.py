"""Day 7：评测。用一组固定的题目批量考 Agent，算出四项指标。

用法：
  python src/eval.py --selftest          不调模型，只测 TODO 2、3 的判分函数（免费）
  python src/eval.py                     全部题目，ReAct
  python src/eval.py --reflect           全部题目，Reflection（答完先检查再改）
  python src/eval.py --only 3 7          只跑第 3、7 题（调试用）
  python src/eval.py --tag 改之前        结果存到 evals/runs/改之前/，方便前后对比

四项指标：
  答对率       回答里出现了标准答案的全部关键词
  引用正确率   有出处、出处都存在、并且引用了标准出处那个文件
  平均步数     Agent 每道题调用了几次模型（不算评审员和压缩摘要）
  平均 tokens  每道题一共输入了多少 tokens（算上评审员和压缩摘要，这才是真实成本）

每道题 Agent 打印的所有过程都写进 evals/runs/<tag>/第N题.log，屏幕上只显示一行结果。
"""
import argparse
import contextlib
import json
import shutil
import tempfile
import time
from pathlib import Path

import assistant
import llm
import memory
import toolbox
from reflection import answer_with_reflection, check_citations, extract_citations

PROJECT_ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = PROJECT_ROOT / "evals" / "questions.json"
RUNS_DIR = PROJECT_ROOT / "evals" / "runs"


# ───────────────────── 判分（你来写） ─────────────────────

def is_correct(answer, case):
    """答对了吗？case["keywords"] 里的每一组关键词，回答里都要出现。

    一组里用 | 隔开的是同义词，出现其中任何一个，这一组就算有了：
      "keywords": ["提示词|prompt", "局部最优"]
      → 回答里要有（“提示词”或“prompt”），并且要有“局部最优”
    """
    text = answer.lower()       # 统一成小写，“Prompt”和“prompt”就一样了
    # TODO 2：逐组检查关键词。只要有一组一个同义词都没出现，就返回 False；全部组都有，返回 True。
    # 提示：① 外层 for group in case["keywords"]，内层把 group.split("|") 拆成同义词逐个看
    #       ② 比较时同义词也要 .lower()
    #       用 for 循环写约 6 行；学会了 any / all（速查表会补上）可以写成 1 行。写好后删掉下面的 raise。
    for group in case["keywords"]:
        synonyms = group.lower().split("|")
        if not any(synonym in text for synonym in synonyms):
            return False
    return True



def citation_ok(answer, case):
    """引用对了吗？

    case["source"] 是标准出处的文件路径，比如 "chapter4/第四章 智能体经典范式构建.md"。
    三个条件都满足才算对：
      ① 回答里至少有一个出处
      ② 所有出处都真的存在（Day 6 的 check_citations 没查出问题）
      ③ 回答引用的文件里，有 case["source"] 这个文件（只比文件路径，不比小节标题）
    特殊情况：case["source"] 是空字符串，表示“教程里没有答案”的题。这时一个出处都没有才算对。
    """
    citations = extract_citations(answer)    # [(文件路径, 小节标题), ...]
    # TODO 3：按上面的规则返回 True / False。
    # 提示：先处理特殊情况（source 为空）；然后三个条件，任何一个不满足就 return False。
    #       ③ 要先把 citations 里的文件路径取出来：[path for path, heading in citations]
    #       约 8 行。写好后删掉下面的 raise。
    if case["source"] == "":
        return len(citations) == 0
    if not citations:
        return False
    if check_citations(answer):     # 返回的是“问题列表”：不是空的，说明有出处不存在
        return False
    return case["source"] in [path for path, heading in citations]


def summarize(results):
    """把每道题的结果汇总成四项指标。

    results 是一个列表，每个元素是一道题的结果，例如：
      {"id": 1, "correct": True, "citation_ok": False, "steps": 4, "tokens": 18230, ...}
    返回一个 dict：{"答对率": 0.8, "引用正确率": 0.6, "平均步数": 4.2, "平均 tokens": 17500}
    """
    # TODO 4（第四档，自己写）：算出四项指标。
    # 想一想：True / False 能不能直接拿来加？（试试在 Python 里算 True + True + False）
    #         results 是空列表的时候会怎样？
    if not results:
        return {"答对率": 0, "引用正确率": 0, "平均步数": 0, "平均 tokens": 0}
    correct_count = sum(1 for r in results if r["correct"]) #
    citation_ok_count = sum(1 for r in results if r["citation_ok"])
    total_steps = sum(r["steps"] for r in results)
    total_tokens = sum(r["tokens"] for r in results)
    return {
        "答对率": correct_count / len(results),
        "引用正确率": citation_ok_count / len(results),
        "平均步数": total_steps / len(results),
        "平均 tokens": total_tokens / len(results)
    }


# ───────────────────── 跑题（已写好） ─────────────────────

# 评测不能弄脏真的长期记忆：模型答题时可能会调用 remember。
# 所以先把 memory.json 拍一张“快照”，让 Agent 改一份副本；每道题开始前，都把副本恢复成快照。
_tmp = Path(tempfile.mkdtemp(prefix="eval_"))#是一个临时目录，里面有 memory.json、snapshot.json、notes/ 等
MEMORY_SNAPSHOT = _tmp / "snapshot.json"
MEMORY_SNAPSHOT.write_text(
    memory.MEMORY_FILE.read_text(encoding="utf-8") if memory.MEMORY_FILE.exists() else "{}",
    encoding="utf-8")
memory.MEMORY_FILE = _tmp / "memory.json"
toolbox.NOTES_DIR = _tmp / "notes"           # 万一模型调用 write_note，也写到临时目录

# 在 chat 外面包一层“记账”：每次调用模型，记下是谁调的、输入了多少 tokens。
# 和 Day 6 破坏实验一样，是在内存里替换函数，没有改 llm.py。
usage = []                                   # [(谁调用的, 输入 tokens), ...]
_real_chat = llm.chat


def _spy(who): #这个函数返回一个包装过的 chat 函数，调用时会记录调用者和输入 tokens
    """返回一个包装过的 chat 函数，调用时会记录调用者和输入 tokens。"""
    def spy_chat(*args, **kwargs):
        response = _real_chat(*args, **kwargs)
        usage.append((who, response.usage.prompt_tokens))
        return response
    return spy_chat


assistant.chat = _spy("agent")               # Agent 的每一步
llm.chat = _spy("other")                     # chat_json 用的：规划、评审员
memory.chat = _spy("other")                  # 压缩摘要


def run_case(case, reflect, log_file):
    """跑一道题，返回这道题的结果（一个 dict）。"""
    shutil.copy(MEMORY_SNAPSHOT, memory.MEMORY_FILE)   # 每道题都从同一份记忆开始
    assistant.last_input_tokens = 0                    # Day 5 的全局变量，不能把上一题的 tokens 带过来
    usage.clear() #
    start = time.time()
    #reflect是 True 就用 Reflection 答题，否则用 ReAct。每道题的过程都写进 log_file。
    with open(log_file, "w", encoding="utf-8") as f, contextlib.redirect_stdout(f):   # print 都写进文件
        try:
            if reflect:
                answer = answer_with_reflection(case["question"])
            else:
                answer = assistant.run_agent(case["question"])
        except Exception as e:                         # 一道题出错，不影响其他题
            answer = f"（运行出错：{type(e).__name__}: {e}）"
        print(f"\n══════ 最终答案 ══════\n{answer}")

    return {
        "id": case["id"],
        "question": case["question"],
        "correct": is_correct(answer, case),
        "citation_ok": citation_ok(answer, case),
        "steps": sum(1 for who, _ in usage if who == "agent"),
        "tokens": sum(tokens for _, tokens in usage),
        "seconds": round(time.time() - start),
        "answer": answer,
    }


def selftest():
    """不调模型，用几份假回答测试 TODO 2、3。"""
    ch4 = "chapter4/第四章 智能体经典范式构建.md"
    case = {"keywords": ["提示词|prompt", "局部最优"], "source": ch4}
    no_answer_case = {"keywords": ["没有"], "source": ""}
    good = f"依赖 LLM、Prompt 脆弱、可能陷入局部最优 [来源：{ch4}#4.2.4 ReAct 的特点、局限性与调试技巧]"
    tests = [
        ("关键词都有（Prompt 大写）", is_correct(good, case), True),
        ("缺“局部最优”", is_correct("提示词很脆弱", case), False),
        ("同义词“提示词”也算", is_correct("提示词脆弱，局部最优", case), True),
        ("出处正确", citation_ok(good, case), True),
        ("没有出处", citation_ok("提示词脆弱，局部最优", case), False),
        ("出处小节不存在", citation_ok(f"…… [来源：{ch4}#4.9 不存在的小节]", case), False),
        ("出处存在但不是标准文件",
         citation_ok("…… [来源：chapter1/第一章 初识智能体.md#1.1 什么是智能体]", case), False),
        ("教程里没有的题，没写出处", citation_ok("教程里没有相关内容", no_answer_case), True),
        ("教程里没有的题，却写了出处", citation_ok(good, no_answer_case), False),
    ]
    for name, got, want in tests:
        print(f"{'✅' if got == want else '❌'} {name}：得到 {got}，应该是 {want}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--selftest", action="store_true", help="只测判分函数，不调模型")
    parser.add_argument("--reflect", action="store_true", help="用 Reflection 答题")
    parser.add_argument("--only", type=int, nargs="+", help="只跑这几道题的编号")
    parser.add_argument("--tag", help="这次运行的名字，结果存到 evals/runs/<tag>/")
    args = parser.parse_args()

    if args.selftest:
        selftest()
        raise SystemExit

    cases = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    if args.only:
        cases = [c for c in cases if c["id"] in args.only]
    tag = args.tag or time.strftime("%m%d-%H%M") + ("-reflect" if args.reflect else "")
    run_dir = RUNS_DIR / tag
    run_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for case in cases:
        print(f"第 {case['id']:>2} 题  {case['question'][:28]:<30}", end="", flush=True)
        r = run_case(case, args.reflect, run_dir / f"第{case['id']}题.log")
        results.append(r)
        print(f"答案{'✅' if r['correct'] else '❌'}  引用{'✅' if r['citation_ok'] else '❌'}"
              f"  {r['steps']:>2} 步  {r['tokens']:>6} tokens  {r['seconds']:>3}s")

    summary = summarize(results)
    print(f"\n══════ {tag}：{len(results)} 道题 ══════")
    for name, value in summary.items():
        print(f"  {name}：{value}")

    out = run_dir / "results.json"
    out.write_text(json.dumps({"summary": summary, "results": results}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"\n每道题的过程在 {run_dir}/第N题.log，汇总在 {out}")
