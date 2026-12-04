"""Regression checks against /app-claude; booking responses are local fixtures."""
import asyncio
import json
import os
import shutil
import threading
import time
from http.server import ThreadingHTTPServer

from playwright.async_api import async_playwright

import serve_mini_app as fixture
from browser_services_check import telegram_mock
from test_app_bookings import BookingHarness


async def check_page(browser, origin, width, height):
    page = await browser.new_page(viewport={"width": width, "height": height},
                                  has_touch=True, is_mobile=True, color_scheme="dark" if width==390 else "light")
    try:
        page.set_default_timeout(7000)
        requests = []
        quoted_guests = []
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        catalog_gate = asyncio.Event()
        catalog_gate.set()
        now = int(time.time())
        paid = {
            "id": "test-paid-preorder", "status": "paid", "service": "restaurant",
            "kind": "preorder", "name": "Тест", "phone": "+79000000000",
            "starts_at": now + 7200, "ends_at": now + 9000, "guests": 2, "amount": 74000,
            "data": {"title": "Предзаказ", "items": [
                {"name": "Брускетты с ростбифом", "quantity": 1, "amount": 74000}]},
        }

        async def booking_fixture(route):
            req = route.request.post_data_json
            op, action = req["operation"], req.get("action")
            requests.append((op, action))
            if op == "catalog":
                await catalog_gate.wait()
            if op == "booking_read":
                if action == "quote":
                    quoted_guests.append(req["values"]["guests"])
                    return await route.fulfill(json={**paid, "payments": False})
                if action == "plans":
                    return await route.fulfill(json={"orders": [paid]})
                if action == "order":
                    return await route.fulfill(json={"order": paid, "rules": {}})
            if op == "booking_write":
                return await route.fulfill(status=409, json={"error": "Only a test"})
            await route.continue_()

        await page.route("**/api/app", booking_fixture)
        await page.route("https://telegram.org/js/telegram-web-app.js", lambda route:
                         route.fulfill(content_type="text/javascript", body=telegram_mock(native_back=(width==390))))
        await page.route("https://sunparkspb.ru/**", lambda route: route.abort())
        await page.goto(origin + "/app-claude")
        await page.locator("#app-shell").wait_for(state="visible")
        async def shape(selector, expected, shot=None):
            element = page.locator(selector).first
            assert await element.is_visible()
            radius = await element.evaluate("e => getComputedStyle(e).borderTopLeftRadius")
            assert radius == expected, (selector, radius, expected)
            assert await page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if shot and os.environ.get("SUNPARK_ROUND_SCREENSHOTS"):
                await page.wait_for_timeout(240)
                await page.screenshot(path=f"/tmp/sp-round-{width}-{shot}.png")

        await shape(".direction-grid .service-card", "26px", "home")
        async def edit_count(trigger, number):
            before = await trigger.inner_text()
            await trigger.click()
            editor = page.locator("#quantity-editor")
            await editor.wait_for(state="visible")
            await shape("#quantity-editor", "32px")
            field = page.locator("#quantity-editor-input")
            assert await field.input_value() == before
            assert await field.evaluate("e=>e.selectionStart===e.value.length && e.selectionEnd===e.value.length")
            if number is None:
                for _ in before:
                    await field.press("Backspace")
                assert await field.input_value() == ""
                assert await field.get_attribute("placeholder") == "0"
            else:
                await field.fill(str(number))
            await editor.get_by_role("button", name="Готово", exact=True).click()
            await editor.wait_for(state="hidden")

        removal = page.get_by_role("dialog", name="Убрать из корзины?")
        keep = removal.get_by_role("button", name="Оставить")
        delete = removal.get_by_role("button", name="Удалить", exact=True)

        restaurant = page.locator("#home-services [data-service=restaurant]")
        menu = page.locator("#restaurant-menu")
        await restaurant.click()
        await shape("#restaurant-menu", "26px", "restaurant")
        assert "Открыть меню" in await menu.inner_text()
        assert "Полная оплата" not in await menu.inner_text()
        await menu.click()
        await page.locator(".item-open").first.wait_for()
        await shape("#menu-search", "999px")
        await shape(".items .item-row", "26px", "menu")
        assert await page.locator("#categories").evaluate("e => ['auto','scroll'].includes(getComputedStyle(e).overflowX)")
        shortcut = page.get_by_role("button", name="Поиск по меню", exact=True)
        assert not await shortcut.is_visible()
        await page.wait_for_function("""() => {
            const field = document.getElementById('search').getBoundingClientRect();
            const header = document.querySelector('.menu-topline').getBoundingClientRect();
            return field.top > header.bottom;
        }""")
        await page.wait_for_timeout(350)  # let the menu enter animation settle
        geometry = await page.evaluate("""() => {
            const field = document.getElementById('search');
            const header = document.querySelector('.menu-topline');
            const scroller = document.getElementById('app-scroll');
            for (let i=0;i<150;i++){
                scroller.scrollTop=i;
                const f=field.getBoundingClientRect(),h=header.getBoundingClientRect();
                if(f.top<h.bottom-3 && f.bottom>h.bottom+10) return [f.top,f.bottom,h.bottom,scroller.scrollTop];
            }
            return null;
        }""")
        assert geometry, 'test must partially cover the search field'
        await shortcut.wait_for(state="visible")
        assert await shortcut.inner_text() == ""
        hit = await shortcut.bounding_box()
        await page.touchscreen.tap(hit['x'] + hit['width'] / 2, hit['y'] + hit['height'] / 2)
        assert await page.evaluate("""document.activeElement.id === 'search' &&
                   document.getElementById('app-scroll').scrollTop === 0""")
        await page.get_by_role("button", name="Бар", exact=True).click()
        await page.locator(".item-open").filter(has_text="Эль Капулько").click()
        await shape("#dish-dialog", "32px", "dish")
        assert await page.locator("#dish-price").is_hidden()
        assert await page.locator("#dish-description-heading").is_hidden()
        assert await page.locator("#dish-option-list input").count() == 2
        await page.locator("#dish-option-list input").nth(1).check()
        await edit_count(page.locator("#quantity-value"), 3)
        assert await page.locator("#dish-dialog").is_visible()
        assert await page.locator("#quantity-value").inner_text() == "3"
        await edit_count(page.locator("#quantity-value"), None)
        await shape("#cart-remove-dialog", "32px", "delete")
        assert "Эль Капулько" in await removal.inner_text()
        variant = await page.locator("#dish-option-list .option-label > span").nth(1).inner_text()
        assert variant in await removal.locator("#cart-remove-name").inner_text()
        assert await page.locator("#quantity-value").inner_text() == "3"
        assert await keep.evaluate("e => e === document.activeElement")
        if width == 390:
            await page.locator("#tg-mock-back-btn").evaluate("button => button.click()")
        else:
            await page.keyboard.press("Escape")
        await removal.wait_for(state="hidden")
        assert await page.locator("#dish-dialog").is_visible()
        assert await page.locator("#quantity-value").inner_text() == "3"
        await edit_count(page.locator("#quantity-value"), None)
        await delete.tap()
        assert await page.locator("#quantity-value").inner_text() == "0"
        await page.locator("#quantity-plus").tap()
        await page.locator("#dish-remove").tap()
        await keep.tap()
        assert await page.locator("#quantity-value").inner_text() == "1"
        await page.locator("#dish-remove").tap()
        await delete.tap()
        await page.locator("#dish-dialog").wait_for(state="hidden")
        await page.get_by_role("button", name="Еда", exact=True).click()
        await page.get_by_role("button", name="Добавить: Брускетты с ростбифом", exact=True).click()
        item_count = page.get_by_role("button", name="Изменить количество: Брускетты с ростбифом", exact=True)
        await edit_count(item_count, 2)
        assert await item_count.inner_text() == "2"
        cart_key = "sunpark:menu-cart:v1:1"
        pending_key = "sunpark:v2:pendingCart:1"
        initial = await page.evaluate("key=>JSON.parse(localStorage.getItem(key))", cart_key)
        assert initial["lines"][0]["quantity"] == 2
        await page.locator("#cart-launcher").click()
        await shape(".cart-summary", "26px", "cart")
        await shape(".cart-stepper", "999px")
        cart_count = page.locator(".cart-stepper .quantity-value")
        await edit_count(cart_count, 3)
        assert await page.locator("#cart-total").inner_text() == "2 220 ₽"
        await edit_count(cart_count, 2)
        await page.locator(".cart-line-remove").tap()
        assert "Брускетты с ростбифом" in await removal.inner_text()
        await keep.tap()
        assert await cart_count.inner_text() == "2"
        minus_in_cart = page.locator('.cart-stepper [data-change="-1"]')
        await minus_in_cart.tap()
        assert await cart_count.inner_text() == "1"
        assert await removal.is_hidden()
        await minus_in_cart.tap()
        await keep.tap()
        assert await cart_count.inner_text() == "1"
        await minus_in_cart.tap()
        await delete.tap()
        assert await cart_count.count() == 0
        if width == 390:
            await page.locator("#tg-mock-back-btn").evaluate("button => button.click()")
        else:
            await page.locator("#cart-back").tap()
        await page.get_by_role("button", name="Добавить: Брускетты с ростбифом", exact=True).tap()
        await edit_count(item_count, 2)
        await page.locator("#cart-launcher").tap()
        checkout = page.locator("#preorder-checkout")
        await checkout.click()
        await page.locator("#concept-arrival").wait_for()
        guests = page.get_by_role("button", name="Изменить: Количество гостей", exact=True)
        plus = page.get_by_role("button", name="Увеличить: Гостей", exact=True)
        minus = page.get_by_role("button", name="Уменьшить: Гостей", exact=True)
        assert await guests.inner_text() == "1"
        resting_color = await plus.evaluate("e=>getComputedStyle(e).backgroundColor")
        await plus.scroll_into_view_if_needed()
        box = await plus.bounding_box()
        await page.mouse.move(box["x"]+box["width"]/2, box["y"]+box["height"]/2)
        await page.mouse.down()
        assert await plus.evaluate("e=>e.hasAttribute('data-quantity-pressed')")
        await page.mouse.up()
        assert await guests.inner_text() == "2"
        assert not await plus.evaluate("e=>e.hasAttribute('data-quantity-pressed')")
        await page.wait_for_timeout(170)
        assert await plus.evaluate("e=>getComputedStyle(e).backgroundColor") == resting_color
        await minus.tap()
        assert await guests.inner_text() == "1"
        assert not await minus.evaluate("e=>e.hasAttribute('data-quantity-pressed')")
        await guests.tap()
        field = page.locator("#quantity-editor-input")
        assert await field.get_attribute("inputmode") == "numeric"
        assert await field.evaluate("e=>e===document.activeElement && e.value==='1' && e.selectionStart===1 && e.selectionEnd===1")
        await field.press("Backspace")
        assert await field.input_value() == ""
        assert await field.get_attribute("placeholder") == "0"
        assert await field.evaluate("e=>getComputedStyle(e).caretColor==='rgba(0, 0, 0, 0)'")
        await field.press("Enter")
        assert await page.get_by_text("Введите число от 1 до 200.", exact=True).is_visible()
        if os.environ.get("SUNPARK_QUANTITY_SCREENSHOT"):
            await page.wait_for_timeout(280)
            await page.screenshot(path=f"/tmp/sp-quantity-editor-{width}.png")
        await field.fill("999")
        await field.press("Enter")
        assert await page.get_by_text("Введите число от 1 до 200.", exact=True).is_visible()
        await field.fill("12")
        await field.press("Enter")
        await page.locator("#quantity-editor").wait_for(state="hidden")
        assert await guests.inner_text() == "12"
        if width == 390:
            await page.locator("#tg-mock-back-btn").wait_for(state="visible")
            await page.keyboard.press("Escape")  # the fixture dispatches the native back event
        else:
            await page.locator("#concept-back").click()
        await page.locator("#cart-view").wait_for(state="visible")
        assert await page.locator("#cart-total").inner_text() == "1\u00a0480 ₽"
        await checkout.click()
        await page.locator("#concept-name").fill("Тест")
        await page.locator("#concept-phone").fill("+79000000000")
        await page.get_by_role("button", name="Проверить предзаказ", exact=True).click()
        await page.get_by_text("Оплата пока недоступна", exact=True).wait_for()
        assert not await page.get_by_role("button", name="Оплатить", exact=False).count()
        assert quoted_guests == [12]
        assert not any(op == "booking_write" for op, _ in requests)

        # One of the two items was paid; the other was added later and must stay.
        original = {**initial["lines"][0], "quantity": 1}
        await page.evaluate("([key,data])=>localStorage.setItem(key,JSON.stringify(data))",
                            [pending_key, {"order": paid["id"], "lines": [original]}])
        catalog_gate.clear()
        await page.reload(wait_until="domcontentloaded")
        await page.locator("#app-shell").wait_for(state="visible")
        await page.locator("#app-nav [data-view=plans]").click()
        await page.locator(".concept-order").click()
        await page.get_by_text("Оплачено", exact=True).first.wait_for()
        assert await page.evaluate("key=>localStorage.getItem(key)!==null", pending_key)
        catalog_gate.set()
        await page.wait_for_function("key=>localStorage.getItem(key)===null", arg=pending_key)
        for _ in range(2):
            await page.locator("#app-nav [data-view=plans]").click()
            await page.locator(".concept-order").click()
            await page.get_by_text("Оплачено", exact=True).first.wait_for()
        await page.locator("#app-nav [data-view=home]").click()
        await restaurant.click()
        await menu.click()
        assert await page.locator("#cart-launcher-total").inner_text() == "740 ₽"
        field = page.locator("#search")
        await field.wait_for(state="visible")
        await page.wait_for_timeout(350)  # let the menu enter animation settle
        hit = await field.bounding_box()
        await page.touchscreen.tap(hit["x"]+hit["width"]/2, hit["y"]+hit["height"]/2)
        assert await field.evaluate("e=>e===document.activeElement && getComputedStyle(e).outlineStyle==='none'")
        assert await page.locator("#menu-search").evaluate("e=>getComputedStyle(e).outlineStyle==='solid'")

        # Android can shrink only its visual viewport, leaving the field focused on dismissal.
        await page.evaluate("""() => {
            Object.defineProperty(visualViewport, 'height',
                {configurable:true, get:()=>innerHeight-280});
            visualViewport.dispatchEvent(new Event('resize'));
        }""")
        await page.locator("#cart-launcher").wait_for(state="hidden")
        await page.keyboard.insert_text("вино")
        assert "Совиньон Блан" in await page.locator("#items").inner_text()
        assert await page.locator("#cart-launcher").is_hidden()
        await field.fill("ром")
        names = await page.locator("#items .item-open .name").all_text_contents()
        assert names == ["Ром сауэр", "Пряный дайкири", "Куба либре"], names
        await field.fill("РОМ, ЛАЙМ")
        assert await page.locator("#items .item-open .name").all_text_contents() == ["Пряный дайкири"]
        await field.fill("КИЗЕЛЕВЫЙ")
        assert await page.locator("#items .item-open .name").all_text_contents() == []
        await field.fill("березовый")
        assert await page.locator("#items .item-open .name").all_text_contents() == ["Берёзовый сок"]
        await page.evaluate("""() => {
            delete visualViewport.height;
            visualViewport.dispatchEvent(new Event('resize'));
        }""")
        await page.locator("#cart-launcher").wait_for(state="visible")
        assert await page.locator("#cart-launcher-total").inner_text() == "740 ₽"
        await page.locator("#app-nav [data-view=home]").click()
        await page.locator("#home-services [data-service=hotel]").click()
        await page.get_by_role("button", name="Выбрать даты", exact=True).click()
        adults = page.get_by_role("button", name="Изменить: Взрослые", exact=True)
        await edit_count(adults, 3)
        assert await adults.inner_text() == "3"
        assert not errors, errors
        print(f"{width}×{height}: search, keyboard, item removal, guest count and checkout regressions OK")
    finally:
        await page.close()


async def main():
    fixture.bot = BookingHarness()
    await fixture.bot.seed()
    db = fixture.bot.db
    config = json.loads(db.execute("SELECT value FROM config WHERE key='menu'").fetchone()[0])
    menu = config["MENU"]
    menu["snacks"]["items"].insert(0, ["Детские макароны с сыром", "С тёртым сыром", "400 ₽"])
    menu["beer"]["sections"][0][1].append(["Пиво с фруктовым ароматом", "Аромат манго", "350 ₽"])
    menu["cocktails"]["items"].extend([
        ["Куба либре", "Кола с ромом", "600 ₽"],
        ["Пряный дайкири", "Белый ром, лайм", "690 ₽"],
        ["Ром сауэр", "Цитрусовый коктейль", "700 ₽"],
    ])
    menu["hot_drinks"]["items"].append(["Берёзовый сок", "", "200 ₽"])
    db.execute("UPDATE config SET value=? WHERE key='menu'", (json.dumps(config, ensure_ascii=False),))
    server = ThreadingHTTPServer(("127.0.0.1", 0), fixture.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"), headless=True)
            for width, height in [(320, 640), (390, 844)]:
                await check_page(browser, f"http://127.0.0.1:{server.server_port}", width, height)
            await browser.close()
    finally:
        server.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
