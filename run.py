#!/usr/bin/env python3
"""Marginsembly: private, local research notebooks. Python 3.9+."""
import argparse,json,os,sys,webbrowser,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from model import example,project,string,markdown,MAX_BYTES
from intake import intake
from store import Store,Conflict,NotFound
from urllib.parse import urlsplit
BASE=Path(__file__).resolve().parent/'web'
STATIC={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/icon.svg':('icon.svg','image/svg+xml')}
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args): pass
 def reply(self,code,body,mime="application/json; charset=utf-8"):
    if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False).encode()
    self.send_response(code);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self'; connect-src 'self'; form-action 'none'; frame-ancestors 'none'; base-uri 'none'");self.end_headers();self.wfile.write(body)
 def route(self,writing=False):
    host=f"127.0.0.1:{self.server.server_port}"
    if self.headers.get('Host')!=host: return self.reply(403,{"error":"Open the printed 127.0.0.1 address."})
    path=urlsplit(self.path).path;parts=path.strip('/').split('/');payload={}
    if writing:
        if self.headers.get("Origin") not in (None,"http://"+host) or self.headers.get("X-Notebook-Edit")!="1" or self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.reply(403,{"error":"Local editor requests only."})
        n=int(self.headers.get('Content-Length','0'))
        if not (0<n<=MAX_BYTES+65536):return self.reply(413,{"error":"Payload too large or empty."})
        payload=json.loads(self.rfile.read(n))
        if not isinstance(payload,dict): raise ValueError("Expected an object.")
    db=self.server.store
    if not writing and path in STATIC:
        f,m=STATIC[path];return self.reply(200,(BASE/f).read_bytes(),m)
    if parts[:2]!=['api','books']:raise NotFound()
    if writing and len(parts)==2:
        if 'doc' in payload: doc=payload['doc']
        elif payload.get('example') is True: doc=example()
        else:doc=project(string(payload.get('title','Untitled notebook'),140,True))
        return self.reply(201,db.create(doc))
    if not writing and len(parts)==2:return self.reply(200,db.listing())
    if len(parts)<3:raise NotFound()
    k=parts[2]
    if not writing and len(parts)==3:return self.reply(200,db.get(k))
    if not writing and parts[3:]==['history']:return self.reply(200,db.history(k))
    if not writing and parts[3:]==['export']:
        snapshot=db.get(k)
        return self.reply(200,dict(snapshot,markdown=markdown(snapshot['doc'])))
    if not writing and parts[3:]==['markdown']:return self.reply(200,markdown(db.get(k)['doc']).encode(),'text/markdown; charset=utf-8')
    if writing and parts[3:]==['intake']:
        cur=db.get(k)
        if type(payload.get('rev'))!=int or cur['rev']!=payload['rev']:raise Conflict()
        planned,stats=intake(cur['doc'],payload.get('text'))
        if payload.get('apply') is True and stats['cards']:return self.reply(200,db.save(k,cur['rev'],planned,'Import spreadsheet notes'))
        if payload.get('apply') is True:return self.reply(200,cur)
        return self.reply(200,stats)
    if writing and len(parts)==3:return self.reply(200,db.save(k,payload.get('rev'),payload.get('doc'),string(payload.get('label','Edit'),160,True)))
    if writing and parts[3:]==['restore']:
        rev=payload.get('target')
        if type(rev)!=int or rev<1:raise ValueError("Invalid restore version.")
        return self.reply(200,db.save(k,payload.get('rev'),None,'Restore',rev))
    raise NotFound()
 def dispatch(self,w=False):
    try:self.route(w)
    except Conflict:self.reply(409,{'error':'This notebook changed in another tab. Your unsaved entry is still in this tab. Copy it before reloading.'})
    except NotFound:self.reply(404,{'error':'Notebook, version, or route not found.'})
    except (ValueError,TypeError,RecursionError) as e:self.reply(400,{'error':str(e)[:180]})
    except (ConnectionError,BrokenPipeError):pass
    except Exception:self.reply(500,{'error':'Could not complete the local operation. Check available disk space and restart the launcher.'})
 def do_GET(self):self.dispatch()
 def do_POST(self):self.dispatch(True)
def serve(dbpath,port=8739):
    http=ThreadingHTTPServer(('127.0.0.1',port),Handler);http.store=Store(dbpath);return http
def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8739);p.add_argument('--data-dir',type=Path,default=Path.home()/'.marginsembly');p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    a.data_dir.mkdir(mode=0o700,parents=True,exist_ok=True)
    try:server=serve(a.data_dir/'notebooks.sqlite3',a.port)
    except OSError as e:p.exit(1,f"Cannot start listener ({e}). Reopen the existing app or use --port 8740.\n")
    with server:
        url=f"http://127.0.0.1:{server.server_port}/";print(f"Marginsembly is open at {url}\nLocal files: {a.data_dir}\nKeep this console open while writing. Ctrl+C to stop.",flush=True)
        if not a.no_browser:threading.Timer(.2,lambda:webbrowser.open(url)).start()
        try:server.serve_forever()
        except KeyboardInterrupt:pass
if __name__=='__main__':main()
