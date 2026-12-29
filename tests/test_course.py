import unittest,tempfile,shutil,sys
from pathlib import Path
from graph import Graph,DATA,rows,extra_notes
from agent import Agent,align_sources
from evaluate import evaluate,DEMOS

class Stub:
    def __init__(self,*responses):
        self.responses=iter(responses)
    def call(self,*args,**kwargs):return next(self.responses)
class Failed:
    def call(self,*a):raise RuntimeError('offline')

class CourseTests(unittest.TestCase):
    def setUp(self):
        self.g=Graph();self.a=Agent(self.g)
    def query(self,q):return self.a.run(q,False)
    def test_original_hits(self):
        for case in rows(DATA/'questions.csv')[:8]:
            r=self.query(case['question'])
            self.assertIn(case['gold_id'],r['ids'])
            self.assertNotEqual(r['status'],'refused')
    def test_unknown(self):
        for case in rows(DATA/'questions.csv')[8:]:
            self.assertEqual(self.query(case['question'])['status'],'refused')
    def test_evidence_required(self):
        for case in rows(DATA/'multihop.csv'):
            r=self.query(case['question'])
            self.assertTrue(set(case['required'].split()).issubset(r['ids'][:4]),case['case'])
    def test_edges(self):
        for e in self.g.edges:
            self.assertIn(e['anchor'],self.g.docs[e['src']]['text'])
            self.assertIn(e['dst'],self.g.labels)
    def test_graph_traversal(self):
        r=self.query(DEMOS[0])
        self.assertIn('expand',[s['tool'] for s in r['steps']])
        self.assertEqual(set(r['ids']),{'S07','S08','S04','S03'})
    def test_model_guard(self):
        # 模拟控制器错误停查，覆盖检查必须补读队列定义。
        r=Agent(self.g,Stub('作答','BFS 使用队列，队列先进先出。[S07][S04]')).run('BFS 用的结构有什么特点？')
        self.assertTrue(r['decisions'][0]['guard'])
        self.assertIn('S04',r['ids'])
    def test_actual_route_changes(self):
        for choice,read in [('作答',False),('补查',True)]:
            r=Agent(self.g,Stub(choice,'二分查找需要有序数据。[S05]')).run('二分查找的前提？')
            self.assertEqual('S01' in r['ids'],read)
    def test_bad_citation(self):
        r=Agent(self.g,Stub('伪造引用。[S99]')).run('队列')
        self.assertEqual(r['status'],'extract')
        self.assertNotIn('S99',r['answer'])
    def test_cache(self):
        self.assertIn('LRU 按顺序淘汰 B',self.query(DEMOS[2])['answer'])
        self.assertIn('FIFO 按顺序淘汰 A',self.query(DEMOS[2])['answer'])
        self.assertEqual(2,self.query(DEMOS[2].replace('A、B、A','A、B、B'))['answer'].count('淘汰 A。'))
    def test_no_network_fallback(self):
        r=Agent(self.g,Failed()).run('队列')
        self.assertEqual(r['status'],'extract')
        self.assertTrue(r['warnings'])
    def test_note_growth(self):
        with tempfile.TemporaryDirectory() as temp:
            for file in ['notes.csv','concepts.json','links.csv']:shutil.copy(DATA/file,temp)
            p=Path(temp)/'extra.md'
            p.write_text('## X21 新主题\n用[[队列]]处理到达事件。',encoding='utf-8')
            g=Graph(temp)
            self.assertEqual(Agent(g).run('新主题依赖的结构是什么',False)['ids'],['X21','S04'])
            p.write_text('## X22 新主题\n[[不存在的主题]]',encoding='utf-8')
            with self.assertRaises(ValueError):Graph(temp)
    def test_counterexample(self):
        self.assertFalse(align_sources('二分查找仅适用于升序数组。[S05]',['S05'],self.g))
    def test_empty(self):
        for q in ['   ','a'*401]:
            with self.assertRaises(ValueError):self.query(q)
    def test_multilingual(self):
        self.assertIn('S07',self.g.mentions('广搜'))
        self.assertIn('S08',self.g.mentions('ｄｆｓ'))
    def test_order(self):
        answer=self.g.baseline.search('LRU')
        swapped=list(reversed(rows(DATA/'notes.csv')))
        self.assertEqual('S11',self.g.baseline.cite(answer,swapped)[0]['id'])
        swapped[0]['text']+='changed'
        with self.assertRaises(ValueError):self.g.baseline.cite(answer,swapped)

if __name__=='__main__':unittest.main()

