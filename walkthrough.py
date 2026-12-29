"""把同一问题交给旧检索器、实体定位和图检索。可选本地大模型实跑。"""
import argparse
from agent import Agent
from evaluate import DEMOS
from graph import DATA, rows
from local_model import MODEL


def compare(agent):
    """固定相同笔记和前四条上限，只改变查找来源的方式。"""
    cases = rows(DATA / "multihop.csv")
    counts = [0, 0, 0]
    print("\n跨章节题的来源覆盖实验（不调用模型）")
    print("编号   TF-IDF 前4   只定位实体   沿图补查   补读的笔记")
    for case in cases:
        q = case["question"]
        old = [key for key, score in agent.g.baseline.search(q, 4)]
        seeds = agent.g.lookup(q)[:4]
        expanded = agent.run(q, False)["ids"][:4]
        # 标注只在三组检索全部结束后用于计分。
        required = set(case["required"].split())
        hits = [required.issubset(found) for found in (old, seeds, expanded)]
        counts = [n + int(hit) for n, hit in zip(counts, hits)]
        added = " ".join(k for k in expanded if k not in seeds) or "无"
        cells = ["齐全" if hit else "缺失" for hit in hits]
        print(f"{case['case']}      {cells[0]}         {cells[1]}         {cells[2]}      {added}")
    print("找齐全部来源的题数（按上表顺序）  " + "    ".join(f"{n}/{len(cases)}" for n in counts))
    print("仅统计本组题的来源覆盖。判断答案是否正确，还需要阅读原文。")
    return counts


def walk(question, live=False):
    agent = Agent()
    if live and not MODEL.installed():
        print("本机未检测到模型，使用本地原文摘录。")
    result = agent.run(question, live and MODEL.installed())
    def describe(keys):
        return "  ".join(k + " " + agent.g.labels[k] for k in keys) or "无"
    print("问题  " + question)
    print("旧版 TF-IDF 前 3 条  " + describe([k for k, _ in result["baseline"]]))
    print("直接定位的概念  " + describe(agent.g.lookup(question)))
    print("\n本次执行  " + result["model"])
    for n, step in enumerate(result["steps"], 1):
        print(f"  {n}. {step['name']}  {step['info']}")
    for d in result["decisions"]:
        print("模型建议  " + d["choice"] + "    实际操作  " +
              ("补查" if d["action"] == "expand" else "作答") +
              ("（覆盖检查发现遗漏）" if d["guard"] else ""))
    for warning in result["warnings"]:
        print(warning)
    print("\n" + result["answer"])
    if live and result["status"] == "generated":
        print("\n核对原文")
        for s in result["sources"]:
            print(f"[{s['id']}] {s['text']}")
    compare(agent)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", default=DEMOS[0])
    parser.add_argument("--live", action="store_true", help="启用本地模型")
    args = parser.parse_args()
    walk(args.question, args.live)

