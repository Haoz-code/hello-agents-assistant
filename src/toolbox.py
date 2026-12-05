"""Day 3：工具箱（原生 tool calling 版）。

和 Day 2 的 tools.py 比，有三个变化：
1. 每个工具都有一份“说明书”（JSON schema），作为 tools 参数单独发给模型，不用再写进提示词
2. 参数是有名字、有类型的，比如 read_file(path, start_line)，不用再自己拆字符串 "路径, 行号"
3. 用 @tool 装饰器登记工具：写一个函数，加一行装饰器，说明书自动生成

Day 2 的 tools.py 和 agent.py 原样保留，方便对比。
"""
import inspect
from pathlib import Path #是读取文件路径的模块

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOCS_ROOT = (PROJECT_ROOT / "data" / "hello-agents" / "docs").resolve()
NOTES_DIR = (PROJECT_ROOT / "notes").resolve()
LINES_PER_READ = 60
MAX_GREP_RESULTS = 15

TOOLS = {}          # 工具名 → 函数。Agent 按名字找到函数去执行
TOOL_SCHEMAS = []   # 工具说明书列表。原样作为 tools 参数发给模型


# ───────────────────────── 工具登记 ─────────────────────────

def tool(description, **params):  #这个是自己写的装饰器，给函数加上说明书
    """装饰器：把一个函数登记成工具，并自动生成它的说明书。

    用法：
        @tool("工具是干什么的", 参数名=("类型", "参数说明"), ...)
        def 工具名(参数名): ...

    类型用 JSON schema 的写法："string"、"integer" 等。
    函数里没有默认值的参数是必填的，有默认值的是选填的。
    """
    def register(func):  
        signature = inspect.signature(func) #这里是用来获取函数的参数信息的
        required = [name for name, p in signature.parameters.items()
                    if p.default is inspect.Parameter.empty]
        TOOLS[func.__name__] = func
        TOOL_SCHEMAS.append({
            "type": "function",
            "function": {
                "name": func.__name__,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": {
                        name: {"type": type_, "description": desc}
                        for name, (type_, desc) in params.items()
                    },
                    "required": required,
                },
            },
        })
        return func
    return register


def _inside(root, relative):
    """把相对路径转成 root 下的绝对路径；想跑出 root 就抛出异常。"""
    path = (root / str(relative).strip().strip("/")).resolve()
    if path != root and root not in path.parents:
        raise PermissionError(f"不允许访问这个目录以外的路径：{relative}")
    return path


# ───────────────────────── 工具 ─────────────────────────
# 注意：工具出错时直接抛出异常就行，Agent 会把异常信息转成文字交给模型。

@tool("列出教程 docs 目录下某个目录的内容。目录名以 / 结尾。",
      path=("string", "相对 docs 的目录路径，例如 chapter4。不填表示根目录"))
def list_dir(path=""):
    target = _inside(DOCS_ROOT, path)
    if not target.is_dir():
        raise FileNotFoundError(f"目录不存在：{path}")
    entries = sorted(target.iterdir(), key=lambda p: (p.is_file(), p.name)) # 按文件类型和名称排序
    names = [p.name + ("/" if p.is_dir() else "") for p in entries  
             if p.name not in ("images", ".nojekyll", "index.html")] #是过滤掉一些不需要显示的文件和目录
    return "\n".join(names) or "（空目录）"


@tool(f"读取教程里的一个文件，每次最多返回 {LINES_PER_READ} 行，每行带行号。文件很长时，用 start_line 分段读。",
      path=("string", "相对 docs 的文件路径，例如 chapter4/第四章 智能体经典范式构建.md"),
      start_line=("integer", "从第几行开始读，默认 1"))
def read_file(path, start_line=1):
    target = _inside(DOCS_ROOT, path)
    if not target.is_file():
        raise FileNotFoundError(f"文件不存在：{path}。可以先用 list_dir 看看目录里有什么")
    lines = target.read_text(encoding="utf-8").splitlines()
    start = max(int(start_line), 1)
    end = min(start + LINES_PER_READ - 1, len(lines))
    body = "\n".join(f"{i}: {lines[i - 1]}" for i in range(start, end + 1))
    more = f"，还没读完，下一段从第 {end + 1} 行开始" if end < len(lines) else ""
    return f"{body}\n（全文共 {len(lines)} 行，已显示 {start}-{end} 行{more}）"


@tool(f"在教程所有中文文档里搜索关键词，不区分大小写。返回“文件:行号: 内容”，最多 {MAX_GREP_RESULTS} 条。"
      "适合先定位，再用 read_file 读上下文。",
      keyword=("string", "要搜索的关键词，原样匹配，不要加引号"))
def grep(keyword):
    keyword = keyword.strip().lower()
    if not keyword:
        raise ValueError("关键词不能为空")
    results = []
    for path in sorted(DOCS_ROOT.rglob("*.md")):
        if path.name.startswith("Chapter") or "_en" in path.name.lower():
            continue
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if keyword in line.lower():
                results.append(f"{path.relative_to(DOCS_ROOT)}:{no}: {line.strip()[:100]}")
                if len(results) >= MAX_GREP_RESULTS:
                    return "\n".join(results) + f"\n（只显示前 {MAX_GREP_RESULTS} 条）"
    return "\n".join(results) or f"没有找到包含“{keyword}”的内容"


@tool("把一段 markdown 内容保存为笔记文件，放在项目的 notes/ 目录。同名文件会被覆盖。",
      filename=("string", "文件名，只能是名字，不能带目录，例如 第四章摘要.md"),
      content=("string", "要写入的 markdown 内容"))
def write_note(filename, content):
    name = str(filename).strip()
    if not name or "/" in name or "\\" in name or name.startswith("."):
        raise ValueError(f"文件名不合法：{filename}。只能是一个名字，不能带目录")
    if not name.endswith(".md"):
        name += ".md"
    NOTES_DIR.mkdir(exist_ok=True)
    target = _inside(NOTES_DIR, name)
    target.write_text(content, encoding="utf-8")
    return f"已保存到 notes/{name}，共 {len(content)} 字"


if __name__ == "__main__":
    import json
    # 看看自动生成的说明书长什么样
    print(json.dumps(TOOL_SCHEMAS[0], ensure_ascii=False, indent=2))
