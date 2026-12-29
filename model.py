"""Domain rules for portable, source-linked notebooks. No external dependencies."""
import copy, json, re
from datetime import datetime, timezone
from urllib.parse import urlsplit
from uuid import uuid4
SCHEMA="org.marginsembly.notebook/1"
MAX_BYTES=2_000_000
def stamp(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def uid(): return uuid4().hex
def string(x, maxlen, mandatory=False):
    if not isinstance(x,str) or len(x)>maxlen or ('\x00' in x) or (mandatory and not x.strip()): raise ValueError("Missing, invalid, or overlong text.")
    return x.strip()
def ident(x):
    if not isinstance(x,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",x): raise ValueError("Invalid record identifier.")
    return x
def project(title="Untitled notebook"): return {"schema":SCHEMA,"title":title,"question":"","sources":[],"themes":[],"cards":[]}
def validate(obj):
    if not isinstance(obj,dict) or obj.get("schema")!=SCHEMA: raise ValueError("Not a supported Marginsembly notebook.")
    out=project(string(obj.get("title"),140,True));out["question"]=string(obj.get("question",""),1200)
    known={}
    for kind,maxitems in [("sources",250),("themes",250),("cards",5000)]:
        seq=obj.get(kind)
        if not isinstance(seq,list) or len(seq)>maxitems: raise ValueError("Missing or oversized record collection: "+kind)
        ids=set();known[kind]=ids
        for raw in seq:
            if not isinstance(raw,dict): raise ValueError("Invalid record.")
            key=ident(raw.get("id"))
            if key in ids: raise ValueError("Duplicate ID in "+kind)
            ids.add(key);r={"id":key}
            if kind=="sources":
                r.update(title=string(raw.get("title"),220,True),by=string(raw.get("by",""),220),url=string(raw.get("url",""),1800))
                if r["url"]:
                    url=urlsplit(r["url"])
                    if url.scheme not in ("https","http") or not url.hostname or url.username or url.password or re.search(r"[\s\\<>]",r["url"]):raise ValueError("Use an ordinary http(s) source URL without credentials.")
            elif kind=="themes":
                r.update(title=string(raw.get("title"),220,True),draft=string(raw.get("draft",""),18000))
            else:
                r.update(source=ident(raw.get("source")),theme=string(raw.get("theme",""),64),role=raw.get("role"),kind=raw.get("kind"),locator=string(raw.get("locator"),300,True),body=string(raw.get("body"),7000,True))
                if r["source"] not in known["sources"] or (r["theme"] and r["theme"] not in known["themes"]): raise ValueError("An evidence card points to a missing source or theme.")
                if r["kind"] not in ("Paraphrase","Quotation","Observation") or r["role"] not in ("Supports","Qualifies","Challenges","Context"): raise ValueError("Invalid evidence type or relationship.")
            out[kind].append(r)
    if len(json.dumps(out,ensure_ascii=False).encode())>MAX_BYTES:raise ValueError("Notebook exceeds the 2 MB limit.")
    return out
def example():
    p=project("The tool library pilot"); p["question"]="Would later pickup hours make a neighborhood tool library easier to use?"
    p['sources']=[dict(id=a,title=b,by=c,url="") for a,b,c in [('s1','Pickup diary','Week 1 · volunteer field notes'),('s2','Member interviews','Six fictional conversations'),('s3','Evening trial','Week 2 · pilot log')]]
    p['themes']=[dict(id=a,title=b,draft=c) for a,b,c in [('t1','Who misses pickup?','Several participants described finishing work after the counter had closed.'),('t2','What changed at night?','A later slot helped some members, but it did not resolve the transport barrier.'),('t3','Staffing the counter','')]]
    p['cards']=[dict(id=a,source=b,theme=c,role=d,kind=e,locator=f,body=g) for a,b,c,d,e,f,g in [
        ('a','s1','t1','Supports','Observation','Day 3, entry 4','Two members arrived just after the afternoon counter closed.'),
        ('b','s2','t1','Qualifies','Quotation','Interview B, line 8','I can come after work, but only on the nights the bus runs late.'),
        ('c','s2','t2','Challenges','Paraphrase','Interview E, line 3','A later closing time would not help a member who relies on the afternoon bus.'),
        ('d','s3','t2','Supports','Observation','Trial log, Thursday','Four reservations were collected during the extra evening hour.'),
        ('e','s3','','Context','Observation','Trial log, staffing note','The evening shift needed a second volunteer to close the desk.')]]
    return validate(p)
def markdown(p):
    """Export literal note text; user Markdown/HTML is escaped in the generated outline."""
    import html
    def md(s):
        clean=re.sub(r'([\\\x60*_{}\[\]()#|>~])',r'\\\1',html.escape(s,quote=False))
        clean=re.sub(r'(?m)^(\s*)([-+])(?=\s)',r'\1\\\2',clean)
        clean=re.sub(r'(?m)^(\s*\d{1,9})([.])(?=\s)',r'\1\\\2',clean)
        return clean.replace('\n','  \n')
    p=validate(p); ss={s['id']:i+1 for i,s in enumerate(p['sources'])}
    lines=['# '+md(p['title']),'',md(p['question']),'']
    for t in p['themes']+[dict(id='',title='Unfiled evidence',draft='')]:
        cards=[c for c in p['cards'] if c['theme']==t['id']]
        if not t['id'] and not cards:continue
        lines+=['## '+md(t['title']),'',md(t['draft']),'']
        if not cards:lines+=['_No evidence linked yet._','']
        for c in cards:
            lines += [f"- **{c['role']} · {c['kind']}**: {md(c['body'])} [S{ss[c['source']]} · {md(c['locator'])}]",'']
    lines+=['## Source key','']
    for s in p['sources']:
        lines += [f"- S{ss[s['id']]}: {md(s['title'])}"+(' · '+md(s['by']) if s['by'] else '')+(' · '+md(s['url']) if s['url'] else '')]
    return '\n'.join(lines)+'\n'
