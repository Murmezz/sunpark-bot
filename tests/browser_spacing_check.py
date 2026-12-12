"""Measure the shared gutters and spacing rhythm in guest previews using fixtures only."""
import asyncio
import os
import re
import json
from pathlib import Path
import threading
from http.server import ThreadingHTTPServer

from playwright.async_api import async_playwright

import serve_mini_app as fixture
from browser_chat_layout_check import sample_png
from browser_services_check import telegram_mock
from test_mini_app import AppHarness


async def check_page(browser, origin, width, height, theme):
    page=await browser.new_page(viewport={'width':width,'height':height},
                                color_scheme=theme,is_mobile=True,has_touch=True)
    page.set_default_timeout(5500)
    await page.emulate_media(reduced_motion='reduce')
    errors=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    await page.route('https://telegram.org/js/telegram-web-app.js',lambda r:r.fulfill(
        content_type='text/javascript',body=telegram_mock()))
    await page.route('https://sunparkspb.ru/**',lambda r:r.fulfill(content_type='image/png',body=sample_png()))
    await page.goto(origin+'/app-claude')
    await page.locator('#app-shell').wait_for()
    expected=16 if width<600 else 20
    shell=page.locator('#app-shell')
    assert await shell.evaluate('e=>parseFloat(getComputedStyle(e).paddingInlineStart)')==expected
    assert await shell.evaluate('e=>parseFloat(getComputedStyle(e).paddingInlineEnd)')==expected

    async def spacing(selector, name, value):
        measured=await page.locator(selector).first.evaluate('(e,p)=>parseFloat(getComputedStyle(e)[p])',name)
        assert abs(measured-value)<.5,(selector,name,measured,value)

    async def capture(label):
        assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        if width==390:
            await page.screenshot(path=f'/tmp/sp-spacing-{label}.png')

    await spacing('.direction-grid','columnGap',12)
    await spacing('.direction-grid .service-card-copy','paddingLeft',12)
    await capture('home')
    for section in ['wake','wave','hotel']:
        await page.locator(f'#home-services [data-service={section}]').tap()
        await spacing('.service-view > .page-title','marginBottom',8)
        await capture(section)
        await page.locator('#app-nav [data-view=home]').tap()
    await page.locator('#home-services [data-service=restaurant]').tap()
    await spacing('.service-view > .page-title','marginBottom',8)
    await capture('restaurant')
    await page.locator('#restaurant-menu').tap()
    await spacing('#items','rowGap',12)
    await spacing('#categories','paddingTop',8)
    await spacing('#categories','paddingBottom',8)
    await capture('menu')
    row=page.locator('.item-row').filter(has_text='Сырники')
    await row.locator('.price').tap()
    await spacing('#dish-options','marginTop',12)
    await spacing('#dish-facts','marginTop',12)
    await spacing('#dish-toppings','marginTop',12)
    await capture('dish')
    await page.locator('#dish-add').tap()
    await page.locator('#cart-launcher').tap()
    await spacing('.cart-summary','paddingTop',16)
    await spacing('.cart-row','paddingTop',16)
    await capture('cart')
    await page.locator('#app-nav [data-view=plans]').tap()
    await page.locator('#concept-view').wait_for()
    await capture('plans')
    await page.locator('#app-nav [data-view=inbox]').tap()
    await page.get_by_role('heading',name='Сообщения',exact=True).wait_for()
    await capture('inbox')
    await page.locator('#app-nav [data-view=home]').tap()
    await page.locator('#home-services [data-service=restaurant]').tap()
    await page.locator('#restaurant-banquet').tap()
    await page.locator('.request-body').first.wait_for()
    await capture('booking')
    await page.get_by_role('button',name='Дата банкета',exact=True).tap()
    await page.locator('#picker-dialog[open] .calendar-days').wait_for()
    await capture('calendar')
    assert not errors,errors
    await page.close()


async def main():
    fixture.bot=AppHarness()
    raw=(Path(__file__).resolve().parents[1]/'worker.js').read_text()
    default=json.loads(re.search(r'const DEFAULT_MENU = (\{.*?\n\});',raw,re.S)[1])
    await fixture.bot.db_run("UPDATE config SET value=? WHERE key='menu'",json.dumps({
        'MENU':{'breakfast':default['breakfast']},'MENU_SECTIONS':[('Кухня',['breakfast'])]
    },ensure_ascii=False))
    server=ThreadingHTTPServer(('127.0.0.1',0),fixture.Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        async with async_playwright() as p:
            browser=await p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),args=['--no-sandbox'])
            for width,height,theme in [(320,640,'light'),(390,844,'dark'),(820,800,'light')]:
                await check_page(browser,f'http://127.0.0.1:{server.server_port}',width,height,theme)
                print(f'{width}px: guest spacing, forms, and fixed controls OK',flush=True)
            await browser.close()
    finally:
        server.shutdown()


if __name__=='__main__':
    asyncio.run(main())
