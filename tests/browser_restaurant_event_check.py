"""The event shows the complete cover and paginates inside the guest Mini App."""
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
                errors = []
                downloads = []
                page.on('download',lambda dl: downloads.append(dl))
                page.on('pageerror', lambda error: errors.append(str(error)))
                await page.route('https://telegram.org/js/telegram-web-app.js', lambda r: r.fulfill(
                    content_type='text/javascript', body=telegram_mock()+"\nsdk.safeAreaInset={top:24,bottom:16,left:0,right:0};sdk.contentSafeAreaInset={top:32,bottom:0,left:0,right:0};"))
                await page.route('https://sunparkspb.ru/**', lambda r: r.fulfill(
                    content_type='image/png', body=sample_png()))
                await page.goto(f'http://127.0.0.1:{server.server_port}/app-claude')
                main = page.get_by_role('button', name='Мероприятия: Новый год «A la Russ»', exact=True)
                await main.wait_for()
                await main.scroll_into_view_if_needed()
                await page.wait_for_function("()=>document.querySelector('#home-events canvas')?.hidden===false")
                assert await main.locator('canvas').evaluate("e=>e.width===800 && e.height===1132 && getComputedStyle(e).objectFit==='cover' && Math.abs(e.clientWidth/e.clientHeight-10/9)<0.02")
                assert await main.evaluate("""e=>{
                    const r=e.getBoundingClientRect(), grid=document.querySelector('#home-services');
                    const serviceCards=[...grid.querySelectorAll('[data-service]')];
                    const serviceSection=grid.closest('.home-services').getBoundingClientRect();
                    const caption=e.querySelector('.home-event-caption').getBoundingClientRect();
                    return serviceCards.length===4 && serviceCards.every(c=>c.getBoundingClientRect().bottom<=r.top)
                        && e.previousElementSibling===grid.closest('.home-services')
                        && Math.abs(r.width/serviceSection.width-.92)<.02
                        && Math.abs((r.left+r.right-serviceSection.left-serviceSection.right)/2)<1
                        && caption.height>=44;
                }""")
                if width==320:
                    await page.screenshot(path='/tmp/sunpark-edges-home.png')
                await main.tap()
                panel=page.get_by_role('dialog', name='Мероприятия')
                assert await panel.get_by_role('heading', name='Новый год «A la Russ»').is_visible()
                assert await panel.get_by_text('31 декабря · 22:00–04:00').is_visible()
                assert [line.replace('\xa0',' ').replace('\u202f',' ') for line
                        in await panel.locator('dd').all_text_contents()]==['17 000 ₽','9 000 ₽','3 000 ₽']
                assert await panel.get_by_role('link', name='Подробности: +7 911 714-40-12').get_attribute('href')=='tel:+79117144012'
                assert await panel.evaluate('e=>e.scrollWidth<=e.clientWidth')
                await panel.get_by_role('button', name='Смотреть афишу и меню').tap()
                poster=page.get_by_role('dialog', name='Афиша и меню')
                stage=poster.locator('.event-poster-page')
                canvas=stage.locator('canvas')
                prev=poster.get_by_role('button',name='← Назад', exact=True)
                next_page=poster.get_by_role('button',name='Дальше →',exact=True)
                assert not await poster.get_by_role('button',name='Увеличить').count()
                assert await prev.is_disabled()
                assert await stage.evaluate("e=>e.scrollWidth===e.clientWidth")
                # A trusted Chromium touch gesture, not a synthetic click.
                await page.wait_for_function("()=>document.querySelector('.event-poster-page')?.getAttribute('aria-busy')==='false'")
                await stage.scroll_into_view_if_needed()
                rect=await stage.bounding_box()
                cdp=await page.context.new_cdp_session(page)
                x=rect['x']+rect['width']*.75
                y=rect['y']+rect['height']*.5
                await cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
                await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x-105,'y':y}]})
                await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
                await poster.get_by_text('2 / 5', exact=True).wait_for()
                await stage.focus()
                await page.keyboard.press("ArrowLeft")
                await poster.get_by_text("1 / 5", exact=True).wait_for()
                rendered_sizes = []
                for i in range(1,6):
                    await poster.get_by_text(f'{i} / 5',exact=True).wait_for()
                    await page.wait_for_function(
                        "h=>{const s=document.querySelector('.event-poster-page');return s.getAttribute('aria-busy')==='false'&&s.firstElementChild.height===h}",arg=1353)
                    assert await canvas.evaluate("e=>e.width===800 && e.getContext('2d').getImageData(400,0,1,1).data[3]===255")
                    assert await stage.evaluate("""s=>{
                        const r=s.getBoundingClientRect(), c=s.firstElementChild, img=c.getBoundingClientRect();
                        return getComputedStyle(s).backgroundColor==='rgba(0, 0, 0, 0)'
                          && Math.abs(img.height-r.height)<1
                          && Math.abs(img.width/img.height-c.width/c.height)<0.012;
                    }""")
                    rendered_sizes.append(await canvas.evaluate('e=>[e.clientWidth,e.clientHeight]'))
                    if i==4 and width==320:
                        await page.screenshot(path='/tmp/sunpark-edges-menu.png')
                    if i==5:
                        assert await canvas.evaluate("""async e=>{
                            const w=e.width,h=e.height;
                            const original=new Image();
                            original.src=performance.getEntriesByType('resource').find(
                                x=>x.name.includes('/app-claude/event-2027-page-5.webp?')).name;
                            await original.decode();
                            const reference=document.createElement('canvas');
                            reference.width=w;reference.height=h;
                            const ref=reference.getContext('2d',{willReadFrequently:true});
                            ref.drawImage(original,0,0);
                            const before=ref.getImageData(0,0,w,h).data;
                            const after=e.getContext('2d').getImageData(0,0,w,h).data;
                            let left=0,right=0;
                            for(let i=0;i<after.length;i+=4){
                                if(before[i]===after[i]&&before[i+1]===after[i+1]&&before[i+2]===after[i+2]) continue;
                                const x=i/4%w,y=Math.floor(i/4/w);
                                if(y>=112 || (x>=112&&x<w-112)) return false;
                                if(after[i]-Math.max(after[i+1],after[i+2])>45){if(x<w/2)left++;else right++;}
                            }
                            return left>500&&right>500;
                        }""")
                        if width==390:
                            await canvas.screenshot(path='/tmp/sunpark-corners-page5.png')
                    if i<5:
                        await next_page.tap()
                assert len({tuple(size) for size in rendered_sizes})==1, rendered_sizes
                assert await next_page.is_disabled()
                assert await canvas.get_attribute('aria-label')=='Меню: горячее, десерт и напитки'
                await stage.focus()
                await page.keyboard.press('ArrowRight')
                await poster.get_by_text('5 / 5', exact=True).wait_for()
                await page.keyboard.press('ArrowLeft')
                await poster.get_by_text('4 / 5',exact=True).wait_for()
                await prev.tap()
                await poster.get_by_text("3 / 5", exact=True).wait_for()
                assert not downloads
                assert len(page.context.pages)==1 and await page.evaluate('window.__links.length===0')
                await poster.get_by_role('button',name='К мероприятию').tap()
                await panel.wait_for()
                await page.keyboard.press('Escape')
                assert not await panel.is_visible()
                assert await main.is_visible()
                await page.locator('#home-services [data-service=restaurant]').tap()
                assert await page.locator('#restaurant-menu').is_visible()
                assert not await page.locator('#restaurant-events').count()
                await page.get_by_role('button',name='На главную',exact=True).tap()
                await page.locator('#home-services [data-service=hotel]').tap()
                hotel=page.locator('#service-view')
                await hotel.get_by_role('heading',name='Отель',exact=True).wait_for()
                call=hotel.locator('a[href^="tel:"]')
                assert await call.count()==1
                assert await call.get_attribute('href')=='tel:+79119262650'
                assert await call.inner_text()=='+7 (911) 926-26-50'
                assert not errors, errors
                await page.close()
            await browser.close()
    finally:
        server.shutdown()


if __name__ == '__main__':
    asyncio.run(main())
