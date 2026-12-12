"""Verify the guest wave catalog from the actual Mini App entry."""
import asyncio
import os
import threading
from http.server import ThreadingHTTPServer

from playwright.async_api import async_playwright

import serve_mini_app as fixture
from browser_chat_layout_check import sample_png
from browser_services_check import telegram_mock
from test_mini_app import AppHarness


async def main():
    fixture.bot = AppHarness()
    server = ThreadingHTTPServer(('127.0.0.1', 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox'])
            for width, theme in [(320, 'dark'), (390, 'light')]:
                page = await browser.new_page(viewport={'width': width, 'height': 740}, color_scheme=theme, is_mobile=True, has_touch=True)
                errors=[]
                page.on('pageerror', lambda error: errors.append(str(error)))
                await page.route('https://telegram.org/js/telegram-web-app.js', lambda r: r.fulfill(
                    content_type='text/javascript', body=telegram_mock()))
                await page.route('https://sunparkspb.ru/**', lambda r: r.fulfill(content_type='image/png', body=sample_png()))
                await page.goto(f'http://127.0.0.1:{server.server_port}/app-claude')
                await page.locator('#home-services [data-service=wave]').tap()
                region=page.get_by_role('region',name='Форматы и цены')
                await region.wait_for()
                groups=region.locator('.wave-group')
                titles=['Групповое катание','Индивидуальное катание','Пакет «Начинающий сёрфер»',
                        'Аренда всей волны','Инструктор','Абонемент','Перед посещением']
                assert await groups.locator('.wave-group-title strong').all_text_contents()==titles
                for i,(title,number) in enumerate(zip(titles,[2,2,1,1,5,1,0])):
                    group=groups.nth(i)
                    summary=group.locator(':scope > summary')
                    assert not await group.locator('.wave-group-content').is_visible()
                    await summary.tap()
                    assert await group.locator('.wave-group-content > p').first.is_visible()
                    rows=group.locator('.wave-rate')
                    assert await rows.count()==number
                    for j in range(number):
                        detail=rows.nth(j).locator('p')
                        assert not await detail.is_visible()
                        await rows.nth(j).locator('summary').tap()
                        assert await detail.is_visible()
                        await rows.nth(j).locator('summary').tap()
                    if title=='Аренда всей волны':
                        price=(await rows.first.locator('strong').inner_text()).replace('\u00a0',' ').replace('\u202f',' ')
                        assert price=='25 000 ₽'
                    if title=='Перед посещением':
                        assert await group.get_by_role('link',name='Полные правила SunPark').get_attribute('href')=='https://sunparkspb.ru/waverules/'
                    if i==0 and width==320:
                        await summary.scroll_into_view_if_needed()
                        await page.screenshot(path='/tmp/sunpark-wave-preview.png')
                    assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                    await summary.tap()
                assert await region.get_by_role('link',name='Прайс на сайте SunPark').get_attribute('href')=='https://sunparkspb.ru/surfprice/'
                await page.get_by_role('button',name='На главную',exact=True).tap()
                await page.locator('#home-services [data-service=restaurant]').tap()
                assert await page.locator('#restaurant-menu').is_visible()
                assert not await page.locator('.wave-catalog').count()
                assert not errors, errors
                await page.close()
            await browser.close()
    finally:
        server.shutdown()


if __name__=='__main__':
    asyncio.run(main())
