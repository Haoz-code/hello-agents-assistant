"""Day 4：检索，也就是 RAG（检索增强生成）里的 R。

做三件事：
1. 切块：把教程每个 md 文件按标题切成小段（chunk），每段都记下出处
2. 建索引：用 BM25 算法给所有小段建一个能“按相关度打分”的索引
3. 检索：给一个问题，返回最相关的 top_k 段

和 grep 的区别：
- grep 只回答“哪一行包含这个词”，要么有要么没有，没有先后
- BM25 给每一段打一个相关度分数，问题里的词在这段里出现得越多、越稀有，分数越高
"""
import re
from pathlib import Path

from rank_bm25 import BM25Okapi

DOCS_ROOT = (Path(__file__).resolve().parent.parent / "data" / "hello-agents" / "docs").resolve()
MAX_CHARS = 1200    # 一段最多多少字。超过就从中间再切一刀
HEADING_RE = re.compile(r"^(#{1,3})\s+(.*)")    # 匹配 # 一级、## 二级、### 三级标题


# ───────────────────────── 1. 切块 ─────────────────────────

def iter_doc_files():
    """所有要建索引的中文文档。跳过英文版，避免同样的内容出现两次。"""
    for path in sorted(DOCS_ROOT.rglob("*.md")):
        name = path.name
        if name.startswith("Chapter") or "_en" in name.lower() or name == "Preface.md":
            continue
        yield path


def split_into_chunks(path):
    """把一个 md 文件按标题切成小段。每段是一个 dict：

    {"source": "chapter4/第四章 智能体经典范式构建.md",
     "heading": "第四章 智能体经典范式构建 > 4.3 Plan-and-Solve > 4.3.1 Plan-and-Solve 的工作原理",
     "start": 592, "end": 626,        ← 在原文件里的行号
     "text": "这一段的原文……"}
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    source = str(path.relative_to(DOCS_ROOT))
    chunks = []
    titles = {}            # 当前所在的各级标题，比如 {1: "第四章…", 2: "4.3 …", 3: "4.3.1 …"}
    buffer = []            # 正在攒的这一段的行
    buffer_start = 1
    in_code_block = False  # 代码块里的 # 是注释，不是标题

    def save_buffer(end_line):
        text = "\n".join(buffer).strip()
        if text:
            heading = " > ".join(titles[level] for level in sorted(titles))
            chunks.append({"source": source, "heading": heading,
                           "start": buffer_start, "end": end_line, "text": text})

    for no, line in enumerate(lines, start=1):
        if line.strip().startswith("```"):
            in_code_block = not in_code_block
        heading_match = None if in_code_block else HEADING_RE.match(line)
        too_long = sum(len(x) for x in buffer)+len(line) > MAX_CHARS

        if heading_match or too_long:       # 遇到新标题，或者这一段太长了：把攒的存成一段，重新开始
            save_buffer(no - 1)
            buffer = []
            buffer_start = no #

        if heading_match:                   # 更新当前所在的标题层级
            level = len(heading_match.group(1))
            titles = {k: v for k, v in titles.items() if k < level}
            titles[level] = heading_match.group(2).strip()

        buffer.append(line)

    save_buffer(len(lines))
    return chunks


# ───────────────────────── 2. 分词 ─────────────────────────

def tokenize(text):
    """把一段文字切成“词”，BM25 按词来计算相关度。

    英文按单词切：      "Plan-and-Solve 范式" → ["plan-and-solve", ...]
    中文没有空格，按“相邻两个字”切（bigram）：
                       "智能体范式" → ["智能", "能体", "体范", "范式"]
    这样不需要中文分词库，"范式" 这个词照样能被匹配到。
    """
    text = text.lower()
    tokens = re.findall(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", text) #是干什么的啊
    for run in re.findall(r"[一-鿿]+", text):   # 每一串连续的汉字
        if len(run) == 1:
            tokens.append(run)
        else:
            tokens.extend(run[i:i + 2] for i in range(len(run) - 1))
    return tokens


# ───────────────────────── 3. 建索引 + 检索 ─────────────────────────

_index = None   # 索引只建一次，之后反复用。第一次检索时才建（大约要几秒）


def get_index():
    global _index
    if _index is None:
        chunks = [c for path in iter_doc_files() for c in split_into_chunks(path)]
        chunks = [c for c in chunks if tokenize(c["heading"] + c["text"])]
        # 标题也参与打分：标题里出现问题里的词，这一段多半就是讲这个的
        bm25 = BM25Okapi([tokenize(c["heading"] + "\n" + c["text"]) for c in chunks])
        _index = (chunks, bm25)
    return _index


def search(query, top_k=5):
    """返回和 query 最相关的 top_k 段，每段多一个 "score" 字段。分数为 0 的不要。"""
    chunks, bm25 = get_index()

    # TODO 1：给每一段打分。
    # 提示：先用上面的 tokenize() 把 query 切成词，再交给 bm25.get_scores(词列表)。
    #       得到的 scores 是一个列表：每一段一个分数，顺序和 chunks 一样。
    #       scores[0] 就是 chunks[0] 的分数。一共 1 行。
    scores = bm25.get_scores(tokenize(query))

    # 按分数从高到低排，取前 top_k 个的“下标”（这行已经写好，读懂即可）
    # 比如 ranked = [37, 5, 812] 表示 chunks[37] 分数最高，其次是 chunks[5]……
    ranked = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:top_k]

    results = []
    # TODO 2：遍历 ranked 里的每个下标 i，把分数大于 0 的段放进 results。
    # 提示：每段要多带一个分数，写法是 {**chunks[i], "score": round(float(scores[i]), 2)}
    #       {**某个dict, "新键": 值} 的意思是：复制一份这个 dict，再多加一个键。
    #       为什么分数是 0 的不要？分数为 0 说明这一段一个词都没匹配上。一共 3 行。
    for i in ranked:
        if scores[i] > 0:
            results.append({**chunks[i], "score": round(float(scores[i]), 2)})

    return results


if __name__ == "__main__":
    import sys

    chunks, _ = get_index()
    lengths = [len(c["text"]) for c in chunks]
    print(f"共切出 {len(chunks)} 段，平均每段 {sum(lengths) // len(lengths)} 字，最长 {max(lengths)} 字\n")

    query = sys.argv[1] if len(sys.argv) > 1 else "Plan-and-Solve 的工作原理"
    print(f"问题：{query}")
    print(f"分词：{tokenize(query)}\n")
    for rank, r in enumerate(search(query), start=1):
        print(f"[{rank}] 相关度 {r['score']}　{r['source']} 第 {r['start']}-{r['end']} 行")
        print(f"    {r['heading']}")
        print(f"    {r['text'][:80]!r}\n")
