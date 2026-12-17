"""Run against the local v0 server on 8766 with the system Brave browser."""
from playwright.sync_api import sync_playwright

with sync_playwright() as playwright:
    browser=playwright.chromium.launch(executable_path="/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",headless=True)
    page=browser.new_page()
    page.goto("http://127.0.0.1:8766/examples.html")
    for name in ("Meena","Selvi","Irfan","Aravind"):
        page.get_by_role("button",name=name,exact=True).click()
        page.get_by_text(name+" · synthetic applicant").wait_for()
        if name=="Irfan":
            page.get_by_role("textbox").fill("246810")
            page.get_by_text("Continue",exact=True).click()
        page.get_by_text("Data used",exact=True).wait_for()
        if name=="Selvi":
            page.get_by_text("Request business loan anyway").click()
        elif name=="Irfan":
            page.get_by_role("textbox").fill("135790")
            page.get_by_text("Continue",exact=True).click()
        else:
            page.get_by_text("Correct and re-decide").click()
        page.locator("output").first.wait_for()
        print(name,page.locator("output").first.inner_text())
    page.get_by_text("தமிழ்",exact=True).click()
    page.get_by_text("பயன்படுத்திய தரவு",exact=True).wait_for()
    browser.close()
