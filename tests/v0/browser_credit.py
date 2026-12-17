"""Live check for the officer workspace after starting the server on port 8766."""
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    executable=Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser")
    browser=playwright.chromium.launch(executable_path=str(executable) if executable.exists() else None)
    page=browser.new_page()
    page.goto("http://127.0.0.1:8766")
    def score(button):
        with page.expect_response(lambda r:r.url.endswith("/api/credit/score")) as response:
            page.get_by_role("button",name=button,exact=True).click()
        data=response.value.json()
        page.get_by_text(data["receipt"][:14],exact=False).wait_for()
        assert data["model"]=="Credit stack"
        page.get_by_text(data["version"][:12],exact=False).wait_for()
        return data
    before=score("Score application")
    panels = ["#shap .terms", "#lime .terms"]
    old_terms = [page.locator(selector).inner_text() for selector in panels]
    page.locator('[name="max_dpd_12m"]').fill("95")
    page.get_by_text("Inputs changed.",exact=False).wait_for()
    assert all(page.locator(selector).count()==0 for selector in panels)
    after=score("Re-score application")
    assert not before["denied"] and after["denied"]
    for selector,previous in zip(panels,old_terms,strict=True):
        assert page.locator(selector).inner_text()!=previous
    for method in ("shap","lime"):
        assert before[method]["terms"]!=after[method]["terms"]
        print(method,"first terms", [(r[method]["terms"][0]["field"],round(r[method]["terms"][0]["pp"],3)) for r in (before,after)])
        print(method,"elapsed ms", [round(r[method]["elapsed_ms"],1) for r in (before,after)])
    print("LIME fit R²",before["lime"]["r2"],after["lime"]["r2"])
    assert before["version"]==after["version"]
    assert before["receipt"]!=after["receipt"]
    assert before["probability"]!=after["probability"]
    page.get_by_text("Previous decision:",exact=False).wait_for()
    print("Original and corrected scores",before["probability"],after["probability"],"threshold",after["threshold"])
    browser.close()
