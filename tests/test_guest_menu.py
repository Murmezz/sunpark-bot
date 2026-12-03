import unittest
from unittest.mock import patch

from test_mini_app import AppHarness, namespace


class GuestMenuTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bot = AppHarness()
        self.args = await self.bot.config()
        self.user = {"id": 2, "first_name": "Гость"}
        self.message = {
            "from": self.user,
            "chat": {"id": 2, "type": "private"},
            "message_id": 7,
        }

    async def send_command(self, text):
        self.bot.notifications.clear()
        await self.bot.message(dict(self.message, text=text), *self.args)
        return self.bot.notifications

    async def click(self, data):
        self.bot.notifications.clear()
        await self.bot.callback(
            {"id": "test", "from": self.user, "message": self.message, "data": data},
            *self.args,
        )
        return next(params for method, params in self.bot.notifications if method == "editMessageText")

    @staticmethod
    def buttons(markup):
        return {button["callback_data"]: button["text"] for row in markup["inline_keyboard"] for button in row}

    async def test_plain_start_keeps_complex_home(self):
        responses = await self.send_command("/start")
        self.assertIn("Добро пожаловать", responses[0][1])
        self.assertIn("service:restaurant", self.buttons(responses[0][2]))
        self.assertEqual(len(responses), 2)

    async def test_only_menu_payload_goes_straight_to_categories(self):
        for command in ("/start menu", "/start@ExampleBot menu"):
            with self.subTest(command=command):
                responses = await self.send_command(command)
                self.assertEqual(len(responses), 1)
                self.assertIn("Основное меню SunPark", responses[0][1])
                self.assertIn("cat:beer", self.buttons(responses[0][2]))
        for command in ("/start another", "/start menu extra"):
            with self.subTest(command=command):
                responses = await self.send_command(command)
                self.assertIn("Добро пожаловать", responses[0][1])

    async def test_category_returns_to_menu_not_complex_home(self):
        category = await self.click("cat:beer")
        buttons = self.buttons(category["reply_markup"])
        self.assertEqual(buttons["home:menu"], "← Все разделы")
        self.assertIn("back", buttons)
        self.assertIn("cat:beer", self.buttons((await self.click("home:menu"))["reply_markup"]))
        self.assertIn("Добро пожаловать", (await self.click("back"))["text"])

    async def test_return_button_also_works_in_catalogue_only_mode(self):
        with patch.dict(namespace, MENU_ONLY=True):
            category = await self.click("cat:beer")
            self.assertIn("home:menu", self.buttons(category["reply_markup"]))
            root = await self.click("home:menu")
            self.assertIn("cat:beer", self.buttons(root["reply_markup"]))
            self.assertNotIn("info", self.buttons(root["reply_markup"]))
