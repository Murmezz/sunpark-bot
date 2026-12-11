"""Authenticated guest check for the preview dish sheet with a local menu fixture."""
import asyncio
import json
import os
import re
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

from playwright.async_api import async_playwright

import serve_mini_app as fixture
from browser_services_check import telegram_mock
from test_mini_app import AppHarness
from test_menu_preview import signed


async def main():
    fixture.bot = AppHarness()
    raw = (Path(__file__).resolve().parents[1] / 'worker.js').read_text()
    default = json.loads(re.search(r'const DEFAULT_MENU = (\{.*?\n\});', raw, re.S)[1])
    await fixture.bot.db_run("UPDATE config SET value=? WHERE key='menu'", json.dumps({
        'MENU': {'breakfast': default['breakfast']},
        'MENU_SECTIONS': [('Кухня', ['breakfast'])],
    }, ensure_ascii=False))
    server = ThreadingHTTPServer(('127.0.0.1', 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox'])
            for width, height, theme in [(320,560,'dark'), (390,780,'light'), (820,640,'dark')]:
                page = await browser.new_page(viewport={'width': width, 'height': height}, color_scheme=theme, is_mobile=True, has_touch=True)
                page.set_default_timeout(5000)
                await page.emulate_media(reduced_motion='reduce')
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                mock = re.sub(r'window.Telegram.WebApp.initData=.*?;', lambda _: 'window.Telegram.WebApp.initData=' + repr(signed(2)) + ';', telegram_mock(), count=1)
                await page.route('https://telegram.org/js/telegram-web-app.js', lambda r: r.fulfill(content_type='text/javascript', body=mock))
                await page.route('https://sunparkspb.ru/**', lambda r: r.abort())
                await page.goto(f'http://127.0.0.1:{server.server_port}/app-claude')
                await page.locator('#home-services [data-service=restaurant]').tap()
                await page.locator('#restaurant-menu').tap()
                row = page.locator('.item-row').filter(has_text='Сырники')
                await row.locator('.price').tap()
                assert await page.locator('#dish-dialog').is_visible()
                assert await page.locator('#dish-weight').inner_text() == '185 г'
                assert await page.locator('#dish-nutrition-values dd').count() == 4
                assert await page.locator('#dish-topping-summary').inner_text() == 'Без топинга'
                assert await page.locator('#dish-toppings').get_attribute('open') is None
                if width==390 and os.environ.get('DISH_SCREENSHOT'):
                    await page.screenshot(path=os.environ['DISH_SCREENSHOT'])
                await page.locator('#close-dialog').tap()
                await row.scroll_into_view_if_needed()
                box=await row.bounding_box()
                await page.touchscreen.tap(box['x']+8,box['y']+box['height']/2)
                assert await page.locator('#dish-dialog').is_visible()
                await page.locator('#close-dialog').tap()
                await row.locator('.item-add').tap()
                assert await page.locator('#dish-toppings').get_attribute('open') is not None
                assert await page.locator('#dish-toppings .dish-topping-choice').count() == 9
                await page.get_by_role('button',name=re.compile('^Сыр.*140')).tap()
                assert await page.locator('#dish-topping-summary').inner_text() == 'Сыр'
                assert '660 ₽' in await page.locator('#dish-add').inner_text()
                await page.locator('#dish-add').tap()
                assert await page.locator('#dish-dialog').is_hidden()
                await row.locator('.item-add').tap()
                await page.get_by_role('button',name=re.compile('^Сыр.*140')).tap()
                await page.locator('#dish-add').tap()
                assert '1 320 ₽' == await page.locator('#cart-launcher-total').inner_text()
                await row.locator('.item-add').tap()
                await page.get_by_role('button',name=re.compile('^Бекон.*140')).tap()
                await page.get_by_role('button',name=re.compile('^Зелень.*50')).tap()
                assert await page.locator('#dish-topping-summary').inner_text() == 'Зелень, Бекон'
                assert '710 ₽' in await page.locator('#dish-add').inner_text()
                await page.get_by_role('button',name='Без топинга',exact=True).tap()
                assert await page.locator('#dish-topping-summary').inner_text() == 'Без топинга'
                assert '520 ₽' in await page.locator('#dish-add').inner_text()
                await page.locator('#dish-add').tap()
                await row.locator('.item-minus').tap()
                assert await page.locator('#dish-existing').get_attribute('open') is not None
                assert await page.locator('#dish-existing-lines button').count() == 2
                await page.locator('#close-dialog').tap()
                await page.locator('#cart-launcher').tap()
                assert await page.locator('.cart-row-name').all_text_contents() == ['Сырники · Сыр','Сырники']
                assert '1 840 ₽' == await page.locator('#cart-total').inner_text()
                await page.locator('.cart-row').first.locator('.cart-product').tap()
                assert await page.locator('#dish-topping-edit').inner_text() == 'Топинги: Сыр'
                assert await page.locator('#dish-toppings').is_hidden()
                await page.locator('#close-dialog').tap()
                await page.reload()
                await page.locator('#home-services [data-service=restaurant]').tap()
                await page.locator('#restaurant-menu').tap()
                await page.locator('#cart-launcher').tap()
                assert '1 840 ₽' == await page.locator('#cart-total').inner_text()
                assert not errors, errors
                await page.close()
            await browser.close()
    finally:
        server.shutdown()
    print('3 viewport sizes: whole card, portion options, no topping, totals and saved cart pass.')


if __name__ == '__main__':
    asyncio.run(main())
