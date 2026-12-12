"""Verify the restaurant event listing in the guest development Mini App."""
import asyncio
import os
import threading
from http.server import ThreadingHTTPServer

from playwright.async_api import async_playwright

import serve_mini_app as fixture
from browser_chat_layout_check import sample_png
from browser_services_check import telegram_mock
from test_mini_app import AppHarness

PDF_URL = 'https://sunparkgb.github.io/New-Year-/New2027%20%282%29.pdf'


async def main():
    fixture.bot = AppHarness()
    server = ThreadingHTTPServer(('127.0.0.1', 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox'])
            for width, theme in [(320, 'dark'), (390, 'light')]:
                page = await browser.new_page(viewport={'width': width, 'height': 740}, color_scheme=theme, is_mobile=True, has_touch=True)
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                await page.route('https://telegram.org/js/telegram-web-app.js', lambda r: r.fulfill(
                    content_type='text/javascript', body=telegram_mock()))
                await page.route('https://sunparkspb.ru/**', lambda r: r.fulfill(
                    content_type='image/png', body=sample_png()))
                await page.goto(f'http://127.0.0.1:{server.server_port}/app-claude')
                await page.locator('#home-services [data-service=restaurant]').tap()
                await page.get_by_role('button', name='Мероприятия', exact=True).tap()
                panel = page.get_by_role('dialog', name='Мероприятия')
                assert await panel.get_by_role('heading', name='Новый год «A la Russ»').is_visible()
                assert await panel.get_by_text('31 декабря · 22:00–04:00').is_visible()
                assert [line.replace('\xa0', ' ').replace('\u202f', ' ') for line
                        in await panel.locator('dd').all_text_contents()] == ['17 000 ₽', '9 000 ₽', '3 000 ₽']
                assert await panel.get_by_role('link', name='Афиша и меню (PDF)').get_attribute('href') == PDF_URL
                assert await panel.get_by_role('link', name='Подробности: +7 911 714-40-12').get_attribute('href') == 'tel:+79117144012'
                assert await panel.evaluate('e=>e.scrollWidth<=e.clientWidth')
                await panel.get_by_role('link', name='Афиша и меню (PDF)').tap()
                assert await page.evaluate('window.__links') == [PDF_URL]
                await panel.get_by_role('button', name='Закрыть окно').tap()
                assert not await panel.is_visible()
                assert await page.locator('#restaurant-menu').is_visible()
                await page.get_by_role('button', name='Мероприятия', exact=True).tap()
                await page.keyboard.press('Escape')
                assert not await panel.is_visible()
                assert not errors, errors
                await page.close()
            await browser.close()
    finally:
        server.shutdown()


if __name__ == '__main__':
    asyncio.run(main())
