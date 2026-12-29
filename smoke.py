"""调用真实本地模型，记录原始响应；不把引用通过当作答案正确。"""
import json,time
from evaluate import Agent,DATA,rows,ROOT
from local_model import MODEL
if __name__=='__main__':
    if not MODEL.installed():raise SystemExit('需要先安装本地模型。')
    a=Agent();results=[]
    for sample in rows(DATA/'questions.csv')+rows(DATA/'multihop.csv'):
        r=a.run(sample['question'])
        print(sample['case'],r['status'],r['ids'],r['answer'],flush=True)
        results.append(dict(case=sample['case'],**r))
        (ROOT/'reports'/'model_runs.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')

