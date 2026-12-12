import copy
import unittest

from menu_preview import preview_catalog
from menu_toppings import resolve_topped_option, set_menu_toppings
from test_app_bookings import BookingHarness
from app_workflows import WorkflowError

FOOTER = "Топпинги: зелень +50 ₽ · томаты / паприка / грибы +100 ₽ · сыр / бекон +140 ₽ · форель с.с. / креветки +260 ₽"
MENU = {
    'breakfast': {'title': 'Завтраки', 'footer': FOOTER, 'items': [('Сырники', 'со сметаной и вареньем', '520 ₽')]},
    'salads': {'title': 'Салаты', 'items': [('Овощной салат', 'можно добавить: яйцо пашот +110 ₽ / креветки +260 ₽ / краб +350 ₽', '600 ₽')]},
    'hot_drinks': {'title': 'Горячие напитки', 'items': [
        ('Чай', '450 мл', '350 ₽'), ('Капучино', '', '290 ₽'),
        ('Топпинги', 'мята, лимон, мёд, имбирь, сироп; молоко, сливки, растительное молоко', '70 ₽')],
                   'footer': 'Топпинги +70 ₽: мята, лимон, мёд, имбирь, сироп / молоко, сливки, растительное молоко'},
    'soups': {'title': 'Супы', 'items': [('Бульон', '', '400 ₽')]}
}
SECTIONS = [('Кухня', list(MENU))]


class ToppingsMenuTests(unittest.TestCase):
    def setUp(self):
        cats = set_menu_toppings(preview_catalog(MENU, SECTIONS))['categories']
        self.cats = {c['key']: c for c in cats}
        self.items = {c['key']: c['items'][0] for c in cats}

    def test_only_confirmed_catalog_entries(self):
        self.assertEqual(len(self.items['breakfast']['toppings']), 8)
        self.assertEqual(len(self.items['hot_drinks']['toppings']), 9)
        self.assertEqual(len(self.items['salads']['toppings']), 3)
        self.assertNotIn('toppings', self.items['soups'])

    def test_hot_drink_herbs_are_free_and_other_addons_are_not(self):
        category = self.cats['hot_drinks']
        tea, coffee, paid = category['items']
        self.assertIn('Мята и чабрец — бесплатно', category['footer'])
        self.assertNotIn('мята', category['footer'].splitlines()[0])
        self.assertNotIn('мята', paid['description'])
        self.assertEqual(paid['options'][0]['amount'], 7000)
        self.assertNotIn('toppings', paid)
        for drink, base in [(tea, 35000), (coffee, 29000)]:
            prices = {t['id']: t['amount'] for t in drink['toppings']}
            self.assertEqual(prices, dict.fromkeys(('lemon', 'honey', 'ginger', 'syrup', 'milk', 'cream', 'oatmilk'), 7000)
                             | {'mint': 0, 'thyme': 0})
            self.assertEqual(resolve_topped_option(drink, '0~mint~thyme')['amount'], base)
            self.assertEqual(resolve_topped_option(drink, '0~lemon~mint~thyme')['amount'], base + 7000)
        self.assertIsNone(resolve_topped_option(self.items['breakfast'], '0~thyme'))

    def test_hot_drink_herbs_without_existing_footer(self):
        changed = copy.deepcopy(MENU)
        changed['hot_drinks'].pop('footer')
        catalog = set_menu_toppings(preview_catalog(changed, SECTIONS))
        category = next(c for c in catalog['categories'] if c['key'] == 'hot_drinks')
        self.assertEqual({t['id'] for t in category['items'][1]['toppings']}, {'mint', 'thyme'})
        before = copy.deepcopy(catalog)
        self.assertEqual(set_menu_toppings(catalog), before)

    def test_amount_validated_on_server(self):
        product = self.items['breakfast']
        self.assertEqual(resolve_topped_option(product, '0')['amount'], 52000)
        with_cheese = resolve_topped_option(product, '0~cheese')
        self.assertEqual(with_cheese['amount'], 66000)
        self.assertEqual(with_cheese['label'], 'Сыр')
        for bad in ['0~crab', '0~cheese~cheese', '1~cheese', '0~']:
            self.assertIsNone(resolve_topped_option(product, bad))
        self.assertIsNone(resolve_topped_option(product, '0~greens~cheese'))
        self.assertEqual(resolve_topped_option(product, '0~cheese~greens')['amount'], 71000)
        edited = copy.deepcopy(MENU)
        edited['breakfast']['footer'] = FOOTER.replace('140 ₽', '150 ₽')
        new_product = set_menu_toppings(preview_catalog(edited, SECTIONS))['categories'][0]['items'][0]
        self.assertEqual(resolve_topped_option(new_product, '0~cheese')['amount'], 67000)


class ToppingsQuoteTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_quote_for_hot_drinks_and_free_herbs(self):
        bot = BookingHarness()
        await bot.seed()
        _, _, _, cfg = await bot.config()
        category = next(c for c in preview_catalog(MENU, SECTIONS)['categories'] if c['key'] == 'hot_drinks')
        request = dict(service='restaurant', guests=2, name='Иван', phone='+79001234567',
                       arrival=str(bot.day)+'T18:00', items=[
                           {'itemId': category['items'][0]['id'], 'optionId': '0~mint~thyme', 'quantity': 1},
                           {'itemId': category['items'][1]['id'], 'optionId': '0~lemon~mint~thyme', 'quantity': 2},
                       ])
        out = await bot.booking_read({'id': 1}, {'action': 'quote', 'values': request}, MENU, SECTIONS, cfg)
        self.assertEqual(out['amount'], 35000 + 2 * (29000 + 7000))
        self.assertEqual(out['data']['items'][0]['option'], 'Мята · Чабрец')

    async def test_quantity_prices_and_distinct_configurations(self):
        bot = BookingHarness()
        await bot.seed()
        _, _, _, cfg = await bot.config()
        product = preview_catalog(MENU, SECTIONS)['categories'][0]['items'][0]
        request = dict(service='restaurant', guests=2, name='Иван', phone='+79001234567',
                       arrival=str(bot.day)+'T18:00', items=[
                           {'itemId': product['id'], 'optionId': '0', 'quantity': 1},
                           {'itemId': product['id'], 'optionId': '0~cheese~greens', 'quantity': 2},
                       ])
        async def quote():
            return await bot.booking_read({'id': 1}, {'action': 'quote', 'values': request}, MENU, SECTIONS, cfg)
        out = await quote()
        self.assertEqual(out['amount'], 194000)
        self.assertEqual(out['data']['items'][1]['option'], 'Сыр · Зелень')
        self.assertEqual(out['data']['items'][1]['option_id'], '0~cheese~greens')
        request['items'][1]['optionId'] = '0~crab'
        with self.assertRaises(WorkflowError):
            await quote()
