"""Day 2：Agent 能用的工具。

工具就是普通的 Python 函数：接收一个字符串参数，返回一个字符串结果。
模型自己什么也执行不了。它只会“说”要调用哪个工具，真正去执行的是 agent.py 里的代码。

为了安全，所有工具都只能访问教程的 docs 目录，出不去。
"""
from pathlib import Path

DOCS_ROOT = (Path(__file__).resolve().parent.parent / "data" / "hello-agents" / "docs").resolve()
LINES_PER_READ = 60     # read_file 每次最多返回多少行
MAX_GREP_RESULTS = 15   # grep 最多返回多少条结果


def _safe_path(relative):
    """把相对路径转成 docs 目录下的绝对路径；想跑出 docs 目录就报错。"""
    path = (DOCS_ROOT / relative.strip().strip("/")).resolve()
    if path != DOCS_ROOT and DOCS_ROOT not in path.parents:
        raise ValueError(f"不允许访问 docs 目录以外的路径：{relative}")
    return path


def list_dir(arg):
    """list_dir[路径]：列出目录内容。参数为空表示 docs 根目录。"""
    try:
        path = _safe_path(arg)
    except ValueError as e:
        return f"错误：{e}"
    if not path.is_dir():
        return f"错误：目录不存在：{arg}"
    entries = sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name))
    lines = [p.name + ("/" if p.is_dir() else "") for p in entries if p.name != "images"]
    return "\n".join(lines) or "（空目录）"


def read_file(arg):
    """read_file[路径] 或 read_file[路径, 起始行号]：从起始行开始读 LINES_PER_READ 行，带行号。"""
    path_part, _, start_part = arg.partition(",")
    try:
        path = _safe_path(path_part)
        start = int(start_part) if start_part.strip() else 1
    except ValueError as e:
        return f"错误：{e}"
    if not path.is_file():
        return f"错误：文件不存在：{path_part.strip()}。可以先用 list_dir 看看目录里有什么。"

    lines = path.read_text(encoding="utf-8").splitlines()
    start = max(start, 1)
    end = min(start + LINES_PER_READ - 1, len(lines))
    body = "\n".join(f"{i}: {lines[i - 1]}" for i in range(start, end + 1))
    tail = f"\n（全文共 {len(lines)} 行，已显示 {start}-{end} 行"
    if end < len(lines):
        tail += f"。继续读：read_file[{path_part.strip()}, {end + 1}]"
    return body + tail + "）"


def grep(arg):
    """grep[关键词]：在所有中文文档里搜索关键词（不区分大小写），返回 文件:行号: 内容。"""
    keyword = arg.strip().lower()
    if not keyword:
        return "错误：关键词不能为空"
    results = []
    for path in sorted(DOCS_ROOT.rglob("*.md")):
        if path.name.startswith("Chapter") or "_en" in path.name.lower():   # 跳过英文版，避免重复
            continue
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if keyword in line.lower():
                results.append(f"{path.relative_to(DOCS_ROOT)}:{no}: {line.strip()[:100]}")
                if len(results) >= MAX_GREP_RESULTS:
                    return "\n".join(results) + f"\n（只显示前 {MAX_GREP_RESULTS} 条）"
    return "\n".join(results) or f"没有找到包含“{arg.strip()}”的内容"


# 工具名 → 函数。Agent 根据模型说出的工具名，在这里查到对应的函数去执行。
TOOLS = {
    "list_dir": list_dir,
    "read_file": read_file,
    "grep": grep,
}


if __name__ == "__main__":
    # 不经过模型，直接试一下三个工具
    print(list_dir(""))
    print("-" * 40)
    print(grep("Plan-and-Solve")[:500])
    print("-" * 40)
    print(read_file("chapter4/第四章 智能体经典范式构建.md, 136")[:600])
