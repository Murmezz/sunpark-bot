"""Global bilingual/colloquial search through the real preview UI, with local menu data."""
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
    default['halloween'] = {'title': 'Halloween-меню', 'items': [
        ['Тыквенная панна-котта', 'Десерт из Halloween-меню', '500 ₽'],
        ['Ведьмино болото · алкогольный + десерт', 'Алкогольный коктейль и десерт из Halloween-меню', '900 ₽'],
        ['Ведьмино болото · безалкогольный + десерт', 'Безалкогольный коктейль и десерт из Halloween-меню', '850 ₽'],
    ]}
    snapshot=os.environ.get('SUNPARK_MENU_FIXTURE')
    if snapshot:
        menu=json.loads(Path(snapshot).read_text())
        default=menu['MENU']
        sections=menu['MENU_SECTIONS']
        default['halloween']={'title':'Хэллоуин','items':[
            ['Ведьмино болото · алкогольный + десерт','Алкогольный коктейль','900 ₽']
        ]}
    keys = ('breakfast', 'kids', 'sides', 'beer', 'cocktails', 'cold_drinks', 'strong', 'hot_drinks', 'halloween')
    await fixture.bot.db_run("UPDATE config SET value=? WHERE key='menu'", json.dumps({
        'MENU': default if snapshot else {k: default[k] for k in keys},
        'MENU_SECTIONS': sections+[('Сезонное',['halloween'])] if snapshot else [
            ('Кухня', list(keys[:3])), ('Бар', list(keys[3:-1])), ('Сезонное', ['halloween'])],
    }, ensure_ascii=False))
    server = ThreadingHTTPServer(('127.0.0.1', 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/usr/bin/chromium'), args=['--no-sandbox'])
            page = await browser.new_page(viewport={'width': 390, 'height': 750}, color_scheme='dark', is_mobile=True, has_touch=True)
            page.set_default_timeout(6000)
            await page.emulate_media(reduced_motion='reduce')
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            mock = re.sub(r'window.Telegram.WebApp.initData=.*?;', lambda _: 'window.Telegram.WebApp.initData=' + repr(signed(2)) + ';', telegram_mock(), count=1)
            await page.route('https://telegram.org/js/telegram-web-app.js', lambda r: r.fulfill(content_type='text/javascript', body=mock))
            await page.route('https://sunparkspb.ru/**', lambda r: r.abort())
            await page.goto(f'http://127.0.0.1:{server.server_port}/app-claude')
            await page.locator('#home-services [data-service=restaurant]').tap()
            await page.locator('#restaurant-menu').tap()
            assert not await page.get_by_role('button',name='Сезонное',exact=True).count()
            field = page.locator('#search')
            if not await field.is_visible():
                await page.locator('.menu-search-shortcut').tap()

            async def find(query):
                await field.fill(query)
                return await page.locator('#items .name').all_text_contents()
            for word in ('пивасик', 'пивко', 'пивом', 'пивка'):
                hits = await find(word)
                assert any('Шпатен' in name for name in hits), (word, hits)
            for word in ('сырнички', 'сырнки', 'сырников'):
                hits = await find(word)
                assert hits and hits[0] == 'Сырники', (word, hits)
            for word in ('ром', 'рома'):
                hits = await find(word)
                assert 'Мохито' in hits and 'Лонг Айленд' in hits, (word, hits)
                assert not any('Шпатен' in name for name in hits), (word, hits)
                assert set(await page.locator('#items .subsection').all_text_contents()) == {default['strong']['title'], default['cocktails']['title']}, (word, hits)
            expected_bar = [row[0] for row in default['cocktails']['items']]
            expected_others = ['Молочный коктейль', 'Фрозен мохито']
            for word in ('коктейль', 'коктейля', 'коктейлей', 'коктейли', 'кокйтейли', 'коктель', 'cocktails'):
                hits = await find(word)
                assert hits == expected_bar + expected_others, (word, hits)
            assert await find('молочный коктейль') == ['Молочный коктейль']
            hits = await find('бенедикт с форелью')
            assert hits == ['Яйцо Бенедикт'], hits
            hits = await find('мохито')
            assert hits and hits[0] == 'Мохито', hits
            aliases={
                'aperol':'Апероль Спритц','Aperol Spritz':'Апероль Спритц',
                'negroni':'Негрони','mojito':'Мохито','long island iced tea':'Лонг Айленд',
                'flat white':'Флэт уайт','french fries':'Картофель фри','syrniki':'Сырники',
                'eggs benedict with trout':'Яйцо Бенедикт',
                'Jack Daniels':'Виски Джек Дэниэлс',"Jack Daniel's":'Виски Джек Дэниэлс',
                'skrembl':'Омлет / яичница / скрембл / пашот',
            }
            for query,first in aliases.items():
                hits=await find(query)
                assert hits and hits[0]==first,(query,hits)
            for query in ('скотч','скотча','scotch','Scotch whisky','blended malt'):
                assert await find(query)==['Виски Манки Шолдер'],query
            for query in ('бурбон','бурбона','bourbon'):
                assert await find(query)==['Виски Джек Дэниэлс'],query
            for query in ('ведьмино болото','хэллоуин','Halloween','кораблестроение'):
                assert not await find(query),query
            if snapshot:
                labels_source=(Path(__file__).resolve().parents[1]/'src/dish_topping_assets.py').read_text()
                label_blocks=re.search(r'const currentMenuLabels=\{(.*?)\n  \};',labels_source,re.S)[1]
                labels=json.loads('{'+label_blocks.rstrip().removesuffix(',')+'}')
                checked=0
                misses=[]
                for _title,categories in sections:
                    for key in categories:
                        category=default[key]
                        items=category.get('items') or [item for _,rows in category.get('sections',[]) for item in rows]
                        for item in items:
                            name=item[0]
                            alias=labels.get(key,{}).get(name)
                            assert alias,(key,name)
                            for q in (name,alias):
                                hits=await find(q)
                                if name not in hits:
                                    misses.append((key,name,q,hits[:5]))
                            checked+=1
                assert not misses,misses
                print(f'Current menu snapshot: {checked} items checked via title and English label.')
            assert not errors, errors
            await browser.close()
    finally:
        server.shutdown()
    print('Preview search: exact terms, Russian forms, slang, typos, and cross-category ranking passed.')


if __name__ == '__main__':
    asyncio.run(main())
