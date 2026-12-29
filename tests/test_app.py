import copy,concurrent.futures,http.client,json,tempfile,threading,unittest
from pathlib import Path
from model import example,validate,project,markdown
from intake import intake
from run import serve
from store import Store,Conflict
class Domain(unittest.TestCase):
 def test_validations(self):
    for mutate in (lambda d:d.update(schema='later'),lambda d:d['sources'].append(d['sources'][0]),lambda d:d['themes'][0].update(id='|'),lambda d:d['cards'][0].update(source='missing'),lambda d:d['cards'][0].update(theme='missing'),lambda d:d['cards'][0].update(body=' '),lambda d:d['cards'][0].update(locator=''),lambda d:d['cards'][0].update(role='truth'),lambda d:d['cards'][0].update(kind='fiction'),lambda d:d['sources'][0].update(url='javascript:void(0)'),lambda d:d['sources'][0].update(url='https://a:b@example.org'),lambda d:d.update(title='x'*141)):
        p=example();mutate(p)
        with self.subTest(data=p['title']),self.assertRaises(ValueError):validate(p)
 def test_trace_after_reorder(self):
    p=example();p['sources'].reverse();p['themes'].reverse()
    out=markdown(p);self.assertIn('S3: Pickup diary',out);self.assertIn('[S3 · Day 3, entry 4]',out);self.assertLess(out.index('Staffing the counter'),out.index('Who misses pickup?'));self.assertIn('Unfiled evidence',out)
 def test_export_literals(self):
    p=example();p['cards'][0]['body']='<script> *sure* & [oops](file:/a)'
    out=markdown(p);self.assertNotIn('<script>',out);self.assertIn('&lt;script&gt;',out);self.assertIn(r'\*sure\*',out)
 def test_data_cap(self):
    p=example();p['cards']=[dict(p['cards'][0],id=str(i),body='田'*5000) for i in range(150)]
    with self.assertRaisesRegex(ValueError,'2 MB'):validate(p)
 def test_sheet(self):
    p=example();table='source\tlocator\tevidence\ttheme\tkind\trole\nFresh\tp. 3\t"Line one\nLine two"\tTravel\tquotation\tchallenges'
    out,first=intake(p,table);self.assertEqual([first[x] for x in ('rows','sources','themes','cards','duplicates')],[1,1,1,1,0]);self.assertEqual(out['cards'][-1]['body'],'Line one\nLine two');self.assertEqual(len(p['cards']),5)
    twice,second=intake(out,table);self.assertEqual((twice,second['duplicates']),(out,1))
 def test_ambiguous_no_overwrite(self):
    p=example();p['sources']+=[dict(id='s4',title='Dupe',by='',url=''),dict(id='s5',title='Dupe',by='',url='')]
    with self.assertRaisesRegex(ValueError,'More than one'):intake(p,'source\tlocator\tevidence\nDupe\tp1\tNote')
 def test_bad_sheet(self):
    for table in ('','source,locator,evidence\nx,p,n','source\tlocator\tevidence\nx\tmissing','source\tlocator\tevidence\nx\t\tText','source\tlocator\tevidence\tkind\nx\tp\tText\tfake','source\tlocator\tevidence\n'+('x\tp\tNote\n'*251)):
        with self.subTest(),self.assertRaises(ValueError):intake(project(),table)
class HTTP(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'n.sqlite3';self.s=serve(self.path,0);self.t=threading.Thread(target=self.s.serve_forever,daemon=True);self.t.start();self.addCleanup(self.close)
 def close(self):
    self.s.shutdown();self.s.server_close();self.t.join(2)
 def req(self,path,body=None,extra=None):
    c=http.client.HTTPConnection('127.0.0.1',self.s.server_port);headers={'X-Notebook-Edit':'1','Content-Type':'application/json'};headers.update(extra or {});c.request('GET' if body is None else 'POST',path,None if body is None else json.dumps(body).encode(),headers);r=c.getresponse();v=r.read();c.close();return r.status,json.loads(v) if r.getheader('Content-Type').startswith('application/json') else v.decode()
 def test_assets_and_local_boundaries(self):
    self.assertEqual(self.req('/')[0],200);self.assertIn('Marginsembly',self.req('/')[1])
    for path in ['/style.css','/app.js','/icon.svg']:self.assertEqual(self.req(path)[0],200)
    for path in ['/../model.py','/api/books/absent','/api/unrelated']:self.assertEqual(self.req(path)[0],404)
    self.assertEqual(self.req('/api/books',{'example':True},{'Origin':'https://example.org'})[0],403);self.assertEqual(self.req('/api/books',{'example':True},{'X-Notebook-Edit':''})[0],403);self.assertEqual(self.req('/api/books',None,{'Host':'example.org'})[0],403);self.assertEqual(self.req('/api/books')[1],[])
 def test_complete_workflow_persistence(self):
    status,b=self.req('/api/books',{'example':True});self.assertEqual(status,201);path='/api/books/'+b['id']
    sheet='source\tlocator\tevidence\ttheme\nA\tp.1\tA result\tA new theme'
    pre=self.req(path+'/intake',{'rev':1,'text':sheet});self.assertEqual(pre[1]['cards'],1);self.assertEqual(self.req(path)[1]['rev'],1)
    c=self.req(path+'/intake',{'rev':1,'text':sheet,'apply':True})[1];self.assertEqual(c['rev'],2);self.assertEqual(c['doc']['cards'][-1]['body'],'A result')
    self.assertEqual(self.req(path+'/intake',{'rev':2,'text':sheet,'apply':True})[1]['rev'],2)
    edit=copy.deepcopy(c['doc']);edit['themes'][-1]['draft']='My own conclusion.';self.assertEqual(self.req(path,{'rev':2,'doc':edit,'label':'Write synthesis'})[1]['rev'],3);self.assertIn('My own conclusion.',self.req(path+'/markdown')[1]);self.assertIn('A result',self.req(path+'/markdown')[1])
    self.assertEqual(Store(self.path).get(b['id'])['doc'],edit);self.assertEqual(len(self.req(path+'/history')[1]),2);restored=self.req(path+'/restore',{'rev':3,'target':1})[1];self.assertEqual(restored['doc'],b['doc']);self.assertEqual(restored['rev'],4)
    other=self.req('/api/books',{'doc':edit})[1];self.assertNotEqual(other['id'],b['id']);self.assertEqual(other['doc'],edit);self.assertEqual(self.req(path)[1]['doc'],b['doc'])
 def test_export_snapshot_is_one_saved_revision(self):
    b=self.req('/api/books',{'example':True})[1];path='/api/books/'+b['id']
    edited=copy.deepcopy(b['doc']);edited['title']='Renamed';edited['themes'][0]['draft']='My newest synthesis'
    self.req(path,{'rev':1,'doc':edited})
    first=self.req(path+'/export')[1];self.assertEqual(first['rev'],2);self.assertEqual(first['doc'],edited);self.assertEqual(first['markdown'],markdown(edited))
    self.assertEqual(self.req(path)[1]['doc'],edited);self.assertEqual(len(self.req(path+'/history')[1]),1)
    restored=self.req(path+'/restore',{'rev':2,'target':1})[1];second=self.req(path+'/export')[1];self.assertEqual(second['rev'],restored['rev']);self.assertEqual(second['doc'],b['doc']);self.assertEqual(second['markdown'],markdown(b['doc']))
 def test_rollback_and_conflict(self):
    b=self.req('/api/books',{'example':True})[1];path='/api/books/'+b['id'];bad=copy.deepcopy(b['doc']);bad['sources'].pop()
    self.assertEqual(self.req(path,{'doc':bad,'rev':1})[0],400);self.assertEqual(self.req(path+'/history')[1],[])
    self.assertEqual(self.req(path,{'doc':b['doc'],'rev':1,'label':'OK'})[0],200);self.assertEqual(self.req(path,{'doc':b['doc'],'rev':1})[0],409);self.assertEqual(self.req(path+'/restore',{'rev':1,'target':1})[0],409);self.assertEqual(self.req(path+'/restore',{'rev':2,'target':999})[0],404)
 def test_two_writers(self):
    b=self.req('/api/books',{'title':'Race'})[1];path='/api/books/'+b['id'];gate=threading.Barrier(2)
    def edit(t):
        doc=dict(b['doc'],question=t);gate.wait();return self.req(path,{'rev':1,'doc':doc})[0]
    with concurrent.futures.ThreadPoolExecutor() as ex:results=list(ex.map(edit,['Left','Right']))
    self.assertEqual(sorted(results),[200,409]);self.assertIn(self.req(path)[1]['doc']['question'],('Left','Right'))
 def test_history_window(self):
    b=self.req('/api/books',{'title':'Tests'})[1];path='/api/books/'+b['id']
    for i in range(20):self.req(path,{'doc':dict(b['doc'],question=str(i)),'rev':i+1,'label':'Memo'})
    h=self.req(path+'/history')[1];self.assertEqual([x['rev'] for x in h],list(range(20,5,-1)));self.assertEqual(self.req(path+'/restore',{'rev':21,'target':1})[0],404)
if __name__=='__main__':unittest.main()
