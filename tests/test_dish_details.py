import unittest

from dish_details import add_dish_details
from menu_preview import preview_catalog


class DishDetailsTest(unittest.TestCase):
    def details(self, name, description, price):
        menu = {'breakfast': {'title': 'Завтраки', 'items': [(name, description, price)]}}
        result = add_dish_details(preview_catalog(menu, [('Кухня', ['breakfast'])]))
        return result['categories'][0]['items'][0]

    def test_numeric_fields_do_not_change_price(self):
        item = self.details('Сырники', 'со сметаной и вареньем', '520 ₽')
        self.assertEqual(item['dish_details'], {'nutrition': [8.5, 12, 18, 215], 'weight': 185})
        self.assertEqual(item['options'][0]['amount'], 52000)

    def test_multiple_options_never_share_default_nutrition(self):
        item = self.details('Яйцо Бенедикт', 'с форелью слабой соли / ростбифом, зеленью', '850 ₽ / 810 ₽')
        variants = item['dish_details']['by_option']
        self.assertEqual(variants['0']['nutrition'][-1], 190)
        self.assertEqual(variants['1']['nutrition'][-1], 195)
        self.assertNotIn('nutrition', item['dish_details'])

    def test_no_match_does_not_invent_weight_or_nutrition(self):
        for name, description in [('Сырники', 'с манго'), ('Омлет / яичница / скрембл / пашот', 'из 3-х яиц с тостами')]:
            self.assertNotIn('dish_details', self.details(name, description, '520 ₽'))
