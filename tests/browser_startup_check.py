"""Exercise browser caching and the native back button with isolated Telegram and API fixtures."""
import asyncio
from collections import Counter
from http.server import ThreadingHTTPServer
import os
import threading
from tempfile import TemporaryDirectory
from urllib.parse import quote, urlsplit

from playwright.async_api import async_playwright, expect
import serve_mini_app as fixture
from browser_services_check import telegram_mock
from mini_app_claude import VERSIONED_ASSETS
from test_app_bookings import BookingHarness
from test_menu_preview import signed


class StartupHandler(fixture.Handler):
    requests = Counter()

    def do_GET(self):
        path = urlsplit(self.path).path
        self.requests[path] += 1
        if path == '/fixture-telegram.js':
            # The dev SDK deliberately skips fragments intended for the real Telegram client.
            content = '''
                const launchData = new URLSearchParams(location.hash.slice(1)).get('tgWebAppData');
                if (launchData) history.replaceState(null, '', location.pathname);
            ''' + telegram_mock(native_back=True) + '''
                if (launchData) sdk.initData = launchData;
                window.__earlyLaunchPresent = !!window.sunparkLaunch;
                sdk.safeAreaInset={top:32,bottom:16,left:0,right:0};
                sdk.contentSafeAreaInset={top:56,bottom:0,left:0,right:0};
            '''
            self.send_response(200)
            self.send_header('Content-Type', 'text/javascript')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(content.encode())
            return
        return super().do_GET()

    def do_POST(self):
        self.requests[urlsplit(self.path).path] += 1
        return super().do_POST()

    def end_headers(self):
        super().end_headers()
        if urlsplit(self.path).path == '/app-claude':
            # Substitute just the SDK URL. Request routing would disable HTTP caching.
            send = self.wfile.write
            def write_html(body):
                self.wfile.write = send
                return send(body.replace(b'https://telegram.org/js/telegram-web-app.js', b'/fixture-telegram.js'))
            self.wfile.write = write_html


async def verify_home(page):
    await expect(page.locator('#home-view')).to_be_visible()
    await expect(page.locator('#status')).to_be_hidden()
    await expect(page.locator('#tg-mock-back-btn')).to_be_hidden()
    await page.wait_for_function('() => {const leaf = document.querySelector(".complex-leaf"); return leaf.complete && leaf.naturalWidth > 0;}')


async def assert_cards(cards, heading, secondary):
    await cards.nth(1).wait_for(state='visible')
    metrics = await cards.evaluate_all('''(cards, [heading, secondary]) => {
        const a = cards[0], b = cards[1];
        const first = a.getBoundingClientRect(), second = b.getBoundingClientRect();
        return { gap: first.top === second.top ? second.left - first.right : second.top - first.bottom,
                 colors: [heading,secondary].map(selector => getComputedStyle(a.querySelector(selector)).color) };
    }''', [heading, secondary])
    assert abs(metrics['gap'] - 12) < 1, metrics
    assert metrics['colors'][0] == metrics['colors'][1], metrics


async def main():
    fixture.bot = BookingHarness()
    await fixture.bot.seed()
    server = ThreadingHTTPServer(('127.0.0.1', 0), StartupHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/app-claude'
    engine = os.environ.get('SUNPARK_BROWSER', 'chromium')
    # A persistent profile lets WebKit retain the HTTP cache between page lifetimes.
    with TemporaryDirectory(prefix='sunpark-browser-') as profile:
        await run_browser(profile, engine, url)
    server.shutdown()


async def run_browser(profile, engine, url):
    async with async_playwright() as playwright:
        launch_args = {} if engine == 'webkit' else {
            'executable_path': '/usr/bin/chromium',
            'args': ['--host-resolver-rules=MAP sunparkspb.ru ~NOTFOUND'],
        }
        context = await getattr(playwright, engine).launch_persistent_context(
            profile, headless=True, viewport={'width': 360, 'height': 800},
            is_mobile=True, has_touch=True, **launch_args,
        )
        page = await context.new_page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        operations = []
        page.on('request', lambda request: operations.append(request.post_data_json['operation'])
                if request.method == 'POST' and urlsplit(request.url).path == '/api/app' else None)
        await page.goto(url + '#tgWebAppData=' + quote(signed(), safe=''), wait_until='domcontentloaded')
        await verify_home(page)
        assert await page.evaluate('window.__earlyLaunchPresent && !window.sunparkLaunch')
        assert operations.count('bootstrap') == 1, operations
        await page.evaluate('document.fonts.ready')
        assert all(StartupHandler.requests[path] == 1 for path in VERSIONED_ASSETS), StartupHandler.requests
        for theme in ['light', 'dark']:
            await page.emulate_media(color_scheme=theme)
            await page.wait_for_function('(theme) => document.documentElement.dataset.theme === theme', arg=theme)
            await assert_cards(page.locator('.direction-grid .service-card'), 'strong', '.service-card-copy > span')
            await page.locator('[data-service=restaurant]').click()
            await expect(page.locator('.service-topline .back-link')).to_be_hidden()
            await expect(page.locator('.service-call')).to_be_visible()
            await page.locator('#restaurant-menu').click()
            await expect(page.locator('#back-to-sections')).to_be_hidden()
            await expect(page.get_by_role('heading', name='Меню ресторана')).to_be_visible()
            await assert_cards(page.locator('.item-row'), '.name', '.item-description')
            await page.locator('.item-add').first.click()
            await page.locator('#cart-launcher').click()
            await expect(page.locator('#cart-back')).to_be_hidden()
            await expect(page.locator('#tg-mock-back-btn')).to_be_visible()
            await page.locator('#tg-mock-back-btn').evaluate('button => button.click()')
            await expect(page.locator('#menu-view')).to_be_visible()
            await page.locator('#tg-mock-back-btn').evaluate('button => button.click()')
            await expect(page.locator('#service-view')).to_be_visible()
            await page.locator('#tg-mock-back-btn').evaluate('button => button.click()')
            await verify_home(page)
        await page.locator('[data-service=wave]').click()
        await expect(page.locator('#concept-back')).to_be_hidden()
        await assert_cards(page.locator('.concept-choice'), 'strong', 'small')
        await page.get_by_role('button', name='Выбрать дату', exact=True).click()
        await expect(page.get_by_role('heading', name='Дата и время')).to_be_visible()
        await page.locator('#tg-mock-back-btn').evaluate('button => button.click()')
        await expect(page.get_by_role('heading', name='Волна', exact=True)).to_be_visible()
        assert not errors, errors
        await page.close()

        warm_page = await context.new_page()
        warm_operations = []
        warm_page.on('request', lambda request: warm_operations.append(request.post_data_json['operation'])
                     if request.method == 'POST' and urlsplit(request.url).path == '/api/app' else None)
        before = StartupHandler.requests.copy()
        await warm_page.goto(url, wait_until='domcontentloaded')
        await verify_home(warm_page)
        assert all(StartupHandler.requests[path] == before[path] for path in VERSIONED_ASSETS), StartupHandler.requests
        assert warm_operations.count('bootstrap') == 1, warm_operations
        await warm_page.locator('[data-service=restaurant]').click()
        await expect(warm_page.locator('#cart-badge')).to_have_text('2')
        print(engine, 'native back, text, 12px gaps, warm launch and cart persistence passed')
        await context.close()


if __name__ == '__main__':
    asyncio.run(main())
