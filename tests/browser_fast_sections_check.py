"""Authenticated fast paths keep fresh server reads at the booking and menu boundaries."""
import asyncio
import os
import threading
from http.server import ThreadingHTTPServer

from playwright.async_api import async_playwright, expect
import serve_mini_app as fixture
from browser_services_check import telegram_mock
from test_app_bookings import BookingHarness


async def check_warmup(browser, url, expire):
    page = await browser.new_page(viewport={'width': 360, 'height': 740}, is_mobile=True)
    photo_started, release_photo, catalog_requested = asyncio.Event(), asyncio.Event(), asyncio.Event()
    await page.add_init_script('''{
        window.catalogPriorities = [];
        const fetch = window.fetch;
        window.fetch = function(url, options) {
            if (url === '/api/app' && JSON.parse(options.body).operation === 'catalog') {
                window.catalogPriorities.push(options.priority);
            }
            return fetch.call(this, url, options);
        };
    }''')

    async def hold_photo(route):
        photo_started.set()
        await release_photo.wait()
        await route.continue_()

    async def api(route):
        if route.request.post_data_json['operation'] == 'catalog':
            catalog_requested.set()
        await route.continue_()

    await page.route('**/api/app', api)
    await page.route('**/photos/wave-1-*.webp', hold_photo)
    await page.route('https://telegram.org/js/telegram-web-app.js',
                     lambda route: route.fulfill(content_type='application/javascript', body=telegram_mock()))
    await page.goto(url, wait_until='domcontentloaded')
    await expect(page.locator('#home-view')).to_be_visible()
    await asyncio.wait_for(photo_started.wait(), 5)
    await page.evaluate('''() => new Promise(resolve => {
        requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(resolve, 50)));
    })''')
    assert not catalog_requested.is_set()
    async with page.expect_response(lambda response: response.url.endswith('/api/app') and
                                    response.request.post_data_json['operation'] == 'catalog') as fetched:
        release_photo.set()
    assert 'groups' in await (await fetched.value).json()
    await page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
    assert await page.evaluate('window.catalogPriorities') == ['low']
    if expire:
        await page.evaluate('() => { const now = Date.now; Date.now = () => now() + 61000; }')
    await page.locator('[data-service=restaurant]').click()
    await page.locator('#restaurant-menu').click()
    await expect(page.locator('.item-add').first).to_be_visible()
    assert await page.evaluate('window.catalogPriorities') == (['low', 'auto'] if expire else ['low'])
    await page.close()


async def main():
    fixture.bot = BookingHarness()
    await fixture.bot.seed()
    server = ThreadingHTTPServer(('127.0.0.1', 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as playwright:
            engine = os.environ.get('SUNPARK_BROWSER', 'chromium')
            args = {'executable_path': '/usr/bin/chromium'} if engine == 'chromium' else {}
            browser = await getattr(playwright, engine).launch(**args)
            page = await browser.new_page(viewport={'width': 360, 'height': 740}, is_mobile=True)
            await page.add_init_script("Object.defineProperty(navigator, 'connection', {value:{saveData:true}})")
            errors, requests, menus = [], [], []
            pending_menu = asyncio.Event()
            offers_started, release_offers = asyncio.Event(), asyncio.Event()
            page.on('pageerror', lambda error: errors.append(str(error)))

            async def handle_api(route):
                payload = route.request.post_data_json
                requests.append(payload)
                if payload.get('action') == 'offers':
                    offers_started.set()
                    await release_offers.wait()
                if payload['operation'] == 'catalog':
                    menus.append(payload)
                    if len(menus) == 1:
                        await pending_menu.wait()
                        await route.fulfill(status=503, content_type='application/json', body='{"error":"Повторите запрос"}')
                        return
                await route.continue_()

            await page.route('**/api/app', handle_api)
            await page.route('https://sunparkspb.ru/**', lambda route: route.abort())
            await page.route('https://telegram.org/js/telegram-web-app.js',
                             lambda route: route.fulfill(content_type='application/javascript', body=telegram_mock()))
            url = f'http://127.0.0.1:{server.server_port}/app-claude'
            await page.goto(url)
            home = page.locator('#app-nav [data-view=home]')
            await page.locator('[data-service=hotel]').click()
            await page.get_by_role('button', name='Выбрать даты', exact=True).click()
            await expect(page.get_by_role('heading', name='Даты и гости')).to_be_visible()
            await home.click()
            await page.locator('[data-service=wave]').click()
            await expect(page.get_by_role('heading', name='Волна', exact=True)).to_be_visible()
            assert [r['operation'] for r in requests] == ['bootstrap'], requests
            assert requests[0]['compact'] is True
            await page.get_by_role('button', name='Выбрать дату', exact=True).click()
            await expect(page.get_by_role('heading', name='Дата и время')).to_be_visible()
            assert requests[-1]['action'] == 'availability'

            # A user can move between directions while public offers are refreshing.
            await page.evaluate('() => { const now = Date.now; Date.now = () => now() + 61000; }')
            await home.click()
            await page.locator('[data-service=wave]').click()
            await asyncio.wait_for(offers_started.wait(), 5)
            await home.click()
            await page.locator('[data-service=hotel]').click()
            release_offers.set()
            await page.get_by_role('button', name='Выбрать даты', exact=True).click()
            await expect(page.get_by_role('heading', name='Даты и гости')).to_be_visible()
            assert [r['action'] for r in requests if r.get('action')] == ['availability', 'offers']

            await home.click()
            await page.locator('[data-service=restaurant]').click()
            await page.locator('#restaurant-menu').click()
            await expect(page.locator('#menu-pending')).to_contain_text('Загружаем меню')
            assert len(menus) == 1, menus  # Early tap shares the restaurant's request.
            pending_menu.set()
            await page.get_by_role('button', name='Попробовать снова').click()
            await page.locator('.item-add').first.click()
            await expect(page.locator('#cart-badge')).to_have_text('1')
            await home.click()
            await page.locator('[data-service=restaurant]').click()
            await expect(page.locator('#cart-launcher')).to_be_visible()
            assert len(menus) == 2, menus
            assert not errors, errors
            await page.close()
            for expire in [False, True]:
                await check_warmup(browser, url, expire)
            await browser.close()
            print(engine, 'compact home, live availability, shared offers, Save-Data, idle menu warmup, expiry, retry and cart passed')
    finally:
        server.shutdown()


if __name__ == '__main__':
    asyncio.run(main())
