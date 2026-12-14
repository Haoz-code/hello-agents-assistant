"""Day 6：项目的总入口，三种范式任选一种。

用法：
  python src/app.py "问题"              ReAct（和 assistant.py 一样，走一步看一步）
  python src/app.py --plan "任务"       Plan-and-Solve：先列计划，再逐步执行
  python src/app.py --reflect "问题"    Reflection：答完先检查，有问题就改
"""
import argparse

from assistant import run_agent
from planner import plan_and_solve
from reflection import answer_with_reflection

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("task", help="问题或任务")
    mode = parser.add_mutually_exclusive_group()      # 两个开关只能选一个
    mode.add_argument("--plan", action="store_true", help="先规划再执行")
    mode.add_argument("--reflect", action="store_true", help="答完先检查再输出")
    args = parser.parse_args()

    if args.plan:
        answer = plan_and_solve(args.task)
    elif args.reflect:
        answer = answer_with_reflection(args.task)
    else:
        answer = run_agent(args.task)

    print(f"\n══════ 最终答案 ══════\n{answer}\n")
