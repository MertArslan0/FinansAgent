"""Local-only synthetic browser demo. Run: python demo.py"""
import argparse,json,webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from agent import aggregate,subset,total,monthname,tl
from anomalies import review,summary
from demo_data import sample_rows
from llm_agent import run,settings
ROWS=sample_rows()
MONTHS=sorted({r['EKSTRE_TARIHI'][:7] for r in ROWS},reverse=True)
EVAL=Path(__file__).with_name('evaluation.json')
def state(period):
    if period not in MONTHS+['all']:period=MONTHS[0]
    part=subset(ROWS,period)
    return {'period':period,'months':MONTHS,'total':tl(total(part)),'count':len(part),
        'categories':[{'name':n,'value':float(v),'label':tl(v)} for n,v in aggregate(part,'KATEGORI')],
        'flags':review(ROWS,period),'rows':part,'summary':summary(review(ROWS,period)),
        'llm_available':bool(settings()['GEMINI_API_KEY'])}
class Handler(BaseHTTPRequestHandler):
    def send_json(self,obj,status=200):
        b=json.dumps(obj,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if self.path=='/':
            b=Path(__file__).with_name('web').joinpath('index.html').read_bytes()
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(b)
        elif self.path=='/api/state':self.send_json(state(MONTHS[0]))
        elif self.path=='/api/eval':
            self.send_json(json.loads(EVAL.read_text()) if EVAL.exists() else {'error':'Önce python evaluate.py çalıştır.'})
        else:self.send_error(404)
    def do_POST(self):
        # Only localhost UI; reject cross-origin posts. No private DB or Outlook access.
        if self.headers.get('Origin') not in (None,f'http://{self.headers.get("Host")}'):return self.send_json({'error':'Origin'},403)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=8192:return self.send_json({'error':'Bad size'},400)
            b=json.loads(self.rfile.read(size));p=b.get('period')
            if p not in MONTHS+['all']:p=MONTHS[0]
            if self.path=='/api/state':return self.send_json(state(p))
            if self.path=='/api/ask':
                q=b.get('query')
                if not isinstance(q,str) or not q.strip():return self.send_json({'error':'Soru girin'},400)
                answer=run(q,ROWS,p,cloud=b.get('cloud') is True)
                answer['state']=state(answer['period'] or p)
                return self.send_json(answer)
            return self.send_json({'error':'Not found'},404)
        except (ValueError,TypeError,AttributeError):self.send_json({'error':'Geçersiz istek'},400)
    def log_message(self,*args):pass

def main():
    a=argparse.ArgumentParser();a.add_argument('--port',type=int,default=8765);a.add_argument('--no-browser',action='store_true');args=a.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler);url=f'http://127.0.0.1:{args.port}'
    print(f'FinansAgent demo: {url} (Ctrl+C to stop)',flush=True)
    if not args.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
