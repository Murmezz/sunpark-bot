"""Public entry and guest UI smoke test using only a local signed Telegram fixture."""
import asyncio
import os
import threading
import re
from http.server import ThreadingHTTPServer

from playwright.async_api import async_playwright

import serve_mini_app as fixture
from browser_services_check import telegram_mock
from test_mini_app import AppHarness
from test_menu_preview import signed


async def main():
    fixture.bot = AppHarness()
    await fixture.bot.config()
    await fixture.bot.db_run("INSERT INTO tickets(number,guest_id,manager_id,status) VALUES(20,2,1,'active'),(21,3,1,'active')")
    await fixture.bot.save_ticket_message(20, 1, 'manager', 'Тестовое сообщение для гостя')
    await fixture.bot.save_ticket_message(21, 1, 'manager', 'Сообщение другого гостя')
    launch = [b["web_app"]["url"] for row in fixture.bot.home_keyboard(False)["inline_keyboard"]
              for b in row if b.get("text") == "🛠 Разработка"]
    assert len(launch) == 1 and launch[0].endswith("/app-claude")
    server = ThreadingHTTPServer(("127.0.0.1", 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get("CHROMIUM"), headless=True,
                                               args=["--no-sandbox","--disable-dev-shm-usage"])
            page = await browser.new_page(viewport={"width":360,"height":780}, is_mobile=True,has_touch=True)
            page.set_default_timeout(7000)
            mock = re.sub(r"window.Telegram.WebApp.initData=.*?;", lambda _: "window.Telegram.WebApp.initData=" + repr(signed(2)) + ";", telegram_mock(), count=1)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            await page.route("https://telegram.org/js/telegram-web-app.js",
                             lambda r: r.fulfill(content_type="text/javascript", body=mock))
            await page.route("https://sunparkspb.ru/**", lambda r: r.abort())
            await page.goto(f"http://127.0.0.1:{server.server_port}/app-claude")
            await page.locator("#app-shell").wait_for(state="visible")
            await page.locator("#home-services [data-service=restaurant]").tap()
            await page.locator("#restaurant-menu").tap()
            await page.locator(".item-add").first.wait_for()
            await page.locator(".item-add").first.tap()
            await page.locator("#cart-launcher").tap()
            assert await page.locator(".cart-row").count() == 1
            await page.locator("#app-nav [data-view=inbox]").tap()
            row = page.locator(".request-row").first
            await row.wait_for()
            assert await page.locator(".request-row").count() == 1
            assert not await page.get_by_role("button", name="Управление", exact=True).count()
            await row.tap()
            await page.locator("#chat-log").get_by_text("Тестовое сообщение для гостя", exact=True).wait_for()
            assert not await page.get_by_text("Сообщение другого гостя", exact=True).count()
            assert not await page.get_by_role("button", name="Заметка", exact=True).count()
            assert not errors, errors
            await page.close()
            await browser.close()
    finally:
        server.shutdown()
    print("Ordinary Telegram guest can use the Mini App, menu, cart and own chat.")


if __name__ == "__main__":
    asyncio.run(main())
