"""Day 5：记忆与上下文管理。

Day 1 到 Day 4 反复出现同一个问题：步数一多，messages 越堆越长，每一步都要把全部历史重发一遍，越来越贵。
这个文件提供三种办法：

短期记忆（管理 messages，也就是“上下文”）
  1. clear_old_tool_results：旧的工具结果换成一句占位说明。不调用模型，几乎零成本
  2. compress_history：对话太长时，用模型把早期对话压缩成一段摘要
长期记忆（存在文件里，程序退出也不会丢）
  3. memory.json：记住用户的学习进度、偏好、没掌握的概念，下次启动时放进 system prompt
"""
import json
from pathlib import Path

from llm import chat

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MEMORY_FILE = PROJECT_ROOT / "memory.json"

KEEP_TOOL_RESULTS = 6          # 只保留最近几条工具结果的原文。原来是 3：模型一步常调两个工具，3 条只够一两步，会反复重读（见 NOTES Day 5）
COMPRESS_AT_TOKENS = 8000      # 上一次请求的输入超过多少 tokens，就压缩历史
KEEP_RECENT_TURNS = 2          # 压缩时，最近几轮对话保留原样

PLACEHOLDER = "[这条工具结果比较旧，已省略以节省上下文。需要的话可以重新调用工具获取]"
SUMMARY_MARK = "\n\n【之前对话的摘要】\n"


# ───────────────────── 短期记忆 1：清理旧的工具结果 ─────────────────────

def _call_descriptions(messages):
    """建一张表：tool_call_id → "工具名(参数)"。

    tool 消息里只有 tool_call_id，工具名和参数在它前面那条 assistant 消息的 tool_calls 里。
    每个 call 长这样（就是 model_dump 之后的 dict）：
        {"id": "call_abc", "type": "function",
         "function": {"name": "read_file", "arguments": "{\"path\": \"...\", \"start_line\": 583}"}}
    """
    descriptions = {}
    # TODO 5：遍历 messages，找出 role 是 "assistant" 的消息，
    #         再遍历它的 tool_calls，把 call["id"] 作为键、f"{工具名}({参数})" 作为值放进 descriptions。
    # 提示：① 有的 assistant 消息没有 tool_calls（最终答案），用 m.get("tool_calls", []) 取，取不到就是空列表
    #       ② 工具名是 call["function"]["name"]，参数是 call["function"]["arguments"]
    #       ③ _to_transcript 函数里有几乎一样的写法，可以参考。一共 4 行。
    for m in messages:
        if m["role"] == "assistant":
            for call in m.get("tool_calls", []):
                descriptions[call["id"]] = f"{call['function']['name']}({call['function']['arguments']})"
    return descriptions


def clear_old_tool_results(messages, keep_last=KEEP_TOOL_RESULTS):
    """只保留最近 keep_last 条工具结果的原文，更早的换成 PLACEHOLDER。

    注意：只改 content，tool_call_id 不动，所以 tool_calls 和 tool 的配对关系不会被破坏（Day 3）。
    直接修改传进来的 messages，返回这次一共省掉了多少字。
    """
    # TODO 1：找出所有工具结果的下标，放进 tool_indexes。
    # 提示：用 enumerate(messages) 同时拿到下标 i 和消息 m（速查表第 3 节）；
    #       m["role"] == "tool" 的就是工具结果，把 i 追加进列表。一共 3 行。
    tool_indexes = []
    for i, m in enumerate(messages):
        if m["role"] == "tool":
            tool_indexes.append(i)

    old_indexes = tool_indexes[:-keep_last] if keep_last > 0 else tool_indexes

    descriptions = _call_descriptions(messages)   # Day 5 改进：占位说明里写上原来是哪次调用

    saved = 0 # 记录省掉了多少字
    for i in old_indexes:
        content = messages[i]["content"]
        if content.startswith(PLACEHOLDER):      # 之前已经清理过了
            continue
        # TODO 2：把这条工具结果换成占位说明，并记下省掉了多少字。
        # 提示：① saved 加上原文的长度 len(content)
        #       ② 把 messages[i]["content"] 改成 f"{PLACEHOLDER}（原文 {len(content)} 字）"
        #       一共 2 行。
        saved += len(content)
        # 第一版：f"{PLACEHOLDER}（原文 {len(content)} 字）"
        # 改成写上工具名和参数，本想减少重读。实测（KEEP=3，各跑 6 次）：重读反而从 10 次变成 21 次。
        # 模型重读不是因为不知道读过，而是原文没了；真正有效的是 KEEP 从 3 调到 6。这里保留新版，调试时更好读
        call = descriptions.get(messages[i]["tool_call_id"], "未知调用")[:120]   # 参数可能很长（比如 write_note 的 content），截断
        messages[i]["content"] = f"{PLACEHOLDER}（这是 {call} 的结果，原文 {len(content)} 字）"
    return saved


# ───────────────────── 短期记忆 2：把早期对话压缩成摘要 ─────────────────────

SUMMARY_PROMPT = """你负责把一段“用户和学习助手的对话记录”压缩成摘要，供助手之后继续对话时参考。
必须保留：
- 用户问过哪些问题、表达过哪些偏好
- 已经得出的结论，以及它们的出处（文件路径#小节标题）
- 还没解决的问题
可以丢掉：工具调用的过程细节、重复的内容。
用中文要点列出，不超过 300 字。"""


def _to_transcript(messages):
    """把 messages 转成一段人能读的文字记录，交给模型去总结。"""
    lines = []
    for m in messages:
        role = m["role"]
        if role == "user":
            lines.append(f"用户：{m['content']}")
        elif role == "assistant":
            if m.get("content"):
                lines.append(f"助手：{m['content']}")
            for call in m.get("tool_calls", []):
                lines.append(f"助手调用工具：{call['function']['name']}({call['function']['arguments']})")
        elif role == "tool":
            lines.append(f"工具结果：{m['content'][:200]}")     # 工具结果太长，只留开头
    return "\n".join(lines)


def compress_history(messages, keep_recent_turns=KEEP_RECENT_TURNS):
    """把早期对话压缩成摘要，放进 system 消息；最近 keep_recent_turns 轮保留原样。返回新的 messages。

    切分点只能选在 user 消息前面：
    这样不会把一对 tool_calls / tool 消息从中间切开，否则 API 会报 400（Day 3 破坏实验 1）。
    """
    user_indexes = [i for i, m in enumerate(messages) if m["role"] == "user" and i > 0] #返回类型是 list
    #只是标记了用户消息的下标，且不包括 system 消息（i > 0）
    if len(user_indexes) <= keep_recent_turns:      # 对话还不够长，没有“早期”可压缩
        return messages

    cut = user_indexes[-keep_recent_turns]          # 从倒数第 keep_recent_turns 个用户提问开始保留
    old, recent = messages[1:cut], messages[cut:]

    # 之前已经有摘要的话，要和这次的合并，否则第二次压缩会把第一次的摘要丢掉
    base_prompt, _, old_summary = messages[0]["content"].partition(SUMMARY_MARK) #partition是字符串方法，返回一个三元组，分别是分隔符前的内容、分隔符本身、分隔符后的内容
    transcript = _to_transcript(old) #把旧对话转成文字记录
    if old_summary:
        transcript = f"（更早的摘要）\n{old_summary}\n\n（之后的对话）\n{transcript}"

    response = chat([
        {"role": "system", "content": SUMMARY_PROMPT},
        {"role": "user", "content": transcript},
    ])
    summary = response.choices[0].message.content.strip()

    new_system = {"role": "system", "content": base_prompt + SUMMARY_MARK + summary}
    return [new_system] + recent


# ───────────────────── 长期记忆：memory.json ─────────────────────

def load_memory(): #
    """读取长期记忆，返回一个 dict。文件不存在就返回空 dict。"""
    if not MEMORY_FILE.exists():
        return {}
    # TODO 3：读出 memory.json 的文字，再用 json.loads 转成 dict 返回。
    # 提示：读文件用 MEMORY_FILE.read_text(encoding="utf-8")（toolbox.py 的 read_file 里用过）。一共 1 行。
    return json.loads(MEMORY_FILE.read_text(encoding="utf-8")) if MEMORY_FILE.exists() else {}


def save_memory(memory):
    """把长期记忆（一个 dict）写回 memory.json。"""
    # TODO 4：用 json.dumps 把 dict 转成文字，再写进 memory.json。
    # 提示：json.dumps(memory, ensure_ascii=False, indent=2)：ensure_ascii=False 让中文原样保存，indent=2 让它分行好读。
    #       写文件用 MEMORY_FILE.write_text(文字, encoding="utf-8")（toolbox.py 的 write_note 里用过）。一共 1 行。
    MEMORY_FILE.write_text(json.dumps(memory, ensure_ascii=False, indent=2), encoding="utf-8")

def memory_as_text():
    """把长期记忆整理成几行文字，用来放进 system prompt。没有记忆就返回空字符串。"""
    memory = load_memory()
    if not memory:
        return ""
    lines = [f"- {key}：{value}" for key, value in memory.items()]
    return "\n\n【你记得的关于这位用户的信息】\n" + "\n".join(lines)
