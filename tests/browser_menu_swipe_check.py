"""Use Chromium touch input, not synthetic DOM touch events."""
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


async def drag(cdp, x, y, dx, dy, before_release=None):
    def point(a, b):
        return dict(x=a, y=b, id=1)
    await cdp.send('Input.dispatchTouchEvent', dict(type='touchStart', touchPoints=[point(x,y)]))
    for step in range(1,10):
        await cdp.send('Input.dispatchTouchEvent', dict(type='touchMove', touchPoints=[
            point(x+dx*step/9, y+dy*step/9)]))
    if before_release:
        await before_release()
    await cdp.send('Input.dispatchTouchEvent', dict(type='touchEnd', touchPoints=[]))


async def main():
    fixture.bot = AppHarness()
    raw = (Path(__file__).resolve().parents[1] / 'worker.js').read_text()
    default = json.loads(re.search(r'const DEFAULT_MENU = (\{.*?\n\});', raw, re.S)[1])
    keys = ['hot','grill','sides']
    await fixture.bot.db_run("UPDATE config SET value=? WHERE key='menu'", json.dumps({
        'MENU': {k:default[k] for k in keys},
        'MENU_SECTIONS': [('Кухня',keys)],
    },ensure_ascii=False))
    server = ThreadingHTTPServer(('127.0.0.1',0),fixture.Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'), args=['--no-sandbox'])
            for width in (320,390,800):
                page=await browser.new_page(viewport={'width':width,'height':750},color_scheme='dark',is_mobile=True,has_touch=True,reduced_motion='no-preference' if width==390 else 'reduce')
                cdp=await page.context.new_cdp_session(page)
                page.set_default_timeout(5000)
                errors=[]
                page.on('pageerror',lambda e: errors.append(str(e)))
                mock=re.sub(r'window.Telegram.WebApp.initData=.*?;',lambda _: 'window.Telegram.WebApp.initData='+repr(signed(2))+';',telegram_mock(native_back=True),count=1)
                await page.route('https://telegram.org/js/telegram-web-app.js',lambda r:r.fulfill(content_type='text/javascript',body=mock))
                await page.route('https://sunparkspb.ru/**',lambda r:r.abort())
                await page.goto(f'http://127.0.0.1:{server.server_port}/app-claude')
                await page.locator('#home-services [data-service=restaurant]').tap()
                await page.locator('#restaurant-menu').tap()
                async def selected():
                    return await page.locator('#categories [aria-pressed=true]').get_attribute('data-category')
                async def on_card(dx,dy,plus=False,before_release=None,after_release=None):
                    card=page.locator('.item-row').first
                    target=card.locator('.item-add' if plus else '.item-open')
                    box=await target.bounding_box()
                    assert box is not None, (width,dx,dy)
                    x=box['x']+box['width']/2
                    await drag(cdp,x,box['y']+box['height']/2,dx,dy,before_release)
                    if after_release:
                        await after_release()
                    await page.locator('.menu-swipe-overlay').wait_for(state='detached')
                assert await selected()=='hot'
                async def while_dragged():
                    assert await selected()=='hot'
                    layer=page.locator('.menu-swipe-overlay')
                    assert await layer.get_attribute('aria-hidden')=='true'
                    assert await page.locator('.menu-swipe-neighbor .menu-swipe-label').inner_text()=='Мангал'
                    assert await page.locator('.menu-swipe-neighbor .item-row').count()>0
                    await page.wait_for_function("()=>{const e=document.querySelector('.menu-swipe-track');return e&&new DOMMatrix(getComputedStyle(e).transform).m41<-104;}")
                    shift=await page.locator('.menu-swipe-track').evaluate('(e)=>new DOMMatrix(getComputedStyle(e).transform).m41')
                    assert -108<shift<-104, (width,shift)
                    visible=await layer.evaluate('(e)=>{const a=e.getBoundingClientRect(),b=e.querySelector(".menu-swipe-neighbor").getBoundingClientRect();return a.right-b.left;}')
                    assert 90<visible<100, (width,visible)
                    if width==390 and os.environ.get('SWIPE_SCREENSHOT'):
                        await page.screenshot(path=os.environ['SWIPE_SCREENSHOT'])
                async def after_release():
                    if width==390:
                        assert await selected()=='hot'
                        assert await page.locator('.menu-swipe-overlay.is-settling').count()==1
                await on_card(-106,6,before_release=while_dragged,after_release=after_release)
                assert await selected()=='grill', (width,await selected())
                assert await page.locator('#dish-dialog').is_hidden()
                assert await page.locator('#cart-launcher').is_hidden()
                await on_card(-106,5,plus=True)
                assert await selected()=='sides'
                assert await page.locator('#cart-launcher').is_hidden()
                await on_card(-106,2)
                assert await selected()=='sides'  # no wrap
                await on_card(106,0)
                assert await selected()=='grill'
                async def short_preview():
                    assert await selected()=='grill'
                    assert await page.locator('.menu-swipe-neighbor .menu-swipe-label').inner_text()=='Гарниры и соусы'
                await on_card(-30,0,before_release=short_preview)
                assert await selected()=='grill'
                before=await page.locator('#app-scroll').evaluate('(e)=>e.scrollTop')
                await on_card(7,-155)
                assert await selected()=='grill'
                await page.wait_for_function('(before)=>document.querySelector("#app-scroll").scrollTop>before',arg=before)
                # Wait until the fling stops before measuring the sticky rail.
                await page.wait_for_timeout(420)
                await page.locator('#app-scroll').evaluate('(e)=>e.scrollTop=0')
                rail=await page.locator('#categories').bounding_box()
                x,y=rail['x']+rail['width']/2,rail['y']+rail['height']/2
                assert await page.evaluate('([x,y])=>!!document.elementFromPoint(x,y)?.closest("#categories")',[x,y]), (width, rail)
                await drag(cdp,x,y,-110,0)
                assert await selected()=='grill', (width,await selected())
                await page.locator('.item-row .item-open').first.tap()
                assert await page.locator('#dish-dialog').is_visible()
                box=await page.locator('#dish-name').bounding_box()
                await drag(cdp,box['x']+box['width']/2,box['y']+box['height']/2,-85,0)
                assert await selected()=='grill'
                assert await page.locator('#dish-dialog').is_visible()
                await page.locator('#close-dialog').tap()
                assert not errors, errors
                await page.close()
            await browser.close()
    finally:
        server.shutdown()
    print('Menu drag: preview before release, frame alignment, animated commit, short drag snap-back, edges, scroll, tabs and controls (320/390/800).')


if __name__=='__main__':
    asyncio.run(main())
