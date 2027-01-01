"""Optional local checks. No external fonts or production storage are used."""

from pathlib import Path

from playwright.sync_api import Browser, Page, expect, sync_playwright

URL = (Path(__file__).resolve().parents[2] / "index.html").as_uri()


def check_keyboard(page: Page) -> None:
    press = page.keyboard.press
    page.locator("#open-cmd-btn").click()
    field = page.locator("#cmd-input")
    expect(field).to_be_focused()
    field.evaluate("""el => el.dispatchEvent(new KeyboardEvent('keydown', {
        key: 'Enter', isComposing: true, bubbles: true
    }))""")
    expect(field).to_be_focused()
    for _ in range(12):
        press("ArrowDown")
    selected = page.locator('#cmd-list [aria-selected="true"]')
    expect(selected).to_have_count(1)
    expect(selected).to_be_in_viewport(ratio=0.95)
    field.fill("no-match-9df873")
    press("ArrowDown")
    press("Enter")
    expect(field).to_be_focused()
    press("Tab")
    expect(page.locator("#cmd-close")).to_be_focused()
    press("Enter")
    expect(page.locator("#open-cmd-btn")).to_be_focused()

    row = page.locator(".archive-row").first
    row.focus()
    press("Space")
    expect(page.locator("#reader-close")).to_be_focused()
    page.locator("#like-btn").click()
    press("Escape")
    expect(row).to_be_focused()


def check_local_save(page: Page) -> None:
    page.locator("#open-composer").click()
    page.locator("#post-title-in").fill("本机测试 7296")
    page.locator("#post-excerpt-in").fill("摘要")
    body = page.locator("#post-body-in")
    body.fill("保留正文")
    page.evaluate("""() => {
        window.originalWrite = Storage.prototype.setItem;
        Storage.prototype.setItem = () => { throw new DOMException('Full', 'QuotaExceededError'); };
    }""")
    submit = page.locator('#composer-form [type="submit"]')
    submit.click()
    expect(page.locator("#storage-notice")).to_contain_text("未能保存")
    expect(body).to_have_value("保留正文")
    page.evaluate("() => { Storage.prototype.setItem = window.originalWrite; }")
    submit.click()
    page.reload()
    expect(page.locator(".row-title").filter(has_text="本机测试 7296")).to_have_count(1)


def check_viewport(browser: Browser, mobile: bool) -> None:
    page = browser.new_page(
        viewport={"width": 390 if mobile else 1366, "height": 844 if mobile else 768},
        has_touch=mobile,
        is_mobile=mobile,
        reduced_motion="reduce",
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route(
        "https://**", lambda route: route.fulfill(content_type="text/css", body="")
    )
    page.goto(URL)
    expect(page.locator("#preloader")).to_be_hidden()
    expect(page.locator("#hero-fps")).to_have_text("STILL · VORTEX")
    check_keyboard(page)
    check_local_save(page)
    if errors:
        raise AssertionError(errors)
    page.close()
    print("Mobile viewport passed" if mobile else "Desktop viewport passed")


if __name__ == "__main__":
    with sync_playwright() as playwright, playwright.chromium.launch() as browser:
        check_viewport(browser, mobile=False)
        check_viewport(browser, mobile=True)
