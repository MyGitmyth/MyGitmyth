"""Exercise the actual Pyodide engine in Chromium, not network route mocks."""
from playwright.sync_api import sync_playwright, expect
import sys
BASE = sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8765/"
with sync_playwright() as p:
    browser=p.chromium.launch()
    for project in ("gateway","rag","agent","sql","lakehouse","eval"):
        page=browser.new_page(locale="en-US")
        page.on("console",lambda message: print(message.type,message.text,flush=True) if message.type=="error" else None)
        page.on("pageerror",lambda error:print("PAGE ERROR",error,flush=True))
        page.goto(BASE+"demos/"+project+"/",wait_until="domcontentloaded")
        expect(page.locator("#browser-runtime")).to_contain_text("Python running",timeout=120000)
        if project=="gateway":
            page.locator("#run").click()
            expect(page.locator("#trace")).to_contain_text("demo-backup",timeout=30000)
            expect(page.locator("#success")).to_have_text("1/1")
            page.locator("#scenario").select_option("rate_limit")
            page.locator("#run").click()
            expect(page.locator("#trace")).to_contain_text("rate_limited",timeout=30000)
        elif project=="rag":
            page.locator('[data-question]').first.click()
            page.locator("#ask").click()
            expect(page.locator("#result-status")).to_contain_text("Evidence found",timeout=30000)
            expect(page.locator("#citations")).to_contain_text("leave",ignore_case=True,timeout=30000)
        elif project=="agent":
            page.locator("#ask").click()
            expect(page.locator("#confirmbox")).to_be_visible(timeout=30000)
            page.locator("#confirm").click()
            expect(page.locator("#approve")).to_be_enabled(timeout=30000)
            page.locator("#approve").click()
        elif project=="sql":
            page.locator("#ask").click()
            expect(page.locator("#sql")).to_contain_text("SELECT",timeout=30000)
        elif project=="lakehouse":
            page.locator('[data-scenario="initial"]').click()
            expect(page.locator("#accepted")).to_contain_text("1,900",timeout=30000)
        elif project=="eval":
            page.locator("#run").click()
            expect(page.locator("#accuracy")).to_contain_text("%",timeout=30000)
        print(project,"OK",flush=True)
        page.close()
    browser.close()
