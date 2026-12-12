"""Authenticated preview: free herbs in the real dish sheet and basket."""
import asyncio
import json
import os
import re
import threading
from http.server import ThreadingHTTPServer

from playwright.async_api import async_playwright

import serve_mini_app as fixture
from browser_services_check import telegram_mock
from test_menu_preview import signed
from test_menu_toppings import MENU
from test_mini_app import AppHarness


async def main():
    fixture.bot = AppHarness()
    await fixture.bot.db_run("UPDATE config SET value=? WHERE key='menu'", json.dumps({
        'MENU': {'hot_drinks': MENU['hot_drinks']},
        'MENU_SECTIONS': [('Напитки', ['hot_drinks'])],
    }, ensure_ascii=False))
    server = ThreadingHTTPServer(('127.0.0.1', 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox'])
            for width in (320, 390):
                page = await browser.new_page(viewport={'width': width, 'height': 780}, is_mobile=True, has_touch=True)
                page.set_default_timeout(5000)
                await page.emulate_media(reduced_motion='reduce')
                mock = re.sub(r'window.Telegram.WebApp.initData=.*?;', lambda _: 'window.Telegram.WebApp.initData=' + repr(signed(2)) + ';', telegram_mock(), count=1)
                await page.route('https://telegram.org/js/telegram-web-app.js', lambda r: r.fulfill(content_type='text/javascript', body=mock))
                await page.route('https://sunparkspb.ru/**', lambda r: r.abort())
                await page.goto(f'http://127.0.0.1:{server.server_port}/app-claude')
                await page.locator('#home-services [data-service=restaurant]').tap()
                await page.locator('#restaurant-menu').tap()
                paid = page.locator('.item-row').filter(has_text='Топпинги')
                assert 'мята' not in (await paid.inner_text()).lower()
                assert '70 ₽' in await paid.inner_text()
                for name, price in (('Чай', 350), ('Капучино', 290)):
                    row = page.locator('.item-row').filter(has_text=name)
                    await row.locator('.item-add').tap()
                    for text in ('Мята', 'Чабрец'):
                        await page.get_by_role('button', name=re.compile('^' + text + r'\s*Бесплатно')).tap()
                    assert f'{price} ₽' in await page.locator('#dish-add').inner_text()
                    if name == 'Капучино':
                        await page.get_by_role('button', name=re.compile(r'^Лимон\s*\+70 ₽')).tap()
                        assert '360 ₽' in await page.locator('#dish-add').inner_text()
                    await page.locator('#dish-add').tap()
                await page.locator('#cart-launcher').tap()
                assert await page.locator('#cart-total').inner_text() == '710 ₽'
                names = await page.locator('.cart-row-name').all_text_contents()
                assert all('Мята · Чабрец' in text for text in names), names
                await page.close()
            await browser.close()
    finally:
        server.shutdown()
    print('320px, 390px: tea and cappuccino, free herbs, paid lemon, standalone row and basket pass.')


if __name__ == '__main__':
    asyncio.run(main())
