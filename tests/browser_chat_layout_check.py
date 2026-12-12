"""Exercise the Telegram development chat against synthetic dialogue fixtures only."""
import asyncio
import struct
import zlib
import os
import threading
from http.server import ThreadingHTTPServer

from playwright.async_api import async_playwright

import serve_mini_app as fixture
from browser_services_check import telegram_mock
from test_mini_app import AppHarness


def sample_png():
    def chunk(kind, data):
        return struct.pack('>I', len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
    width,height=160,98
    rows=b''.join(b'\0'+bytes((40+y,95+y//2,120))*width for y in range(height))
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))
            +chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))


async def test_chat(browser, origin, width, dark):
    page = await browser.new_page(viewport={"width": width, "height": 740},
                                  is_mobile=True, has_touch=True, color_scheme="dark" if dark else "light")
    await page.add_init_script("""(() => {
        const original = window.setInterval;
        window.setInterval = (callback, ms, ...args) => {
            if (ms===6000) window.pollChatForTest=callback;
            return original(callback, ms===6000?600000:ms, ...args);
        };
    })()""")
    page.set_default_timeout(6500)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    reply = {"number": 17, "manager_name": "Александра Константинопольская",
             "guest_name": "Тестовый гость", "request_type": "booking", "status": "waiting_guest",
             "can_reply": True, "manager_id": 1,
             "details": {"date": "2026-12-10", "time": "19:30", "guests": 2, "comment": "x"*230}}
    messages = [{"id": n, "text": "Первая строка\nВторая строка" if n % 2 else "ДлинноеСообщение"*18,
                 "sender_role": ("guest" if n % 2 else "manager"),
                 "created_at": "2026-12-03T19:00:00Z"} for n in range(1, 21)]
    messages[-2]["attachment"] = {"kind": "pdf", "name": "Документ"*24+".pdf"}
    messages[-1]["text"] = "Последнее сообщение"
    png=sample_png()
    uploads=[]
    async def api(route):
        req = route.request.post_data_json
        if req.get("screen") == "tickets":
            return await route.fulfill(json={"tickets": [
                {**reply, "preview": "ДлинноеПревью"*25, "unread": 12},
                {**reply, "number": 18, "status": "closed", "preview": "Закрыта"},
                {**reply, "number": 19, "preview": "Пустая переписка"},
                {**reply, "number": 20, "preview": "Короткая переписка"}], "page": 0, "more": False})
        if req["operation"] == "chat":
            if req["ticket"] == 20:
                return await route.fulfill(json={"ticket": {**reply,"number":20,"request_type":"inquiry","details":{}},"messages":[
                    {"id":1,"sender_role":"manager","text":"Привет","created_at":"2026-11-10T05:56:00Z"},
                    {"id":2,"sender_role":"guest","text":"Добрый день","created_at":"2026-12-04T10:40:00Z"}]})
            if req["ticket"] == 19:
                return await route.fulfill(json={"ticket": {**reply,"number":19},"messages":[]})
            if req["ticket"] == 18:
                return await route.fulfill(json={"ticket": {**reply,"number":18,"status":"closed","can_reply":False},"messages":messages})
            return await route.fulfill(json={"ticket": reply, "messages": messages})
        if req["operation"] == "upload":
            uploads.append(req["name"])
            if req["name"]=="Фото.png":
                return await route.fulfill(json={"token":"photo-fixture", "name":"Фото.png","kind":"photo"})
            return await route.fulfill(json={"token":"fixture", "name":"Очень-длинное-название"*24+".pdf"})
        if req["operation"] == "chat_send":
            item={"id":len(messages)+1,"text":req["text"],"sender_role":"guest","created_at":"2026-12-03T19:00:00Z"}
            if req.get("upload")=="photo-fixture":
                item["attachment"]={"kind":"photo","name":"Фото.png"}
            messages.append(item)
            return await route.fulfill(json={})
        return await route.continue_()
    await page.route("**/api/app", api)
    photo_fetches=[]
    async def media(route):
        photo_fetches.append(route.request.post_data_json["message_id"])
        return await route.fulfill(content_type="image/png", body=png)
    await page.route("**/api/app/media", media)
    mock = telegram_mock(native_back=dark) + """
sdk.safeAreaInset={top:24,bottom:16,left:0,right:0};
sdk.contentSafeAreaInset={top:32,bottom:0,left:0,right:0};
"""
    await page.route("https://telegram.org/js/telegram-web-app.js",
                     lambda r: r.fulfill(content_type="text/javascript", body=mock))
    await page.route("https://sunparkspb.ru/**", lambda r: r.abort())
    await page.goto(origin+"/app-claude")
    await page.locator("#app-shell").wait_for(state="visible")
    await page.locator("#app-nav [data-view=inbox]").tap()
    rows = page.locator(".request-row")
    await rows.first.wait_for()
    await page.wait_for_timeout(220)
    if not os.environ.get("SUNPARK_CHAT_BASELINE"):
        assert await rows.first.locator(".request-preview").evaluate(
            "e=>e.scrollHeight > e.clientHeight && e.clientHeight < 48")
        assert await rows.first.locator(".unread-count").inner_text() == "12"
    await page.screenshot(path=f"/tmp/sp-chat-{width}-list.png")
    assert await rows.first.locator('strong').first.inner_text() == 'Бронирование'
    assert '10 декабря' in await rows.first.locator('.request-meta').inner_text()
    await rows.first.tap()
    log = page.locator("#chat-log")
    field = page.locator("#chat-input")
    await log.get_by_text("Последнее сообщение").wait_for()
    state = page.locator("#chat-state")
    assert await state.inner_text() == "Менеджер ответил"
    assert await state.evaluate("e=>!e.closest('button,summary,[role=button]')")
    assert await page.locator('.chat-heading .guest-chat-avatar').inner_text() == 'А'
    assert await page.locator(".chat-heading").evaluate("e=>e.getBoundingClientRect().top>=56")
    assert not await page.locator('#app-nav').is_visible()
    await state.tap()
    assert not await page.locator("#chat-details").evaluate("e=>e.open")
    assert await state.evaluate("e=>getComputedStyle(e).userSelect==='none'")
    assert await log.get_by_text("Последнее сообщение").evaluate("e=>getComputedStyle(e).userSelect==='none'")
    assert await field.evaluate("e=>getComputedStyle(e).userSelect==='text'")

    await page.wait_for_timeout(280)
    await page.screenshot(path=f"/tmp/sp-chat-{width}-thread.png")
    await page.get_by_text("Детали заявки", exact=True).first.wait_for()
    await page.locator("#chat-summary").tap()
    assert await page.locator("#chat-details").evaluate("e=>e.open")
    await field.focus()
    assert not await page.locator("#chat-details").evaluate("e=>e.open")
    assert not await page.locator("#app-nav").is_visible()
    await field.fill("Строка для проверки\n"*12)
    await page.set_viewport_size({"width":width,"height":330})
    await page.wait_for_timeout(200)
    await page.screenshot(path=f"/tmp/sp-chat-{width}-keyboard.png")
    if os.environ.get("SUNPARK_CHAT_BASELINE"):
        print(width, await page.evaluate("""() => Object.fromEntries(
            ['chat-log','chat-form','chat-details','chat-input'].map(id=>{
                const r=document.getElementById(id).getBoundingClientRect();
                return [id,[r.top,r.bottom,r.height]];}))"""))
        await page.close()
        return
    async def composer_visible():
        assert await page.locator("#chat-form").evaluate("""e => {
            const r=e.getBoundingClientRect();
            const bottom=(window.visualViewport?.height || innerHeight)+(window.visualViewport?.offsetTop || 0);
            return r.width > 0 && r.bottom <= bottom + 1;
        }""")
        assert await log.evaluate("e=>e.clientHeight>=55 && e.scrollWidth<=e.clientWidth")

    async def back_to_list():
        if dark:
            await page.locator("#tg-mock-back-btn").evaluate("b=>b.click()")
        else:
            await page.locator("#chat-back").tap()
        await rows.first.wait_for()
        assert await page.locator("#app-nav").is_visible()

    await composer_visible()
    assert await page.locator("#chat-details").is_hidden()
    assert await page.locator("#app-nav").is_hidden()
    assert await log.evaluate("e=>e.scrollHeight-e.scrollTop-e.clientHeight<5")
    assert await log.locator(".attachment-button").first.evaluate(
        "e=>e.getBoundingClientRect().height <= 56")
    assert await log.locator(".message-text").first.evaluate("e=>getComputedStyle(e).whiteSpace==='pre-wrap'")

    await page.locator("#chat-file").set_input_files({
        "name":"Тестовый файл.pdf","mimeType":"application/pdf","buffer":b"%PDF-1.0"})
    await page.locator("#chat-attachment").wait_for(state="visible")
    assert await page.locator("#chat-attachment span").first.evaluate("e=>e.scrollWidth>e.clientWidth")
    await composer_visible()
    await page.get_by_role("button", name="Убрать вложение").tap()
    await page.locator("#chat-attachment").wait_for(state="hidden")

    await page.set_viewport_size({"width":width,"height":740})
    await page.locator("#app-nav").wait_for(state="hidden")
    await field.evaluate("e=>e.blur()")
    await page.locator("#chat-summary").tap()
    await page.wait_for_timeout(120)
    await log.evaluate("e=>e.scrollTop=25")
    await page.wait_for_timeout(110)
    assert 20 <= await log.evaluate("e=>e.scrollTop") <= 30
    messages.append({"id":21,"text":"Новое входящее","sender_role":"manager","created_at":"2026-12-03T19:00:00Z"})
    await page.evaluate("window.pollChatForTest()")
    await page.locator("#chat-new").wait_for(state="visible")
    assert 20 <= await log.evaluate("e=>e.scrollTop") <= 30
    assert await page.locator("#chat-new").evaluate("""e=>{
        const log=document.getElementById('chat-log').getBoundingClientRect();
        const b=e.getBoundingClientRect();
        return b.top>=log.top && b.bottom<=log.bottom;
    }""")
    await page.locator("#chat-new").tap()
    await page.locator("#chat-new").wait_for(state="hidden")
    await field.fill("Локальная отправка")
    async with page.expect_request(lambda r:r.method=="POST" and r.url.endswith("/api/app")
                                   and r.post_data_json.get("operation")=="chat_send"):
        await page.locator("#chat-send").tap()
    await log.get_by_text("Локальная отправка", exact=True).wait_for()
    assert await field.input_value() == ""
    sent=log.locator(".chat-bubble.mine").last
    assert await sent.locator("time small").get_attribute("aria-label") == "Отправлено"
    assert await sent.evaluate("""b=>{
        const text=b.querySelector('.message-text'), range=document.createRange();
        range.selectNodeContents(text);
        const t=range.getBoundingClientRect(), m=b.querySelector('time').getBoundingClientRect();
        return m.left>=t.right && Math.abs(m.bottom-t.bottom)<6;
    }""")
    await page.locator("#chat-file").set_input_files({"name":"Фото.png","mimeType":"image/png","buffer":png})
    await page.locator("#chat-attachment img").wait_for()
    assert "Фото.png" not in uploads
    await page.get_by_role("button", name="Убрать вложение").tap()
    assert "Фото.png" not in uploads
    await page.locator("#chat-file").set_input_files({"name":"Фото.png","mimeType":"image/png","buffer":png})
    await field.fill("Столик у окна")
    await page.locator("#chat-send").tap()
    photo=log.locator(".chat-bubble.has-photo").last
    await photo.locator("img").wait_for()
    assert len(photo_fetches)==1 and uploads.count("Фото.png")==1
    assert await photo.locator(".message-text").inner_text()=="Столик у окна"
    assert await photo.evaluate("e=>e.querySelector('img').getBoundingClientRect().bottom<=e.querySelector('.message-text').getBoundingClientRect().top")
    await photo.get_by_role("button",name="Открыть фото").tap()
    await page.locator("#picker-dialog[open] .guest-chat-photo-view").wait_for()
    await page.get_by_role("button",name="Закрыть окно").tap()
    await page.locator("#chat-file").set_input_files({"name":"Фото.png","mimeType":"image/png","buffer":png})
    await page.locator("#chat-send").tap()
    photo=log.locator(".chat-bubble.has-photo").nth(1)
    await photo.locator("img").wait_for()
    assert not await photo.locator(".message-text").count()
    assert await photo.evaluate("e=>e.querySelector('time').getBoundingClientRect().bottom<e.querySelector('img').getBoundingClientRect().bottom")
    assert await log.locator(".has-document").first.evaluate("e=>e.querySelector('time').getBoundingClientRect().top>=e.querySelector('.attachment-button').getBoundingClientRect().bottom")
    await page.screenshot(path=f"/tmp/sp-chat-{width}-photos.png")

    await back_to_list()
    await rows.nth(1).tap()
    await page.locator("#chat-readonly").wait_for(state="visible")
    assert await page.locator("#chat-form").is_hidden()
    await back_to_list()
    await rows.nth(2).tap()
    await log.get_by_text("Здесь начнётся переписка с менеджером.").wait_for()
    assert await page.locator("#chat-new").is_hidden()
    assert await page.locator("#chat-readonly").is_hidden()
    assert await page.locator("#chat-form").is_visible()
    await back_to_list()
    await rows.nth(3).tap()
    last = log.locator(".chat-bubble").last
    await last.wait_for()
    assert await page.locator("#chat-details").is_hidden()
    assert await log.locator(".chat-date").count() == 2
    gaps=await log.locator(".chat-transcript").evaluate("""e=>{
        const elements=[...e.children].map(c=>c.getBoundingClientRect());
        const border=document.getElementById('chat-form').getBoundingClientRect().top;
        return [...elements.slice(1).map((c,i)=>c.top-elements[i].bottom),border-elements.at(-1).bottom];
    }""")
    assert all(abs(n-8)<1 for n in gaps),gaps
    await page.screenshot(path=f"/tmp/sp-spacing-chat-{width}.png")
    assert await last.evaluate("""e=>{
        const log=e.closest('.chat-log').getBoundingClientRect();
        const b=e.getBoundingClientRect();
        return b.top > log.top + 80 && b.bottom >= log.bottom - 12 && b.bottom <= log.bottom;
    }""")
    await back_to_list()
    await page.get_by_role("button", name="Управление", exact=True).tap()
    await page.get_by_role("button", name="Очередь заявок", exact=True).tap()
    await page.locator(".list-tabs").wait_for()
    await rows.first.tap()
    await page.get_by_role("button",name="Быстрый ответ").wait_for()
    assert await page.locator("#app-nav").is_visible()
    assert await page.locator(".guest-chat-avatar").count() == 0
    assert await page.get_by_role("button",name="Заметка").is_visible()
    await composer_visible()
    assert not errors, errors
    print(f"{width}px: list, open and closed threads, keyboard, files, scroll and staff controls OK",flush=True)
    await page.close()


async def main():
    fixture.bot = AppHarness()
    await fixture.bot.config()
    server = ThreadingHTTPServer(("127.0.0.1", 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get("CHROMIUM"), headless=True,
                                               args=["--no-sandbox","--disable-dev-shm-usage"])
            for width, dark in [(320, False), (390, True)]:
                await test_chat(browser, f"http://127.0.0.1:{server.server_port}", width, dark)
            await browser.close()
    finally:
        server.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
