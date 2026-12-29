"""本地检索与引用核验。仅使用 Python 标准库，不调用模型。"""
import csv
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def rows(file):
    with (ROOT / file).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def terms(text):
    result = []
    for chunk in re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]+", text.lower()):
        if chunk.isascii():
            result.append(chunk)
        else:
            result.extend(chunk)
            result.extend(chunk[i:i+2] for i in range(len(chunk)-1))
    return Counter(result)

class Retriever:
    def __init__(self, notes):
        self.ids = [n["id"] for n in notes]
        if not all(self.ids) or len(set(self.ids)) != len(notes):
            raise ValueError("笔记编号应唯一且非空")
        docs = [terms(n["section"] + " " + n["text"]) for n in notes]
        df = Counter(k for doc in docs for k in doc)
        self.idf = {k: 1 + math.log((len(docs)+1)/(freq+1)) for k, freq in df.items()}
        self.vectors = [self.unit(d) for d in docs]
        self.snapshot = {n["id"]:(n["section"],n["text"]) for n in notes}

    def unit(self, counts):
        weights = {k:(1+math.log(v))*self.idf[k] for k,v in counts.items() if k in self.idf}
        norm = math.sqrt(sum(w*w for w in weights.values())) or 1
        return {k:w/norm for k,w in weights.items()}

    def search(self, question, k=3):
        q = self.unit(terms(question))
        scores = [sum(v*doc.get(x,0) for x,v in q.items()) for doc in self.vectors]
        return [(self.ids[i], round(scores[i],5)) for i in sorted(range(len(scores)), key=lambda i:-scores[i])[:k] if scores[i]>0]

    def cite(self, search_results, current_notes):
        current = {n["id"]:(n["section"],n["text"]) for n in current_notes}
        if len(current)!=len(current_notes) or self.snapshot != current:
            raise ValueError("笔记内容或编号已改变，请重建索引")
        return [{"id":key, "section":current[key][0], "text":current[key][1]} for key,_ in search_results]

def verify():
    notes = rows("notes.csv")
    data = rows("questions.csv")
    index = Retriever(notes)
    results = []
    for case in data:
        ranked = index.search(case["question"])
        ids = [key for key,_ in ranked]
        gold = case["gold_id"]
        results.append({"case":case["case"], "question":case["question"], "gold":gold,
                        "ranked":ranked,"hit_at_3":(gold in ids if gold else None)})
    known = [c for c in results if c['gold']]
    unknown = [c for c in results if not c['gold']]
    # 反例：交换两行后，旧索引仍应指向原来的知识点。
    swapped = [dict(n) for n in notes]
    i,j=index.ids.index("S11"),index.ids.index("S12")
    swapped[i],swapped[j] = swapped[j],swapped[i]
    demo = next(item for item in results if item['case']=='R08')
    hit = demo["ranked"][0]
    wrong = swapped[index.ids.index(hit[0])]["id"]
    fixed = index.cite([hit],swapped)[0]["id"]
    assert hit[0] == 'S11' and wrong == 'S12' and fixed == 'S11'
    edit=[dict(n) for n in notes]
    edit[0]["text"] += "修改"
    try:
        index.cite([hit],edit)
    except ValueError:
        changed=True
    else:
        raise AssertionError("未检测出笔记修改")
    return {"hit_at_3":sum(c["hit_at_3"] for c in known), "known_total":len(known),
            "out_of_scope_not_scored":len(unknown),
            "swap_test":{"row_lookup":wrong,"id_lookup":fixed},"stale_index_blocked":changed,
            "details":results}
if __name__=="__main__":
    if len(sys.argv)>1:
        doc=rows("notes.csv")
        ir=Retriever(doc)
        hits=ir.search(" ".join(sys.argv[1:]))
        out=ir.cite(hits,doc)
    else:
        out=verify()
    print(json.dumps(out, ensure_ascii=False, indent=2))

