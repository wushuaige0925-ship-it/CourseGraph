"""本机学习界面。只读当前项目下的静态文件和内存中的知识图谱。"""
import argparse, json, threading, webbrowser, sys, time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse
from graph import Graph,ROOT
from agent import Agent
from local_model import MODEL
from evaluate import DEMOS,evaluate
STATIC={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),'/app.js':('app.js','text/javascript')}
gate=threading.BoundedSemaphore(1)
last_request=time.monotonic()

def get_data():
    examples=ROOT/'reports'/'examples.json'
    graph=Graph()
    records=json.loads(examples.read_text(encoding='utf-8-sig')) if examples.exists() else []
    if any(graph.docs.get(n['id'])!=n for record in records for n in record['sources']):records=[]
    return dict(graph=graph.dump(),examples=records,
                demos=DEMOS,metrics=evaluate(),local=MODEL.installed(),live=True)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,status,content,mime='application/json'):
        data=content if isinstance(content,bytes) else json.dumps(content,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(data)
    def local(self):
        global last_request
        last_request=time.monotonic()
        port=self.server.server_port
        host=self.headers.get('host','')
        return host in ('127.0.0.1:'+str(port),'localhost:'+str(port)) and self.headers.get('Origin','http://'+host)=='http://'+host
    def do_GET(self):
        if not self.local():return self.reply(403,{'error':'仅限本机访问'})
        route=urlparse(self.path).path
        if route in STATIC:
            file,typ=STATIC[route]
            return self.reply(200,(ROOT/'web'/file).read_bytes(),typ)
        if route=='/api/info':
            try:return self.reply(200,get_data())
            except Exception as e:return self.reply(400,dict(error=str(e)))
        return self.reply(404,dict(error='未找到页面'))
    def do_POST(self):
        if not self.local() or self.path!='/api/ask':return self.reply(403,dict(error='仅限本机接口'))
        if not gate.acquire(False):return self.reply(429,dict(error='另一个问题正在处理，请稍等。'))
        try:
            n=int(self.headers.get('Content-Length',0))
            if n<1 or n>5000 or self.headers.get_content_type()!='application/json':raise ValueError('请输入简短问题')
            args=json.loads(self.rfile.read(n))
            q=args['question']
            if not isinstance(q,str):raise ValueError('需要文本问题')
            r=Agent().run(q,args.get('use_llm',True) is True and MODEL.installed())
            return self.reply(200,r)
        except (ValueError,KeyError,TypeError) as e:self.reply(400,dict(error=str(e)))
        except (ConnectionError,OSError):return
        finally:gate.release()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--open',action='store_true')
    p.add_argument('--preview',action='store_true',help='Stop after 90 minutes of inactivity')
    p.add_argument('--port',type=int,default=8776)
    p.add_argument('--ask')
    p.add_argument('--offline',action='store_true')
    o=p.parse_args()
    if o.ask:
        print(json.dumps(Agent().run(o.ask,not o.offline),ensure_ascii=False,indent=2));sys.exit()
    try:server=ThreadingHTTPServer(('127.0.0.1',o.port),Handler)
    except OSError:
        if not o.open:raise
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    url='http://127.0.0.1:'+str(server.server_port)+'/'
    print('CourseGraph   '+url+'   Ctrl+C to stop',flush=True)
    def idle():
        while True:
            time.sleep(45)
            if not gate.acquire(False):continue
            try:
                if MODEL.process and time.monotonic()-MODEL.last>600: MODEL.close()
                if o.preview and time.monotonic()-last_request>5400:
                    server.shutdown()
                    return
            finally:gate.release()
    threading.Thread(target=idle,daemon=True).start()
    if o.open: webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close(); MODEL.close()
