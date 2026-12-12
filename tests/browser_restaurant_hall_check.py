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
from test_app_bookings import BookingHarness


async def swipe(page, track, dx, dy=0, check_motion=False):
    await track.scroll_into_view_if_needed()
    box = await track.bounding_box()
    x, y = box['x'] + box['width'] * (.78 if dx < 0 else .22), box['y'] + box['height'] * .65
    cdp = await page.context.new_cdp_session(page)
    async def touch(kind, x=x, y=y):
        await cdp.send('Input.dispatchTouchEvent', {
            'type': kind, 'touchPoints': [] if kind=='touchEnd' else [{'x':x, 'y':y}],
        })
    await touch('touchStart')
    for i in range(1, 13):
        await touch('touchMove', x + dx*i/12, y + dy*i/12)
        await page.wait_for_timeout(17)
        if i==6 and check_motion:
            assert 0 < await track.evaluate('e=>e.scrollLeft') < box['width']
    await touch('touchEnd')
    await cdp.detach()


async def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox'])
            for width, booking_ready in ((320, False), (390, True)):
                fixture.bot = BookingHarness() if booking_ready else AppHarness()
                page = await browser.new_page(viewport={'width': width, 'height': 820}, is_mobile=True, has_touch=True, color_scheme='dark')
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                await page.route('https://telegram.org/js/telegram-web-app.js', lambda r: r.fulfill(
                    content_type='text/javascript', body=telegram_mock()))
                await page.route('https://sunparkspb.ru/**', lambda r: r.fulfill(content_type='image/png', body=sample_png()))
                await page.goto(f'http://127.0.0.1:{server.server_port}/app-claude')
                order = [MAIN_HALL_PHOTOS[2], *MAIN_HALL_PHOTOS[:2]]
                for key in ('restaurant', 'wake', 'wave', 'hotel'):
                    card = page.locator(f'#home-services [data-service={key}]')
                    await card.scroll_into_view_if_needed()
                    if key=='restaurant':
                        await page.wait_for_function("()=>document.querySelector('#home-services [data-service=restaurant] img')?.naturalWidth>0")
                        assert urlparse(await card.locator('img').evaluate('e=>e.currentSrc')).path == order[0]
                    await card.tap()
                    gallery = page.locator('#service-view .service-gallery, #concept-view .service-gallery').filter(visible=True)
                    track = gallery.locator('.service-photos')
                    await track.wait_for()
                    assert await track.evaluate("e=>!!e.closest('#concept-view')") == (booking_ready and key in ('wake','hotel'))
                    assert await gallery.locator('.service-photo').count() == 3
                    await gallery.get_by_text('1 / 3', exact=True).wait_for()
                    distance = int((await track.bounding_box())['width'] * .66)
                    await swipe(page, track, -distance, check_motion=True)
                    await gallery.get_by_text('2 / 3', exact=True).wait_for()
                    await swipe(page, track, -distance)
                    await gallery.get_by_text('3 / 3', exact=True).wait_for()
                    assert await gallery.get_by_role('button', name='Следующее фото').is_disabled()
                    await swipe(page, track, distance)
                    await gallery.get_by_text('2 / 3', exact=True).wait_for()
                    await swipe(page, track, 0, -75)
                    await gallery.get_by_text('2 / 3', exact=True).wait_for()
                    await gallery.get_by_role('button', name='Предыдущее фото').tap()
                    await gallery.get_by_text('1 / 3', exact=True).wait_for()
                    if key=='restaurant':
                        for i, url in enumerate(order):
                            image = gallery.locator('.service-photo img').nth(i)
                            await page.wait_for_function("i=>document.querySelectorAll('#service-view .service-photo img')[i]?.naturalWidth>0", arg=i)
                            assert urlparse(await image.evaluate('e=>e.currentSrc')).path in dict(MAIN_HALL_VARIANTS[url]).values()
                    await page.locator('#app-nav [data-view=home]').click()
                assert not errors, errors
                print(f'{width}px: swiped all four sections, booking={booking_ready}')
                await page.close()
            await browser.close()
    finally:
        server.shutdown()


if __name__ == '__main__':
    asyncio.run(main())
