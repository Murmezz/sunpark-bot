"""Nonempty preview cart can open a local-only, fixed demo QR."""
import asyncio
import json
import os
import re
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

from playwright.async_api import async_playwright

import serve_mini_app as fixture
from browser_chat_layout_check import sample_png
from browser_services_check import telegram_mock
from test_mini_app import AppHarness


async def main():
    fixture.bot = AppHarness()
    src = (Path(__file__).resolve().parents[1] / 'worker.js').read_text()
    menu = json.loads(re.search(r'const DEFAULT_MENU = (\{.*?\n\});', src, re.S)[1])
    await fixture.bot.db_run("UPDATE config SET value=? WHERE key='menu'", json.dumps({
        'MENU': {'breakfast': menu['breakfast']}, 'MENU_SECTIONS': [('Кухня', ['breakfast'])]
    }, ensure_ascii=False))
    server = ThreadingHTTPServer(('127.0.0.1', 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox'])
            for width, theme in [(320, 'dark'), (390, 'light')]:
                page = await browser.new_page(viewport={'width': width, 'height': 740}, color_scheme=theme, is_mobile=True, has_touch=True)
                errors = []
                requests = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.on('request', lambda request: requests.append(request.url) if request.method == 'POST' else None)
                await page.route('https://telegram.org/js/telegram-web-app.js', lambda r: r.fulfill(
                    content_type='text/javascript', body=telegram_mock()))
                await page.route('https://sunparkspb.ru/**', lambda r: r.fulfill(
                    content_type='image/png', body=sample_png()))
                await page.goto(f'http://127.0.0.1:{server.server_port}/app-claude')
                await page.locator('#home-services [data-service=restaurant]').tap()
                await page.locator('#restaurant-menu').tap()
                action = page.get_by_role('button', name='Показать QR', exact=True)
                assert not await action.is_visible()
                await page.locator('.item-row').filter(has_text='Сырники').locator('.price').tap()
                await page.locator('#dish-add').tap()
                await page.locator('#cart-launcher').tap()
                assert await page.locator('#preorder-checkout').count() == 0
                total = await page.locator('#cart-total').text_content()
                before = len(requests)
                await action.tap()
                panel = page.get_by_role('dialog', name='QR-код', exact=True)
                img = panel.get_by_role('img', name='Демонстрационный QR-код SunPark')
                await img.wait_for()
                assert await img.evaluate("""async e=>{
                  await e.decode();
                  const qr=window.qrcode(0,'M');
                  qr.addData('SUNPARK-DEMO-QR'); qr.make();
                  return e.naturalWidth===e.naturalHeight && e.currentSrc===qr.createDataURL(8,32);
                }""")
                assert await panel.evaluate('e=>e.scrollWidth<=e.clientWidth')
                await panel.get_by_role('button', name='Закрыть окно').tap()
                assert not await panel.is_visible()
                assert await page.locator('#cart-total').text_content() == total
                assert len(requests) == before
                await page.locator('#cart-clear').tap()
                await page.locator('#cart-clear-yes').tap()
                assert not await action.is_visible()
                assert not errors, errors
                await page.close()
            await browser.close()
    finally:
        server.shutdown()


if __name__ == '__main__':
    asyncio.run(main())
