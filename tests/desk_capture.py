"""Desk capture uses the rendered reading theme, not the Evidence view's stale filters."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from browser import ROOT, go, modal, do, ok

def selected(pg,key,label):
 expect(pg.locator('#f-'+key+' option:checked')).to_have_text(label)

def capture(pg,button,theme,source,body):
 go(pg,button)
 selected(pg,'theme',theme);selected(pg,'source',source)
 do(pg,'Page, heading, or timestamp','p. 17')
 do(pg,'Evidence text',body)
 ok(pg,'Capture card')

def backup(pg):
 with pg.expect_download() as d:go(pg,'Back up notebook')
 return json.loads(Path(d.value.path()).read_text())

def assert_cards(data,expected):
 sources={s['id']:s['title'] for s in data['sources']}
 themes={t['id']:t['title'] for t in data['themes']}
 themes['']='Unfiled'
 for body,(source,theme) in expected.items():
  records=[c for c in data['cards'] if c['body']==body]
  assert len(records)==1,body
  assert (sources[records[0]['source']],themes[records[0]['theme']],records[0]['locator'])==(source,theme,'p. 17'),records[0]

def main():
 with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
  p=subprocess.Popen([sys.executable,'-u',str(ROOT/'run.py'),'--port','0','--no-browser','--data-dir',tmp],stdout=subprocess.PIPE,text=True)
  try:
   url=p.stdout.readline().split(' at ')[1].strip()
   b=pw.chromium.launch(executable_path=os.environ.get('BROWSER_BIN'),headless=True)
   g=b.new_page(accept_downloads=True);g.goto(url);go(g,'Try a fictional notebook')
   t1='Who misses pickup?';t2='What changed at night?';s1='Pickup diary';s2='Member interviews'
   expect(g.locator('#desk-theme option:checked')).to_have_text(t2)
   capture(g,'＋ Capture evidence',t2,s1,'Fresh desk capture')
   # Explicitly set both filters in Evidence, then verify these still behave as defaults there.
   go(g,'Evidence');g.locator('#sourceFilter').select_option(label=s2);g.locator('#themeFilter').select_option(label=t1)
   capture(g,'＋ Capture evidence',t1,s2,'Filtered evidence capture')
   go(g,'Desk');g.locator('#desk-theme').select_option(label=t1);g.locator('#desk-theme').select_option(label=t2)
   capture(g,'＋ Capture evidence',t2,s1,'Desk capture after filters')
   # Desk editing an existing record keeps that record’s provenance.
   g.locator('#desk-theme').select_option(label=t1)
   g.locator('main .passage [data-do=ecard]').first.click()
   record_theme=g.locator('#f-theme option:checked').inner_text()
   assert record_theme==t1
   go(g,'Cancel')
   # Evidence filters remain unchanged by the Desk capture.
   go(g,'Evidence');expect(g.locator('#sourceFilter option:checked')).to_have_text(s2);expect(g.locator('#themeFilter option:checked')).to_have_text(t1)
   expected={'Fresh desk capture':(s1,t2),'Filtered evidence capture':(s2,t1),'Desk capture after filters':(s1,t2)}
   assert_cards(backup(g),expected);g.reload();expect(g.locator('#desk-theme')).to_be_visible();assert_cards(backup(g),expected)
   # Blank notebook and unfiled capture are not implicitly assigned a theme.
   go(g,'＋ New notebook');do(g,'Notebook title','Blank research');ok(g,'Create notebook');go(g,'Add source');do(g,'Source title','Source A');ok(g,'Add source')
   capture(g,'Capture evidence','Unfiled','Source A','First unfiled')
   capture(g,'＋ Capture evidence','Unfiled','Source A','Second unfiled')
   assert_cards(backup(g),{'First unfiled':('Source A','Unfiled'),'Second unfiled':('Source A','Unfiled')})
   b.close();print('PASS: fresh Desk, stale source/theme filters, filtered Evidence, editing, saved/reloaded backups, blank and unfiled capture.')
  finally:p.terminate();p.wait(timeout=8)
if __name__=='__main__':main()
