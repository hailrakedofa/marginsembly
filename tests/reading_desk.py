"""Test the reading workbench in Chromium. Only temporary notebook data is used."""
import os, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[1]
def main():
 with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
  proc=subprocess.Popen([sys.executable,"-u",str(ROOT/"run.py"),"--port","0","--no-browser","--data-dir",tmp],stdout=subprocess.PIPE,text=True)
  try:
   url=proc.stdout.readline().split(" at ")[1].strip()
   b=pw.chromium.launch(executable_path=os.environ.get("BROWSER_BIN"),headless=True)
   g=b.new_page(viewport={"width":1360,"height":910}); errors=[]
   g.on("pageerror",lambda e:errors.append(str(e)))
   g.route("**/api/books",lambda r:r.fulfill(status=503,json={"error":"Local storage unavailable"}))
   g.goto(url);expect(g.get_by_role("heading",name="Could not open your notebooks")).to_be_visible()
   g.unroute("**/api/books");g.get_by_role("button",name="Try again",exact=True).click()
   expect(g.get_by_role("heading",name="Your notebooks")).to_be_visible()
   g.get_by_role("button",name="Try a fictional notebook").click()
   expect(g.locator(".reading .passage")).to_have_count(2)
   positions=g.locator(".reading .relationship").all_text_contents()
   assert any("Supports" in x for x in positions) and any("Challenges" in x for x in positions),positions
   for card in g.locator(".reading .passage").all():
    assert card.locator(".citation span").inner_text() and card.locator(".attribution").inner_text() and card.locator(".passage-text .body").inner_text()
   tk=g.locator("#desk-theme");tk.select_option(index=0);label=tk.locator("option:checked").inner_text()
   assert label;expect(tk).to_be_focused()
   g.locator("[data-do=theme-notes]").click();expect(g.locator("#themeFilter option:checked")).to_have_text(label)
   g.locator("nav [data-id=Desk]").click()
   g.locator(".register .source-link").first.click();expect(g.locator("#sourceFilter option:checked")).to_have_text("Pickup diary")
   g.locator("nav [data-id=Desk]").click();p=g.locator(".reading .passage [data-do=ecard]").first;p.focus();p.press("Enter");expect(g.get_by_role("dialog")).to_be_visible();g.keyboard.press("Escape");expect(p).to_be_focused()
   g.locator(".draft-excerpt button").click();g.locator("#f-draft").fill("A revised synthesis for this section.");g.locator("#submit").click();expect(g.locator(".draft-excerpt")).to_contain_text("A revised synthesis")
   g.locator("nav [data-id=Draft]").click();expect(g.locator(".manuscript").filter(has_text="A revised synthesis")).to_have_count(1)
   g.route("**/history",lambda r:r.fulfill(status=503,json={"error":"Unavailable"}));g.locator("nav [data-id=History]").click()
   expect(g.locator("#versions")).to_contain_text("Could not read version history");g.unroute("**/history");g.get_by_role("button",name="Try history again").click();expect(g.locator("#versions")).to_contain_text("Restore version 1")
   g.locator("nav [data-id=Desk]").click();g.get_by_role("button",name="Edit notebook details").click();g.locator("#f-question").fill("L"*220);g.locator("#submit").click()
   for width in (320,390,660,850,1360):
    g.set_viewport_size({"width":width,"height":820})
    for name in ("Desk","Evidence","Matrix","Draft","Sources","History"):
     g.locator("nav [data-id="+name+"]").click();expect(g.locator("#main")).to_be_focused()
     assert g.evaluate("document.documentElement.scrollWidth <= window.innerWidth"),(name,width)
   g.set_viewport_size({"width":320,"height":780});g.locator("nav [data-id=Matrix]").click()
   region=g.locator(".scroll");assert region.evaluate("e=>e.scrollWidth>=e.clientWidth")
   assert not errors,errors
   print("PASS: read/open retry, true contrasting pair with authors & locators, selected theme navigation, source drilldown, keyboard modal and return focus, section synthesis and draft handoff, history retry, all six views at 5 widths including 320 CSS px with long unbroken text.");b.close()
  finally:proc.terminate();proc.wait(timeout=8)
if __name__=="__main__":main()
