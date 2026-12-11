"""Guest-facing serving weight and nutrition from matched SunPark recipe cards.

Only numerical guest fields are stored here. Recipe, gram-by-ingredient
tables, processes and preparation instructions are intentionally excluded.
The menu identity also includes its description to avoid assigning an old
recipe after a menu change. Unmatched and conflicting records stay hidden.
"""
import re
import unicodedata


def _key(value):
    text = unicodedata.normalize("NFKC", value or "").casefold().replace("ё", "е")
    return " ".join(re.findall(r"[^\W_]+", text))


DETAILS = {('breakfast', 'зеленая греча с яйцом пашот', 'и пармезаном'): {'nutrition': [7.0, 9.0, 15.0, 170.0],
                                                                'weight': 270.0},
 ('breakfast', 'овсяная каша', 'с лепестками миндаля'): {'nutrition': [3.5, 5.0, 20.0, 140.0],
                                                         'weight': 195.0},
 ('breakfast', 'пышные блинчики', 'со сметаной и вареньем'): {'nutrition': [6.5, 10.0, 25.0, 215.0],
                                                              'weight': 235.0},
 ('breakfast', 'сырники', 'со сметаной и вареньем'): {'nutrition': [8.5, 12.0, 18.0, 215.0], 'weight': 185.0},
 ('breakfast', 'шакшука', 'с сыром фета печеным перцем томатами и тостом'): {'nutrition': [7.0,
                                                                                           10.0,
                                                                                           8.0,
                                                                                           150.0],
                                                                             'weight': 360.0},
 ('breakfast', 'яйцо бенедикт', 'с форелью слабой соли ростбифом зеленью'): {'by_option': {'С ростбифом': {'nutrition': [12.0,
                                                                                                                         12.0,
                                                                                                                         10.0,
                                                                                                                         195.0],
                                                                                                           'weight': 220.0},
                                                                                           'С форелью': {'nutrition': [10.0,
                                                                                                                       12.0,
                                                                                                                       10.0,
                                                                                                                       190.0],
                                                                                                         'weight': 220.0}}},
 ('desserts', 'сырники', 'со сметаной и вареньем'): {'nutrition': [8.5, 12.0, 18.0, 215.0], 'weight': 185.0},
 ('grill', 'дорадо', 'на гриле'): {'nutrition': [15.0, 5.0, 2.0, 110.0], 'weight': 340.0},
 ('grill', 'стейк из форели', 'с мятным соусом'): {'nutrition': [15.0, 10.0, 3.0, 160.0], 'weight': 250.0},
 ('grill', 'тигровые креветки гриль', 'с соусом сладкий чили'): {'nutrition': [12.0, 5.0, 10.0, 130.0],
                                                                 'weight': 190.0},
 ('grill', 'шашлык из куриного бедра', 'с соусом чураско'): {'nutrition': [15.0, 10.0, 5.0, 170.0],
                                                             'weight': 360.0},
 ('grill', 'шашлык из свиной шеи', 'с соусом чураско'): {'nutrition': [12.0, 15.0, 5.0, 200.0],
                                                         'weight': 360.0},
 ('hot', 'бефстроганов из телятины', 'в сливочном соусе с картофельным пюре'): {'nutrition': [10.0,
                                                                                              10.0,
                                                                                              12.0,
                                                                                              180.0],
                                                                                'weight': 355.0},
 ('hot', 'бифштекс из говядины', 'с картофельным пюре и грибным соусом'): {'nutrition': [10.0,
                                                                                         12.0,
                                                                                         10.0,
                                                                                         190.0],
                                                                           'weight': 390.0},
 ('hot', 'говяжьи щечки', 'с картофельным пюре и хрустящим луком'): {'nutrition': [10.0, 10.0, 12.0, 180.0],
                                                                     'weight': 355.0},
 ('hot', 'карбонара', 'с перепелиным яйцом'): {'nutrition': [12.0, 15.0, 20.0, 260.0], 'weight': 280.0},
 ('hot', 'паста с говядиной', 'и вялеными томатами'): {'nutrition': [12.0, 10.0, 20.0, 220.0],
                                                       'weight': 340.0},
 ('hot', 'татаки из тунца', 'с овощным соте'): {'nutrition': [12.0, 8.0, 8.0, 150.0], 'weight': 300.0},
 ('hot', 'филе миньон', 'с соусом нью йорк'): {'nutrition': [15.0, 12.0, 5.0, 190.0], 'weight': 318.0},
 ('hot', 'щучьи котлеты', 'с картофельным пюре'): {'nutrition': [8.0, 10.0, 12.0, 170.0], 'weight': 360.0},
 ('kids', 'куриная котлетка эскимо', 'с картофельным пюре'): {'nutrition': [10.0, 10.0, 15.0, 190.0],
                                                              'weight': 240.0},
 ('kids', 'куриные наггетсы', '5 штук'): {'nutrition': [15.0, 15.0, 15.0, 250.0], 'weight': 160.0},
 ('kids', 'куриный супчик', ''): {'nutrition': [6.0, 3.0, 8.0, 85.0], 'weight': 200.0},
 ('kids', 'макарошки с сыром', ''): {'nutrition': [8.0, 10.0, 25.0, 220.0], 'weight': 150.0},
 ('kids', 'мини бургер', 'с куриной котлетой'): {'nutrition': [10.0, 12.0, 20.0, 230.0], 'weight': 235.0},
 ('kids', 'мини пельмени', 'со сметаной'): {'nutrition': [8.0, 10.0, 20.0, 200.0], 'weight': 180.0},
 ('salads', 'микс салат с куриной печенью', 'с соусом демиглас миндалем и томатами черри'): {'nutrition': [12.0,
                                                                                                           12.0,
                                                                                                           10.0,
                                                                                                           200.0],
                                                                                             'weight': 310.0},
 ('salads', 'микс салат с телятиной', 'картофелем шампиньонами и горчичным соусом'): {'nutrition': [12.0,
                                                                                                    10.0,
                                                                                                    10.0,
                                                                                                    180.0],
                                                                                      'weight': 260.0},
 ('salads', 'микс салат со свежеобжаренным тунцом', 'и азиатским соусом'): {'nutrition': [12.0,
                                                                                          7.5,
                                                                                          6.0,
                                                                                          140.0],
                                                                            'weight': 270.0},
 ('salads', 'салат с хрустящими баклажанами', 'томатами и сыром фета'): {'nutrition': [5.0,
                                                                                       12.0,
                                                                                       10.0,
                                                                                       170.0],
                                                                         'weight': 360.0},
 ('sides', 'картофель по деревенски', ''): {'nutrition': [3.0, 12.0, 25.0, 220.0], 'weight': 200.0},
 ('sides', 'картофель фри', ''): {'nutrition': [2.0, 12.0, 25.0, 220.0], 'weight': 200.0},
 ('sides', 'овощи гриль', ''): {'nutrition': [2.0, 8.0, 8.0, 110.0], 'weight': 240.0},
 ('snacks', 'брускетты с ростбифом', 'и вялеными томатами'): {'nutrition': [12.0, 12.0, 15.0, 220.0],
                                                              'weight': 180.0},
 ('snacks', 'брускетты с томатами', 'и песто'): {'nutrition': [6.0, 15.0, 18.0, 230.0], 'weight': 175.0},
 ('snacks', 'брускетты с форелью слабой соли', 'и крем чизом'): {'nutrition': [10.0, 12.0, 15.0, 210.0],
                                                                 'weight': 175.0},
 ('snacks', 'винная тарелка', ''): {'nutrition': [15.0, 20.0, 10.0, 280.0], 'weight': 365.0},
 ('snacks', 'креветки темпура', 'со сладким васаби'): {'nutrition': [12.0, 12.0, 20.0, 240.0],
                                                       'weight': 225.0},
 ('snacks', 'паштет из куриной печени', 'с чиабаттой и брусничным соусом'): {'nutrition': [8.0,
                                                                                           15.0,
                                                                                           15.0,
                                                                                           220.0],
                                                                             'weight': 290.0},
 ('snacks', 'сельдь', 'с маринованным луком картофелем и хлебом'): {'nutrition': [12.0, 10.0, 12.0, 185.0],
                                                                    'weight': 360.0},
 ('snacks', 'тар тар из тунца', 'с ломтиками черного хлеба'): {'nutrition': [15.0, 8.0, 10.0, 170.0],
                                                               'weight': 165.0},
 ('snacks', 'хрустящие ржаные гренки', 'с чесноком сыром и зеленью'): {'nutrition': [8.0, 10.0, 30.0, 240.0],
                                                                       'weight': 240.0},
 ('soups', 'крабовый сливочный суп', 'с пшеничными гренками'): {'nutrition': [3.0, 15.0, 5.0, 170.0],
                                                                'weight': 220.0},
 ('soups', 'уха из форели и трески', 'со сливками'): {'nutrition': [5.0, 3.0, 5.0, 70.0], 'weight': 450.0},
 ('street_food', 'шаверма с крабом', ''): {'nutrition': [8.0, 8.0, 20.0, 180.0], 'weight': 355.0},
 ('street_food', 'шаверма с креветками', ''): {'nutrition': [8.0, 7.0, 20.0, 180.0], 'weight': 360.0},
 ('street_food', 'шаверма с курой', ''): {'nutrition': [10.0, 8.0, 20.0, 190.0], 'weight': 390.0},
 ('street_food', 'шаверма с телятиной', ''): {'nutrition': [12.0, 8.0, 20.0, 200.0], 'weight': 370.0},
 ('wok', 'вок с креветками и овощами', ''): {'nutrition': [9.0, 7.0, 20.0, 180.0], 'weight': 365.0},
 ('wok', 'вок с курой и овощами', ''): {'nutrition': [10.0, 8.0, 20.0, 190.0], 'weight': 375.0},
 ('wok', 'вок с телятиной и овощами', ''): {'nutrition': [12.0, 8.0, 20.0, 200.0], 'weight': 375.0}}


def add_dish_details(catalog):
    for category in catalog["categories"]:
        for item in category["items"]:
            match = DETAILS.get((category["key"], _key(item["name"]), _key(item["description"])))
            if match:
                if "by_option" in match:
                    info = {
                        opt["id"]: match["by_option"][opt["label"]]
                        for opt in item["options"]
                        if opt["label"] in match["by_option"]
                    }
                    if info:
                        item["dish_details"] = {"by_option": info}
                else:
                    item["dish_details"] = match
    return catalog
