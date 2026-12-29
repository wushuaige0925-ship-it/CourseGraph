"""检索评估和真实演示导出。gold 只在检索完成后参与打分。"""
import argparse,json,sys
from agent import Agent
from graph import Graph,DATA,ROOT,rows
DEMOS=[
    'BFS 和 DFS 依赖的结构分别按什么顺序取出元素？',
    '广度优先搜索为什么适合用队列？',
    '容量为 2，依次访问 A、B、A、C，LRU 和 FIFO 分别淘汰谁？',
    '这门课的 LRU 实验必须使用哪种编程语言？',
    '二分查找需要什么前提？',
    '打印请求怎样才能按提交先后依次执行？',
]
def evaluate():
    a=Agent()
    report=[]
    for item in rows(DATA/'questions.csv')+rows(DATA/'multihop.csv'):
        q=item['question']
        r=a.run(q,False)
        needed=item.get('gold_id',item.get('required','')).split()
        top=[x[0] for x in r['baseline']]
        top4=[x[0] for x in a.g.baseline.search(q,4)]
        def covered(ids):return set(needed).issubset(ids) if needed else None
        report.append(dict(case=item['case'],q=q,gold=needed,old=top,ids=r['ids'],
            baseline_hit=covered(top),old4=top4,hit4=covered(top4),graph_hit=covered(r['ids'][:4]),refused=r['status']=='refused'))
    summary={}
    for name,cases in [('single',[v for v in report if len(v['gold'])==1]),
                       ('multi',[v for v in report if len(v['gold'])>1]),
                       ('unknown',[v for v in report if not v['gold']])]:
        summary[name]=dict(n=len(cases),baseline=sum(v['baseline_hit']==True for v in cases),
             budget4=sum(v['hit4']==True for v in cases),graph=sum(v['graph_hit']==True for v in cases),refused=sum(v['refused'] for v in cases))
    return dict(summary=summary,cases=report)

def export(use_llm=True):
    a=Agent();records=[]
    for q in DEMOS:
        r=a.run(q,use_llm)
        print(r['status'],r['elapsed'],r['answer'],r['decisions'],r['warnings'],flush=True)
        records.append(r)
    results=evaluate()
    for name,content in [('metrics',results),('examples',records)]:
        (ROOT/'reports'/(name+'.json')).write_text(json.dumps(content,ensure_ascii=False,indent=2),encoding='utf-8')
    return records

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--demo',action='store_true')
    p.add_argument('--offline',action='store_true')
    opts=p.parse_args()
    if opts.demo:export(not opts.offline)
    else:
        r=evaluate()
        print(json.dumps(r,ensure_ascii=False,indent=2))
        (ROOT/'reports/metrics.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
