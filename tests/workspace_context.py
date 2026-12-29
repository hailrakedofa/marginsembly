"""Real browser tests for notebook identity and evidence filters after document changes."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from browser import ROOT, do, go, ok

SAMPLE = "The tool library pilot"
OTHER = "Unrelated research"
THEME = "Who misses pickup?"


def backup(page):
    with page.expect_download() as download:
        go(page, "Back up notebook")
    return json.loads(Path(download.value.path()).read_text())


def results(page, count):
    expect(page.locator("#matches [role=status]")).to_have_text(f"{count} of 5 cards")
    expect(page.locator("#matches .passage")).to_have_count(count)


def shot(page, name):
    folder = os.environ.get("MARGINSEMBLY_SCREENSHOTS")
    if folder:
        Path(folder).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(Path(folder) / (name + ".png")))


def remove_theme(page):
    go(page, "Draft")
    section = page.locator(".manuscript").filter(has=page.get_by_role("heading", name=THEME, exact=True))
    section.get_by_role("button", name="Remove section").click()
    ok(page, "Remove section")


def remove_source(page):
    go(page, "Sources")
    source = page.locator(".source-entry").filter(has=page.get_by_role("heading", name="Unused interview", exact=True))
    source.get_by_role("button", name="Remove", exact=True).click()
    ok(page, "Remove source")


class WorkspaceContext(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.browser = cls.pw.chromium.launch(executable_path=os.environ.get("BROWSER_BIN"), headless=True)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        proc = subprocess.Popen([sys.executable, "-u", str(ROOT / "run.py"), "--port", "0",
                                 "--no-browser", "--data-dir", tmp.name], stdout=subprocess.PIPE, text=True)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(lambda: (proc.terminate(), proc.wait(timeout=8)))
        self.url = proc.stdout.readline().split(" at ")[1].strip()
        self.ctx = self.browser.new_context(viewport={"width": 1280, "height": 820}, accept_downloads=True)
        self.addCleanup(self.ctx.close)
        self.g = self.ctx.new_page()
        self.g.goto(self.url)
        go(self.g, "Try a fictional notebook")
        expect(self.g.locator("#main h1")).to_have_text(SAMPLE)

    def two_books(self):
        g = self.g
        picker = g.locator("#switch")
        first = picker.input_value()
        go(g, "＋ New notebook")
        do(g, "Notebook title", OTHER)
        ok(g, "Create notebook")
        second = picker.input_value()
        picker.select_option(first)
        expect(g.locator("#main h1")).to_have_text(SAMPLE)
        return picker, first, second

    def test_failed_switch_does_not_retarget_edit(self):
        g = self.g
        picker, first, second = self.two_books()
        target = "**/api/books/" + second
        g.route(target, lambda route: route.fulfill(status=503, json={"error": "Notebook unavailable"}), times=1)
        picker.focus()
        picker.select_option(second)
        expect(g.locator("#feedback")).to_contain_text("Notebook unavailable")
        expect(picker).to_have_value(first)
        expect(picker).to_be_focused()
        expect(g.locator("#main h1")).to_have_text(SAMPLE)
        self.assertEqual(g.evaluate("localStorage.getItem('marginsembly.last')"), first)
        shot(g, "failed-switch")
        g.set_viewport_size({"width": 320, "height": 780})
        self.assertLessEqual(g.evaluate("document.documentElement.scrollWidth"), 320)
        shot(g, "failed-switch-320")
        go(g, "Edit notebook details")
        expect(g.locator("#f-title")).to_have_value(SAMPLE)
        do(g, "Research question", "Recorded for the tool library.")
        ok(g, "Save details")
        self.assertEqual(backup(g)["question"], "Recorded for the tool library.")
        # Retry from the keyboard, using the destination's position in the actual picker.
        picker.focus()
        picker.press("Home" if picker.locator("option").first.get_attribute("value") == second else "End")
        expect(g.locator("#main h1")).to_have_text(OTHER)
        expect(picker).to_have_value(second)
        expect(picker).to_be_focused()
        self.assertEqual(backup(g)["question"], "")
        self.assertEqual(g.evaluate("localStorage.getItem('marginsembly.last')"), second)
        g.reload()
        expect(g.locator("#main h1")).to_have_text(OTHER)

    def test_pending_switch_keeps_active_context(self):
        g = self.g
        picker, first, second = self.two_books()
        held = []
        g.route("**/api/books/" + second, lambda route: held.append(route))
        with g.expect_request(lambda r: r.url.endswith("/api/books/" + second)):
            picker.select_option(second)
        try:
            expect(picker).to_have_value(first, timeout=1000)
            expect(g.locator("#main h1")).to_have_text(SAMPLE)
            go(g, "Edit notebook details")
            expect(g.get_by_role("dialog")).not_to_be_visible()
        finally:
            if held:
                held[0].continue_()
        expect(g.locator("#main h1")).to_have_text(OTHER)
        expect(picker).to_have_value(second)

    def unused_source(self):
        go(self.g, "Sources")
        go(self.g, "＋ Add source")
        do(self.g, "Source title", "Unused interview")
        ok(self.g, "Add source")

    def test_removing_filtered_theme_refiles_cards(self):
        g = self.g
        go(g, "Evidence")
        g.locator("#themeFilter").select_option(label=THEME)
        results(g, 2)
        remove_theme(g)
        go(g, "Evidence")
        expect(g.locator("#themeFilter option:checked")).to_have_text("All themes")
        results(g, 5)
        shot(g, "theme-removed")
        g.locator("#themeFilter").select_option(label="Unfiled")
        results(g, 3)
        go(g, "Desk")
        go(g, "Evidence")
        results(g, 3)

    def test_removing_filtered_source_preserves_other_filters(self):
        g = self.g
        self.unused_source()
        go(g, "Evidence")
        g.locator("#sourceFilter").select_option(label="Unused interview")
        g.locator("#themeFilter").select_option(label=THEME)
        g.locator("#roleFilter").select_option(label="Supports")
        g.locator("#query").fill("arrived")
        results(g, 0)
        remove_source(g)
        go(g, "Evidence")
        expect(g.locator("#sourceFilter option:checked")).to_have_text("All sources")
        expect(g.locator("#themeFilter option:checked")).to_have_text(THEME)
        expect(g.locator("#roleFilter")).to_have_value("Supports")
        expect(g.locator("#query")).to_have_value("arrived")
        results(g, 1)

    def test_refresh_reconciles_removed_references(self):
        g = self.g
        self.unused_source()
        go(g, "Evidence")
        g.locator("#sourceFilter").select_option(label="Unused interview")
        g.locator("#themeFilter").select_option(label=THEME)
        g.locator("#roleFilter").select_option(label="Qualifies")
        g.locator("#query").fill("Interview B")
        writer = self.ctx.new_page()
        writer.goto(self.url)
        remove_theme(writer)
        remove_source(writer)
        updated = backup(g)
        self.assertFalse(any(s["title"] == "Unused interview" for s in updated["sources"]))
        expect(g.locator("#sourceFilter option:checked")).to_have_text("All sources")
        expect(g.locator("#themeFilter option:checked")).to_have_text("All themes")
        expect(g.locator("#roleFilter")).to_have_value("Qualifies")
        expect(g.locator("#query")).to_have_value("Interview B")
        results(g, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
