# Python 语法速查表

只收录**这个项目里真正用到的语法**，每条都配一个项目里的真实例子。
不用背，用到时来查。每天遇到新语法就往里加。

标记说明：
- **✍️ 要会写**：TODO 里会让你自己写的
- **👀 认得就行**：已经写好的代码里有，读懂即可

---

## 1. list 和 dict：Agent 的“记忆”就靠它们

### list（列表）✍️　Day 1
一串有顺序的东西，用 `[]` 包起来。

```python
messages = [{"role": "system", "content": SYSTEM_PROMPT}]   # main.py
messages.append({"role": "user", "content": user_input})    # 往末尾加一个
```

### dict（字典）✍️　Day 1
一组“键: 值”，用 `{}` 包起来。messages 里的每一条消息都是一个 dict。

```python
{"role": "user", "content": "你好"}
TOOLS["grep"]                  # 按键取值，拿到的是 grep 这个函数
"grep" in TOOLS                # 判断某个键在不在，结果是 True / False
```

### 复制一个 dict 再多加一个键 ✍️　Day 4
```python
{**chunks[i], "score": 12.3}     # retrieval.py：复制 chunks[i] 的所有键，再加一个 "score"
```
原来的 `chunks[i]` 不会被改动，得到的是一个新 dict。

### `.get(键)`：取值，没有也不报错 👀　Day 5
```python
old = memory.get(key)      # toolbox.py remember：有这个键就取出值，没有就返回 None
memory[key] = value        # 有就覆盖，没有就新加
```
直接写 `memory[key]` 去取一个不存在的键，会报 `KeyError`。

### `列表[:] = 新列表`：原地替换整个列表 👀　Day 5
```python
messages[:] = compress_history(messages)   # assistant.py
```
- `messages = 新列表`：只是让**函数里**的 messages 这个名字指向新列表，外面传进来的那个列表没变
- `messages[:] = 新列表`：把**原来那个列表**的内容整个换掉，外面拿着它的人也能看到变化

### 下标取值 ✍️　Day 1
`[0]` 取第 1 个，`[1]` 取第 2 个。

```python
response.choices[0].message.content   # llm.py：choices 列表里的第 1 个
text.split("Final Answer:", 1)[1]     # agent.py：切开后取第 2 段
```

---

## 2. 字符串

### f-string：往字符串里塞变量 ✍️　Day 1
字符串前面加 `f`，`{}` 里写变量名。

```python
print(f"助手：{reply}\n")                            # main.py
f"Observation: {observation}"                        # agent.py
f"走了 {MAX_STEPS} 步还没得出答案，停止。"
```

### 常用方法 👀
| 写法 | 作用 | 项目里的例子 |
|---|---|---|
| `.strip()` | 去掉首尾的空格和换行 | `input("你：").strip()` |
| `.split(分隔符, 1)` | 按分隔符**只切一刀**，得到一个 list | `text.split("Final Answer:", 1)` |
| `.lower()` | 转成小写 | grep 里用来做不区分大小写的比较 |
| `.startswith(x)` / `.endswith(x)` | 是不是以 x 开头 / 结尾 | `name.endswith(".md")` |
| `"分隔符".join(列表)` | 把列表拼成一个字符串 | `"\n".join(results)` |
| `.splitlines()` | 按行切成 list | `read_text(...).splitlines()` |
| `.partition(分隔符)` | 在第一个分隔符处切开，**总是**返回 3 个：前面、分隔符、后面。找不到分隔符时后两个是 `""` | `base, _, old_summary = content.partition(SUMMARY_MARK)`（Day 5） |

### `.format()`：往提前写好的模板里填内容 👀　Day 6
```python
STEP_PROMPT = """【总任务】
{task}
只做第 {i} 步：{step}"""
prompt = STEP_PROMPT.format(task=task, i=i, step=step)   # planner.py
```
和 f-string 的区别：f-string 在**写下的那一刻**就填好了；`.format()` 先把模板存起来，**用的时候**再填。
模板要放在函数外面反复用（每一步填不同的内容），就用 `.format()`。

### 三引号 `"""`：可以跨好几行的字符串 👀　Day 6
```python
PLAN_PROMPT = """第一行
第二行"""
```
⚠️ **一定要成对**。只写了开头的 `"""`，后面所有代码都会被当成字符串，直到下一个 `"""`。
报错位置在后面，真正写错的地方在前面（Day 6：第 136 行少了结尾，报错在第 172 行）。

### 切片 👀　Day 2
取一段，`[开始:结束]`，不写开始就从头。

```python
observation[:300]        # 前 300 个字符
line.strip()[:100]       # 去掉首尾空白后，取前 100 个字符
```

### `in`：包含判断 ✍️　Day 2
```python
if "Final Answer:" in text:      # agent.py：字符串里有没有这段文字
if user_input in ("exit", "quit"):   # main.py：是不是这几个之一
```

---

## 3. 条件和循环

### if / else ✍️
```python
if match is None:          # agent.py：is None 判断“是不是空”
    observation = "格式错误……"
else:
    ...
```

### if / else 二选一 ✍️　Day 3
两种情况**只走一种**，之后的代码两种情况共用。

```python
if step == MAX_STEPS:                         # assistant.py：最后一步
    messages.append({"role": "user", "content": "请直接给出最终答案……"})
    response = chat(messages, debug=debug)                       # 不带 tools
else:
    response = chat(messages, debug=debug, tools=TOOL_SCHEMAS)   # 带 tools
message = response.choices[0].message         # if/else 外面：两种情况都会执行
```

⚠️ **踩过的坑**：只写 `if`、不写 `else` 时，`if` 里的代码执行完，程序会**继续往下走**。
Day 3 第一版就是这样：`if` 里调了一次 chat，下面原来那行又调了一次，前一次的结果被覆盖了。

⚠️ `==` 是**判断相等**，`=` 是**赋值**。`if step == MAX_STEPS:` 必须是两个等号。

### `not x`：判断“有没有东西”✍️　Day 3
`None`、`[]`、`""`、`0` 都算“没有”，`not` 一下就是 True。

```python
if not message.tool_calls:      # None 和 [] 都算“没有工具调用”
```

比 `if message.tool_calls is None:` 更稳妥：有的 API 不调用工具时返回的是 `[]`，而不是 `None`。

### `x or 默认值`：x 为空时用默认值 👀　Day 3
```python
return message.content or "（模型没有给出文字回答）"    # content 是 None 或 "" 时，返回后面那段
```

### `any` / `all`：有没有一个是 / 是不是全都是 ✍️　Day 7
- `any(…)`：只要有一个是 True，就是 True
- `all(…)`：全部是 True，才是 True

```python
synonyms = "提示词|prompt".split("|")
any(w in text for w in synonyms)       # 回答里出现了任何一个同义词？（eval.py TODO 2）
```

括号里的 `w in text for w in synonyms` 和列表推导式一样，只是没有方括号。

⚠️ `all([])` 是 True（一个都没有，也算“全都是”）。所以 `check_citations` 这种返回“问题列表”的函数，不要用 `all` 判断，直接写 `if 问题列表:`。

### `True` 可以直接拿来加 👀　Day 7
`True` 当 1 算，`False` 当 0 算。

```python
sum(r["correct"] for r in results)     # 答对了几道
```

### 一行写完的 if（条件表达式）👀　Day 2
`A if 条件 else B`：条件成立取 A，否则取 B。

```python
preview = observation if len(observation) <= 300 else observation[:300] + " …（省略）"
```

### for 循环 ✍️
```python
for step in range(1, MAX_STEPS + 1):     # 从 1 数到 MAX_STEPS
for call in message.tool_calls:          # 逐个取出列表里的每一项
```

### enumerate：循环时顺便拿到编号 👀　Day 2
```python
for no, line in enumerate(lines, start=1):    # tools.py：no 是行号，从 1 开始
```

---

## 4. 函数

### 定义和返回 ✍️
```python
def chat(messages, debug=False):     # debug=False 是默认值：不传就是 False
    ...
    return response
```

**有默认值的参数是选填的，没有默认值的是必填的。** Day 3 的工具说明书就是靠这条规则判断 `required` 的。

⚠️ **默认值在 `def` 那一行执行时就定下来了**　Day 5
```python
KEEP_TOOL_RESULTS = 3
def clear_old_tool_results(messages, keep_last=KEEP_TOOL_RESULTS):   # 这一刻 keep_last 的默认值就是 3
    ...
memory.KEEP_TOOL_RESULTS = 6               # 之后再改这个变量，函数的默认值还是 3
clear_old_tool_results(messages, keep_last=6)   # 想用 6，要么调用时传进去，要么直接改文件里的常量
```

### 函数也是一个“东西”，可以放进 dict 👀　Day 2
不加 `()` 是函数本身，加了 `()` 才是调用它。

```python
TOOLS = {"grep": grep}       # 放进去的是函数本身
TOOLS["grep"]("Rust")        # 取出来，再加 () 调用
```

### ⚠️ 函数名不要和导入的名字重复　Day 5
```python
from memory import load_memory
def load_memory():          # 这个新定义把上面导入的 load_memory 覆盖了
    return load_memory()    # 调用的是自己 → 自己调自己，停不下来 → RecursionError
```
Python 里一个名字同一时间只指向一个东西，**后定义的覆盖先定义的**。工具换个名字就好，比如 `remember`。

Python 自带的函数也一样：`for round in range(...)` 会盖掉自带的 `round()`（四舍五入），`list`、`str`、`max` 同理。
没用到的时候不会出错，但用到时会报 `TypeError: 'int' object is not callable`。改成 `round_no` 这种名字更安全。

### 函数里套函数 👀　Day 1
```python
def main():
    messages = [...]
    def one_turn(user_input):    # main.py：内层函数能直接用外层的 messages
        messages.append(...)
```

### `**`：字典和参数互相转换 👀　Day 3
**定义函数时**写 `**params`：把调用时传进来的“名字=值”**收集**成一个字典。

```python
def tool(description, **params): ...
tool("说明", path=("string", "路径"))
# params == {"path": ("string", "路径")}
```

**调用函数时**写 `**args`：把一个字典**拆开**，当成“名字=值”传进去。

```python
args = {"path": "chapter4/xx.md", "start_line": 136}
read_file(**args)        # 等同于 read_file(path="chapter4/xx.md", start_line=136)
```

### `int(x)`：把模型给的参数转成整数 ✍️　Day 4
```python
results = search(query, top_k=int(top_k))   # toolbox.py：模型可能传来字符串 "3"
```
模型给的参数**不可信**，类型也可能不对，用之前先转换。

### `lambda`：一行写完的小函数 👀　Day 4
```python
lambda i: scores[i]          # 等同于 def f(i): return scores[i]
```
通常配合 `sorted` 使用，见第 5 节。

### `yield`：一个一个地“吐”出结果 👀　Day 4
```python
def iter_doc_files():                 # retrieval.py
    for path in ...:
        if 不要这个文件:
            continue                  # continue：跳过这一个，直接看下一个
        yield path                    # 交出一个 path，下次接着往下走
```
用起来和返回一个 list 差不多：`for path in iter_doc_files():`。

### `global`：在函数里修改函数外面的变量 👀　Day 4
```python
_index = None
def get_index():
    global _index                    # 不写这一行，下面的赋值只会改函数里的同名变量
    if _index is None:
        _index = ...                 # 只在第一次调用时建索引，之后直接用
```

⚠️ 全局变量是函数的“隐藏输入”：参数里看不到，却会影响结果。Day 7 评测时，每道题开始前都要把 `assistant.last_input_tokens` 清零，否则上一题的值会带到下一题（Day 7）。

### 装饰器 `@` 👀　Day 3
在函数上面加一行 `@xxx(...)`，意思是：函数定义完之后，**顺手交给 xxx 处理一下**。

```python
@tool("在文档里搜索关键词", keyword=("string", "要搜的词"))
def grep(keyword): ...
```

这里 `tool` 把 `grep` 登记进 `TOOLS`，再生成一份说明书放进 `TOOL_SCHEMAS`。
只需要会**用**（在函数上面加一行），不用会**写**装饰器本身。

---

## 5. 推导式：for 循环的简写 👀　Day 2–3

### 列表推导式
```python
names = [p.name for p in entries if p.name != "images"]
```

等价于：

```python
names = []
for p in entries:
    if p.name != "images":
        names.append(p.name)
```

### 字典推导式
```python
{name: {"type": t, "description": d} for name, (t, d) in params.items()}
```

`.items()` 会同时给出“键”和“值”。

### 排序 `sorted` 👀　Day 4
```python
sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:top_k]
```
拆开读：
- `range(len(chunks))`：所有段的下标 0, 1, 2, …
- `key=lambda i: scores[i]`：按每个下标对应的分数来排
- `reverse=True`：从大到小（不写就是从小到大）
- `[:top_k]`：只要前 top_k 个

---

## 6. 出错处理

### try / except：出错不崩溃 👀　Day 3
```python
try:
    return str(TOOLS[name](**args))           # 先试着执行
except Exception as e:
    return f"工具执行出错：{e}"                  # 出错了就把错误变成文字
```

### raise：主动报错 👀　Day 3
```python
raise FileNotFoundError(f"文件不存在：{path}")   # toolbox.py
```

工具里遇到问题就 `raise`，外面的 `try / except` 会接住它，变成文字交给模型。

```python
raise NotImplementedError("TODO 1 还没写")      # Day 6：占位，表示“这里还没实现”，跑到这里就停下
```

---

## 7. 对象：用 `.` 一层层往下取 ✍️　Day 1

API 返回的是对象，用 `.字段名` 取值，遇到列表就用 `[0]`：

```python
response.choices[0].message.content      # 回复文字
response.choices[0].message.tool_calls   # 工具调用（Day 3）
call.function.name                       # 工具名（Day 3）
```

不知道有哪些字段？**用 `--debug` 把它原样打印出来看。**

```python
message.model_dump(exclude_none=True)    # 把对象转成 dict，并去掉值为 None 的字段
```

---

## 8. 文件结构和导入 👀

```python
import json                       # 导入整个模块，用的时候写 json.loads(...)
from llm import chat              # 只导入其中一个函数，直接写 chat(...)
from toolbox import TOOLS, TOOL_SCHEMAS
```

```python
if __name__ == "__main__":
    ...
```

这段代码只在**直接运行这个文件**时执行，被别的文件 import 时不执行。
所以 `python src/llm.py` 会测试一次调用，而 `assistant.py` 导入 llm 时不会触发它。

---

## 9. 项目里用到的库

| 库 | 写法 | 作用 | 首次出现 |
|---|---|---|---|
| `os` | `os.environ["DEEPSEEK_API_KEY"]` | 读环境变量 | Day 1 |
| `dotenv` | `load_dotenv()` | 把 `.env` 里的内容读进环境变量 | Day 1 |
| `openai` | `client.chat.completions.create(...)` | 调用模型 | Day 1 |
| `json` | `json.dumps(对象, ensure_ascii=False, indent=2)` | 对象 → 好看的 JSON 字符串（打印用） | Day 1 |
| `json` | `json.loads(字符串)` | JSON 字符串 → dict | Day 3 |
| `argparse` | `parser.add_argument("--debug", action="store_true")` | 读命令行参数 | Day 1 |
| `argparse` | `mode = parser.add_mutually_exclusive_group()` | 一组开关只能选一个，比如 `--plan` 和 `--reflect` | Day 6 |
| `re` | `re.compile(r"Action:\s*(\w+)\[(.*?)\]")` | 正则：按规则在文字里找东西 | Day 2 |
| `re` | `match.group(1)` | 取正则里第 1 个括号匹配到的内容 | Day 2 |
| `pathlib` | `Path(__file__).resolve().parent` | 当前文件所在的目录 | Day 2 |
| `pathlib` | `DOCS_ROOT / "chapter4"` | 用 `/` 拼接路径 | Day 2 |
| `pathlib` | `path.read_text(encoding="utf-8")` | 读整个文件 | Day 2 |
| `inspect` | `inspect.signature(func)` | 读函数有哪些参数、有没有默认值 | Day 3 |
| `rank_bm25` | `BM25Okapi(分好词的段落列表)` | 建 BM25 索引 | Day 4 |
| `rank_bm25` | `bm25.get_scores(分好词的问题)` | 给每一段打相关度分数，返回一个列表 | Day 4 |
| `re` | `re.findall(规则, 文本)` | 找出所有匹配的片段，返回 list | Day 4 |
| `json` | `json.loads(path.read_text(encoding="utf-8"))` ✍️ | 读 JSON 文件 → dict | Day 5 |
| `json` | `path.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")` ✍️ | dict → 写进 JSON 文件。`ensure_ascii=False` 中文原样保存，`indent=2` 分行好读 | Day 5 |
| `pathlib` | `path.exists()` | 文件在不在，True / False | Day 5 |

---

## 常见报错

| 报错 | 意思 | 遇到过的情况 |
|---|---|---|
| `IndentationError` | 缩进对不上 | Day 1：删 `#` 时多删了一个空格 |
| `TypeError: 'NoneType' ...` | 对 `None` 做了不能做的操作 | 忘了给变量赋值，它还是 `None` |
| `KeyError` | dict 里没有这个键 | Day 3：副本找不到 `.env`，`os.environ["DEEPSEEK_API_KEY"]` 取不到 |
| `AttributeError: 'NoneType' object has no attribute 'strip'` | 对 `None` 调用了方法 | `message.content` 是 `None` 时直接 `.strip()` |
| `BadRequestError: 400` | API 不接受这个请求，问题出在你发的内容 | Day 3：`role: "tool"` 前面没有带 `tool_calls` 的消息 |
| `SyntaxError: invalid syntax`（常常提示 `Perhaps you forgot a comma?`） | 语法写错了，程序一行都没运行 | Day 5：`@tool(...)` 里字符串和下一个参数之间少了逗号 |
| `RecursionError: maximum recursion depth exceeded` | 函数自己调自己，停不下来 | Day 5：工具函数和导入的函数同名，调用的其实是自己 |
| `SyntaxError: invalid character '：'` | 中文标点出现在了代码里 | Day 6：`"""` 没写结尾，后面的中文全被当成代码读 |
| `NotImplementedError` | 这里还没实现 | Day 6：TODO 没写完，或者写完了忘记删 `raise` 那一行 |
