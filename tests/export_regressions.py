"""Two real browser tabs: current snapshot export, editor conflict, duplicate-source labels."""
import json,os,sys,tempfile,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from browser import go,modal,do,ok,ROOT
def source(pg,title,by):
    go(pg,'＋ Add source');do(pg,'Source title',title);do(pg,'Author, date, or context',by);ok(pg,'Add source')
def capture(pg,author,txt,locator):
    go(pg,'＋ Capture evidence');modal(pg).get_by_label('Source',exact=True).select_option(label=author)
    do(pg,'Evidence text',txt);do(pg,'Page, heading, or timestamp',locator);modal(pg).get_by_label('Theme / section').select_option(label='Compare')
    ok(pg,'Capture card')
def main():
 with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
    proc=subprocess.Popen([sys.executable,'-u',str(ROOT/'run.py'),'--port','0','--no-browser','--data-dir',tmp],stdout=subprocess.PIPE,text=True)
    try:
      url=proc.stdout.readline().split(' at ')[1].strip()
      kw={'headless':True}
      if os.getenv('BROWSER_BIN'):kw['executable_path']=os.environ['BROWSER_BIN']
      browser=pw.chromium.launch(**kw);ctx=browser.new_context(accept_downloads=True);a=ctx.new_page();a.goto(url)
      go(a,'Start a notebook');do(a,'Notebook title','Old name');ok(a,'Create notebook')
      b=ctx.new_page();b.goto(url);expect(b.get_by_role('heading',name='Old name')).to_be_visible()
      go(a,'Sources');source(a,'Field report','Alice, 2024');source(a,'Field report','Bob, 2025')
      go(a,'Draft');go(a,'＋ Add section');do(a,'Theme or section title','Compare');ok(a,'Save section')
      go(a,'Evidence');capture(a,'Field report · Alice, 2024 · S1','Alice observed the first morning','p. 2')
      capture(a,'Field report · Bob, 2025 · S2','Bob reported the later afternoon','p. 9')
      capture(a,'Field report · Bob, 2025 · S2','Bob returned next day','p. 11')
      expect(a.locator('#matches .card')).to_have_count(3)
      # Confirm duplicate-source labels at every relevant user entry point.
      expect(a.locator('#matches .card').filter(has_text='Alice observed')).to_contain_text('Field report · Alice, 2024 · S1')
      expect(a.locator('#matches .card').filter(has_text='Bob reported')).to_contain_text('Field report · Bob, 2025 · S2')
      a.get_by_label('Filter by source').select_option(label='Field report · Alice, 2024 · S1');expect(a.locator('#matches .card')).to_have_count(1)
      go(a,'Matrix');expect(a.get_by_role('columnheader',name='Field report · Alice, 2024 · S1')).to_be_visible();expect(a.get_by_role('columnheader',name='Field report · Bob, 2025 · S2')).to_be_visible()
      go(a,'Compare / Field report · Bob, 2025 · S2: 2 cards');expect(a.locator('#matches .card')).to_have_count(2)
      go(a,'Sources');expect(a.get_by_role('heading',name='Field report · Alice, 2024 · S1')).to_be_visible();expect(a.get_by_role('heading',name='Field report · Bob, 2025 · S2')).to_be_visible()
      expect(a.get_by_role('button',name='Edit source: Field report · Alice, 2024 · S1')).to_be_visible()
      expect(a.get_by_role('button',name='Remove source: Field report · Bob, 2025 · S2')).to_be_visible()
      expect(a.get_by_role('button',name='View evidence from Field report · Bob, 2025 · S2')).to_be_visible()
      go(a,'Desk');go(a,'Edit notebook details');do(a,'Notebook title','Current name');ok(a,'Save details')
      with b.expect_download() as dl:go(b,'Back up notebook')
      artifact=dl.value
      assert artifact.suggested_filename=='Current-name-v8.marginsembly.json',artifact.suggested_filename
      saved=json.loads(Path(artifact.path()).read_text())
      assert len(saved['cards'])==3 and saved['title']=='Current name'
      expected={x['id']:x['by'] for x in saved['sources']}
      assert [(expected[c['source']],c['locator']) for c in saved['cards']]==[('Alice, 2024','p. 2'),('Bob, 2025','p. 9'),('Bob, 2025','p. 11')]
      expect(b.locator('#feedback')).to_contain_text('includes newer saved changes')
      expect(b.get_by_role('heading',name='Current name')).to_be_visible()
      # Preview must refresh if another tab edits before the download.
      go(b,'Draft');go(b,'Preview export');expect(modal(b)).to_contain_text('Saved version 8')
      go(a,'Edit notebook details');do(a,'Research question','Latest shared question');ok(a,'Save details')
      downloads=[];b.on('download',lambda event:downloads.append(event.suggested_filename))
      modal(b).get_by_role('button',name='Download Markdown').click()
      expect(modal(b)).to_contain_text('Updated from another tab');expect(modal(b)).to_contain_text('Saved version 9');expect(modal(b)).to_contain_text('Latest shared question');assert not downloads
      with b.expect_download() as dl:ok(b,'Download Markdown')
      md=Path(dl.value.path()).read_text();assert dl.value.suggested_filename=='Current-name-v9.md'
      for pair in ('S1: Field report · Alice, 2024','S2: Field report · Bob, 2025','Alice observed the first morning [S1 · p. 2]','Bob reported the later afternoon [S2 · p. 9]'):assert pair in md,pair
      # Direct Markdown export from a stale view is also refreshed and correctly named.
      go(a,'Edit notebook details');do(a,'Notebook title','Newest name');ok(a,'Save details')
      with b.expect_download() as dl:go(b,'Export Markdown')
      assert dl.value.suggested_filename=='Newest-name-v10.md' and '# Newest name' in Path(dl.value.path()).read_text()
      # A failed read cannot silently fall back to old memory or present success.
      n=len(downloads)
      b.route('**/api/books/*',lambda route:route.fulfill(status=503,content_type='application/json',body='{"error":"Fixture service unavailable."}'))
      go(b,'Back up notebook');expect(b.locator('#feedback')).to_contain_text('Export failed. No file downloaded.');assert len(downloads)==n
      b.unroute('**/api/books/*')
      b.route('**/api/books/*/export',lambda route:route.fulfill(status=503,content_type='application/json',body='{"error":"Fixture service unavailable."}'))
      go(b,'Export Markdown');expect(b.locator('#feedback')).to_contain_text('Export failed. No file downloaded.');assert len(downloads)==n
      b.unroute('**/api/books/*/export')
      go(b,'Preview export');expect(modal(b)).to_contain_text('Saved version 10')
      b.route('**/api/books/*/export',lambda route:route.fulfill(status=503,content_type='application/json',body='{"error":"Fixture service unavailable."}'))
      modal(b).get_by_role('button',name='Download Markdown').click();expect(modal(b)).to_contain_text('Fixture service unavailable');expect(modal(b)).to_contain_text('Saved version 10');assert len(downloads)==n
      b.unroute('**/api/books/*/export');modal(b).get_by_role('button',name='Cancel').click()
      # Unsaved conflicting edits remain in the form and cannot produce a backup.
      go(b,'Desk');go(b,'Edit notebook details');do(b,'Research question','unsaved text')
      go(a,'Edit notebook details');do(a,'Research question','committed text');ok(a,'Save details')
      modal(b).get_by_role('button',name='Save details').click();expect(modal(b)).to_contain_text('changed in another tab')
      expect(modal(b).get_by_label('Research question')).to_have_value('unsaved text')
      b.evaluate("document.querySelector('[data-do=backup]').click()")
      expect(modal(b).get_by_label('Research question')).to_have_value('unsaved text');assert len(downloads)==n
      modal(b).get_by_role('button',name='Cancel').click()
      with b.expect_download() as dl:go(b,'Back up notebook')
      data=Path(dl.value.path()).read_bytes()
      assert json.loads(data)['question']=='committed text'
      b.locator('#importer').set_input_files({'name':'copy.json','mimeType':'application/json','buffer':data});ok(b,'Import copy');expect(b.locator('#switch option')).to_have_count(2)
      go(b,'Evidence');expect(b.locator('#matches .card')).to_have_count(3)
      browser.close()
      print('PASS: stale A/B backup includes all three cards, source disambiguation throughout native controls, direct and preview Markdown version/filename behavior, stale view recovery, no failed/dirty backup, import retains exact evidence.')
    finally:proc.terminate();proc.wait(timeout=8)
if __name__=='__main__':main()
