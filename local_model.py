"""按需启动一次推理进程。模型只接收问题、候选目录及已检索的笔记。"""
import json, os, subprocess, queue, threading, shutil, atexit, time
from pathlib import Path
from download_model import TARGET, SIZE
ROOT=Path(__file__).resolve().parent

class LocalQwen:
    def __init__(self):
        self.process=None
        self.lock=threading.Lock()
        self.err=''
        self.last=0
        atexit.register(self.close)

    def installed(self):
        return bool(shutil.which('node') and TARGET.is_file() and TARGET.stat().st_size==SIZE and
                    (ROOT/'runtime/node_modules/node-llama-cpp/dist/index.js').exists())

    def close(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
        self.process=None

    def _open(self):
        if not self.installed():raise RuntimeError('本机缺少 Qwen 模型或 Node 推理组件')
        child=subprocess.Popen(['node',str(ROOT/'runtime_worker.mjs')],cwd=ROOT,encoding='utf-8',errors='replace',text=True,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        self.process=child
        self.messages=q=queue.Queue()
        def listen():
            last=[]
            for s in child.stdout:
                if s.startswith('COURSEGRAPH '):
                    try:q.put(json.loads(s[12:]))
                    except ValueError:q.put({'error':'模型输出异常'})
                else:last=(last+[s.rstrip()])[-16:]
            q.put({'error':'本地模型进程退出：'+' '.join(last)[:800]})
        threading.Thread(target=listen,daemon=True).start()

    def call(self,system,question,choices=None,limit=180):
        with self.lock:
            try:
                if not self.process or self.process.poll() is not None:self._open()
                obj=dict(system=system,question=question,choices=choices,limit=limit)
                self.process.stdin.write(json.dumps(obj,ensure_ascii=False)+'\n')
                self.process.stdin.flush()
                ret=self.messages.get(timeout=95)
                if 'error' in ret:raise RuntimeError(ret['error'])
                self.last=time.monotonic()
                return ret['text']
            except Exception as error:
                self.close()
                self.err=str(error) or '模型响应超时'
                raise RuntimeError(self.err) from error
MODEL=LocalQwen()

