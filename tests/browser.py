"""Optional real browser QA. Set BROWSER_BIN or install Playwright Chromium."""
import json,tempfile,os,re,sys,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
def go(pg,button):pg.get_by_role('button',name=button,exact=True).click()
def modal(pg):return pg.get_by_role('dialog')
def do(pg,label,text): modal(pg).get_by_label(label,exact=True).fill(text)
def ok(pg,name):modal(pg).get_by_role('button',name=name,exact=True).click();expect(modal(pg)).not_to_be_visible()
def main():
 with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    proc=subprocess.Popen([sys.executable,'-u',str(ROOT/'run.py'),'--port','0','--no-browser','--data-dir',tmp],stdout=subprocess.PIPE,text=True)
    try:
      url=proc.stdout.readline().split(' at ')[1].strip()
      kw={'headless':True}
      if os.getenv('BROWSER_BIN'):kw['executable_path']=os.environ['BROWSER_BIN']
      browser=pw.chromium.launch(**kw);print('Chromium',browser.version)
      ctx=browser.new_context(viewport={'width':1280,'height':850},accept_downloads=True);pg=ctx.new_page()
      stray=[];errors=[]
      ctx.route('**/*',lambda route: route.continue_() if route.request.url.startswith(url) or route.request.url.startswith('blob:') else (stray.append(route.request.url),route.abort())[-1])
      pg.on('pageerror',lambda e:errors.append(str(e)))
      pg.goto(url);expect(pg.get_by_role('heading',name='Your notebooks')).to_be_visible()
      go(pg,'Try a fictional notebook');expect(pg.get_by_role('heading',name='The tool library pilot')).to_be_visible()
      if os.getenv("MARGINSEMBLY_SCREENSHOTS"):
        dest=Path(os.environ["MARGINSEMBLY_SCREENSHOTS"]);dest.mkdir(parents=True,exist_ok=True);pg.screenshot(path=str(dest/"desk.png"),full_page=True)
      go(pg,'Matrix')
      if os.getenv("MARGINSEMBLY_SCREENSHOTS"):pg.screenshot(path=str(dest/"matrix.png"),full_page=True)
      pg.get_by_role('button',name='Who misses pickup? / Pickup diary: 1 cards',exact=True).click();expect(pg.locator('#matches .card')).to_have_count(1);expect(pg.locator('#matches')).to_contain_text('Two members arrived')
      go(pg,'Clear filters');expect(pg.locator('#matches .card')).to_have_count(5);pg.get_by_role('searchbox',name='Search evidence').fill('unfindable');expect(pg.locator('#matches .card')).to_have_count(0);go(pg,'Clear filters')
      go(pg,'Paste from spreadsheet');do(pg,'Tab-separated notes','source\tlocator\tevidence\ttheme\nDispatch log\t§ 2\tA second evening was added.\tFeasibility');modal(pg).get_by_role('button',name='Preview import').click();expect(modal(pg)).to_contain_text('1 new cards · 1 new sources · 1 new themes');ok(pg,'Import 1 cards')
      expect(pg.locator('#matches .card')).to_have_count(6)
      go(pg,'Paste from spreadsheet');do(pg,'Tab-separated notes','source\tlocator\tevidence\ttheme\nDispatch log\t§ 2\tA second evening was added.\tFeasibility');modal(pg).get_by_role('button',name='Preview import').click();expect(modal(pg)).to_contain_text('1 duplicate rows skipped');ok(pg,'Finish (no changes)')
      go(pg,'Draft');section=pg.locator('section').filter(has=pg.get_by_role('heading',name='Feasibility'))
      section.get_by_role('button',name='Edit section').click();do(pg,'Your synthesis (optional)','This section uses the dispatch log.');ok(pg,'Save section');expect(section).to_contain_text('This section uses the dispatch log.')
      with pg.expect_download() as ev:go(pg,'Export Markdown')
      md=Path(ev.value.path()).read_text();assert 'This section uses the dispatch log.' in md and 'S4: Dispatch log' in md and '[S4 · § 2]' in md
      go(pg,'Sources');s=pg.locator('article').filter(has=pg.get_by_role('heading',name='Dispatch log'));s.get_by_role('button',name='Remove',exact=True).click();expect(pg.locator('#feedback')).to_contain_text('still cited');expect(s).to_have_count(1)
      go(pg,'History');go(pg,'Restore version 1');ok(pg,'Restore');expect(pg.locator('#main')).to_contain_text('Current version: 4')
      go(pg,'Desk');expect(pg.locator('#main')).to_contain_text('The tool library pilot')
      go(pg,'＋ New notebook');do(pg,'Notebook title','Café 🌱');do(pg,'Research question (optional)','Which notes agree?');ok(pg,'Create notebook')
      go(pg,'Add source');do(pg,'Source title','Primary text');do(pg,'Author, date, or context','Research notebook');ok(pg,'Add source')
      go(pg,'Capture evidence');do(pg,'Page, heading, or timestamp','p.5');do(pg,'Evidence text','<img src=x onerror=alert(1)> & a claim');ok(pg,'Capture card');expect(pg.locator('#main')).to_contain_text('<img src=x onerror=alert(1)>')
      assert pg.locator('main img').count()==0
      pg.reload();expect(pg.get_by_role('heading',name='Café 🌱',exact=True)).to_be_visible()
      other=ctx.new_page();other.goto(url);expect(other.get_by_role('heading',name='Café 🌱')).to_be_visible()
      go(pg,'Edit notebook details');do(pg,'Research question','Edit from a separate tab test');ok(pg,'Save details')
      go(other,'Edit notebook details');do(other,'Research question','Stale title');modal(other).get_by_role('button',name='Save details').click();expect(modal(other)).to_contain_text('changed in another tab');expect(modal(other).get_by_label('Research question')).to_have_value('Stale title');other.close()
      with pg.expect_download() as ev:go(pg,'Back up notebook')
      path=ev.value.path();backup=json.loads(Path(path).read_text());assert backup['question']=='Edit from a separate tab test'
      pg.locator('#importer').set_input_files({'name':'copy.json','mimeType':'application/json','buffer':Path(path).read_bytes()});ok(pg,'Import copy');expect(pg.locator('#switch option')).to_have_count(3)
      pg.locator('#importer').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'});expect(pg.locator('#feedback')).to_contain_text('Not a supported');expect(pg.locator('#switch option')).to_have_count(3)
      pg.set_viewport_size({'width':375,'height':780});go(pg,'Evidence');expect(pg.get_by_role('searchbox')).to_be_visible();assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
      assert not stray and not errors,(stray,errors);browser.close()
      print('PASS: native UI creation, cross-source drill-down, search/reset, TSV preview/apply/dedup, edit, Markdown download, protect cited source, version restore, new notebook, source/evidence capture, safe literal rendering, reload, stale-tab recovery, JSON backup/import, invalid backup, narrow viewport, local-only requests.')
    finally:proc.terminate();proc.wait(timeout=8)
if __name__=='__main__':main()
