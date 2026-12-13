"""Exercise the administrator switch using an offline page and a synthetic configuration."""
from pathlib import Path
from playwright.sync_api import sync_playwright

html = (Path(__file__).parents[1] / "src/dashboard.html").read_text(encoding="utf-8")
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page()
    page.set_content(html)
    page.evaluate("""() => {
        let config={Enabled:true};
        window.ApiClient={
            getPluginConfiguration:async()=>({...config}),
            updatePluginConfiguration:async(id,data)=>{config={...data}}
        };
        document.querySelector('#cfPanel').dispatchEvent(new Event('pageshow'));
    }""")
    page.wait_for_selector("#cfEnabled:checked")
    for value in [False, True]:
        page.locator('#cfEnabled').set_checked(value)
        page.locator('#cfSave').click()
        page.wait_for_selector('#cfSave:disabled')
        assert page.evaluate("async()=>(await ApiClient.getPluginConfiguration()).Enabled") is value
    browser.close()
