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


async def check_pull_to_close(page):
    await page.emulate_media(reduced_motion='no-preference')
    cdp = await page.context.new_cdp_session(page)
    handle = page.locator('#dish-drag-handle')
    dialog = page.locator('#dish-dialog')
    await page.wait_for_timeout(160)

    async def drag(distance):
        box = await handle.bounding_box()
        x, y = round(box['x'] + box['width'] / 2), round(box['y'] + 13)
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x':x,'y':y}]})
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x':x,'y':y+distance}]})
        follow = await dialog.evaluate('e => e.style.translate')
        assert follow == f'0px {distance}px', follow
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})

    await drag(28)
    await page.wait_for_function("() => document.querySelector('#dish-dialog').style.translate === ''")
    assert await dialog.is_visible()
    await drag(118)
    await dialog.wait_for(state='hidden')
    assert await page.evaluate("!document.body.classList.contains('modal-open')")
    await cdp.detach()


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
                await page.get_by_role('button', name=re.compile('^Сырники,')).tap()
                assert await page.locator('#dish-weight').inner_text() == '185 г'
                assert await page.locator('#dish-nutrition-values dd').all_text_contents() == ['215 ккал', '8,5 г', '12 г', '18 г']
                metrics = await page.locator('#dish-dialog').evaluate('(d)=>({scroll:d.scrollWidth, client:d.clientWidth, bottom:d.getBoundingClientRect().bottom, viewport:innerHeight, overflow:getComputedStyle(d).overflowX})')
                assert metrics['scroll'] <= metrics['client'] + 1 and metrics['bottom'] <= metrics['viewport'] + 1, (width, metrics)
                if width==390 and os.environ.get('DISH_SCREENSHOT'):
                    await page.screenshot(path=os.environ['DISH_SCREENSHOT'])
                await page.locator('#dish-add').tap()
                assert await page.locator('#cart-launcher').is_visible()
                if await page.locator('#dish-dialog').is_visible():
                    await page.locator('#close-dialog').tap()
                await page.get_by_role('button', name=re.compile('^Яйцо Бенедикт,')).tap()
                assert await page.locator('#dish-nutrition').is_hidden()
                assert await page.locator('#dish-facts').is_hidden()
                await page.locator('.option-choice', has_text='С форелью').tap()
                assert await page.locator('#dish-options').is_visible()
                assert await page.locator('#dish-toppings').is_visible()
                assert await page.evaluate('''() => {
                  const nodes=['dish-section','dish-name','dish-options','dish-toppings','dish-weight','dish-nutrition'].map(id=>document.getElementById(id));
                  return nodes.slice(1).every((n,i)=>n.getBoundingClientRect().top > nodes[i].getBoundingClientRect().top);
                }''')
                assert await page.locator('#dish-nutrition-values dd').first.evaluate('e => parseFloat(getComputedStyle(e).fontSize) >= 15')
                assert await page.locator('#dish-dialog').evaluate('e => e.scrollWidth <= e.clientWidth+1')
                assert await page.locator('#dish-nutrition-values dd').first.inner_text() == '190 ккал'
                await page.locator('.option-choice', has_text='С ростбифом').tap()
                assert await page.locator('#dish-nutrition-values dd').first.inner_text() == '195 ккал'
                await page.keyboard.press('Escape')
                assert await page.locator('#dish-dialog').is_hidden()
                await page.get_by_role('button', name=re.compile('^Омлет')).tap()
                assert await page.locator('#dish-weight').is_hidden()
                assert await page.locator('#dish-nutrition').is_hidden()
                assert await page.locator('#dish-description').is_visible()
                await check_pull_to_close(page)
                await page.get_by_role('button', name=re.compile('^Омлет')).tap()
                await page.locator('#close-dialog').tap()
                assert await page.locator('#dish-dialog').is_hidden()
                assert not errors, errors
                await page.close()
            await browser.close()
    finally:
        server.shutdown()
    print('Dish sheet: 3 viewport sizes; nutrition, variants, fallback, cart and dismissal work.')


if __name__ == '__main__':
    asyncio.run(main())
