"""Verify the same-origin main-hall photos through the guest Mini App."""
import asyncio
import os
import threading
from http.server import ThreadingHTTPServer
from urllib.parse import urlparse

from playwright.async_api import async_playwright

import serve_mini_app as fixture
from browser_chat_layout_check import sample_png
from browser_services_check import telegram_mock
from restaurant_hall_assets import MAIN_HALL_PHOTOS, MAIN_HALL_VARIANTS
from test_mini_app import AppHarness


async def main():
    fixture.bot = AppHarness()
    server = ThreadingHTTPServer(('127.0.0.1', 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox'])
            for width in (320, 390):
                page = await browser.new_page(viewport={'width': width, 'height': 820}, is_mobile=True, has_touch=True, color_scheme='dark')
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                await page.route('https://telegram.org/js/telegram-web-app.js', lambda r: r.fulfill(
                    content_type='text/javascript', body=telegram_mock()))
                await page.route('https://sunparkspb.ru/**', lambda r: r.fulfill(content_type='image/png', body=sample_png()))
                await page.goto(f'http://127.0.0.1:{server.server_port}/app-claude')
                card = page.locator('#home-services [data-service=restaurant]')
                await card.scroll_into_view_if_needed()
                await page.wait_for_function("()=>document.querySelector('#home-services [data-service=restaurant] img')?.naturalWidth>0")
                assert urlparse(await card.locator('img').evaluate('e=>e.currentSrc')).path in dict(MAIN_HALL_VARIANTS[MAIN_HALL_PHOTOS[0]]).values()
                await card.tap()
                gallery = page.locator('#service-view .service-gallery')
                for i, url in enumerate(MAIN_HALL_PHOTOS, 1):
                    assert await gallery.locator('.service-photo').count() == 3
                    await gallery.get_by_text(f'{i} / 3', exact=True).wait_for()
                    img = gallery.get_by_alt_text(f'Основной зал SunPark, фото {i}', exact=True)
                    await img.wait_for()
                    await page.wait_for_function("i=>document.querySelectorAll('#service-view .service-photo')[i]?.querySelector('img')?.naturalWidth>0", arg=i-1)
                    assert urlparse(await img.evaluate('e=>e.currentSrc')).path in dict(MAIN_HALL_VARIANTS[url]).values()
                    if i < 3:
                        await gallery.get_by_role('button', name='Следующее фото').tap()
                assert await gallery.get_by_role('button', name='Следующее фото').is_disabled()
                assert not errors, errors
                await page.close()
            await browser.close()
    finally:
        server.shutdown()


if __name__ == '__main__':
    asyncio.run(main())
