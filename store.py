"""Transactional storage; optimistic updates and a rolling undo history."""
import json,sqlite3
from contextlib import closing
from model import validate,project,uid,stamp
class Conflict(Exception): pass
class NotFound(Exception): pass
class Store:
 def __init__(self,path):
    self.path=str(path)
    with closing(self.conn()) as db, db: db.executescript("CREATE TABLE IF NOT EXISTS books (id TEXT PRIMARY KEY, rev INTEGER NOT NULL, date TEXT NOT NULL, doc TEXT NOT NULL); CREATE TABLE IF NOT EXISTS history(book TEXT NOT NULL,rev INTEGER NOT NULL,date TEXT NOT NULL,label TEXT NOT NULL,doc TEXT NOT NULL,PRIMARY KEY(book,rev));")
 def conn(self):
    db=sqlite3.connect(self.path,timeout=8);db.row_factory=sqlite3.Row;return db
 def listing(self):
    with closing(self.conn()) as db:return [dict(id=r['id'],rev=r['rev'],date=r['date'],title=json.loads(r['doc'])['title']) for r in db.execute('SELECT * FROM books ORDER BY date DESC,rowid DESC')]
 def get(self,k):
    with closing(self.conn()) as db:r=db.execute('SELECT * FROM books WHERE id=?',(k,)).fetchone()
    if not r:raise NotFound()
    return dict(id=k,rev=r['rev'],date=r['date'],doc=json.loads(r['doc']))
 def create(self,p):
    p=validate(p);k=uid()
    with closing(self.conn()) as db,db:db.execute('INSERT INTO books VALUES(?,1,?,?)',(k,stamp(),json.dumps(p,ensure_ascii=False)))
    return self.get(k)
 def history(self,k):
    self.get(k)
    with closing(self.conn()) as db:return [dict(x) for x in db.execute('SELECT rev,date,label FROM history WHERE book=? ORDER BY rev DESC',(k,))]
 def save(self,k,rev,doc,label,restore=None):
    if type(rev)!=int or rev<1:raise ValueError("Invalid revision.")
    with closing(self.conn()) as db,db:
        db.execute("BEGIN IMMEDIATE")
        cur=db.execute("SELECT * FROM books WHERE id=?",(k,)).fetchone()
        if not cur:raise NotFound()
        if cur["rev"]!=rev:raise Conflict()
        if restore is not None:
            h=db.execute("SELECT doc FROM history WHERE book=? AND rev=?",(k,restore)).fetchone()
            if not h:raise NotFound()
            doc=json.loads(h['doc']);label=f"Restore version {restore}"
        blob=json.dumps(validate(doc),ensure_ascii=False)
        db.execute("INSERT INTO history VALUES(?,?,?,?,?)",(k,rev,cur["date"],label,cur['doc']))
        db.execute("UPDATE books SET rev=?,date=?,doc=? WHERE id=?",(rev+1,stamp(),blob,k))
        db.execute("DELETE FROM history WHERE book=? AND rev<=?",(k,rev-15))
    return self.get(k)
