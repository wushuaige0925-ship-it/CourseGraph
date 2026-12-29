"""从本地真实运行记录打包一个无需安装的交互式回放。"""
from server import get_data
from graph import ROOT
import json
def build():
    def read(name):return (ROOT/'web'/name).read_text(encoding='utf-8-sig')
    data=get_data();data['live']=False
    if not data['examples']:raise ValueError('请先执行 python evaluate.py --demo')
    for record in data['examples']:
        current={n['id']:n for n in data['graph']['notes']}
        if any(s!=current.get(s['id']) for s in record['sources']):
            raise ValueError('原文与演示不一致，请重新生成样例')
    serialized=json.dumps(data,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e')
    html=read('index.html').replace('<link rel="stylesheet" href="style.css">','<style>'+read('style.css')+'</style>')
    html=html.replace('<script src="app.js"></script>','<script>window.COURSE_DEMO='+serialized+';</script><script>'+read('app.js')+'</script>')
    (ROOT/'课程问答演示.html').write_text(html,encoding='utf-8')
if __name__=='__main__':build()

