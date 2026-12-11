"""Parse guest add-ons only where the current menu explicitly lists them."""
import re
import unicodedata

TOPPING_LIMIT = 1

_NAMES = dict(zip(
    'greens tomatoes paprika mushrooms cheese bacon trout shrimp mint lemon honey ginger syrup milk cream oatmilk poached_egg crab'.split(),
    ('зелень', 'томаты', 'паприка', 'грибы', 'сыр', 'бекон', 'форель с.с.', 'креветки',
     'мята', 'лимон', 'мёд', 'имбирь', 'сироп', 'молоко', 'сливки', 'растительное молоко', 'яйцо пашот', 'краб'),
))
_IDS = {label.casefold().replace('ё', 'е'): code for code, label in _NAMES.items()}


def _parse(text):
    text = unicodedata.normalize("NFKC", text or "").strip().casefold().replace("ё", "е")
    globally = re.fullmatch(r'топпинги\s*\+([0-9]{1,4})\s*₽\s*:\s*(.+)', text)
    if globally:
        groups = [globally[2] + ' +' + globally[1] + ' ₽']
    elif text.startswith('топпинги:'):
        groups = text.partition(':')[2].split('·')
    elif text.startswith('можно добавить:'):
        groups = text.partition(':')[2].split('/')
    else:
        return []
    choices = {}
    for group in groups:
        match = re.fullmatch(r'\s*(.*?)\s*\+([0-9]{1,4})\s*₽\s*', group)
        if not match:
            continue
        amount = int(match[2]) * 100
        for label in re.split(r'[/,]', match[1]):
            code = _IDS.get(label.strip())
            if code and code not in choices:
                name = _NAMES[code]
                choices[code] = {"id": code, "label": name[0].upper() + name[1:], "amount": amount}
    return list(choices.values())


def set_menu_toppings(catalog):
    for category in catalog['categories']:
        for item in category['items']:
            desc = item['description']
            from_description = desc.casefold().lstrip().startswith('можно добавить:')
            if from_description:
                source = desc
            elif category['key'] in ('breakfast', 'hot_drinks'):
                # The menu lists these add-ons in the category footer.
                source = category['footer']
            else:
                continue
            choices = _parse(source)
            if choices:
                item['toppings'] = choices
                item['topping_limit'] = TOPPING_LIMIT
                item['toppings_source'] = 'description' if from_description else 'footer'
    return catalog


def resolve_topped_option(item, raw):
    if not item or not isinstance(raw, (str, int)) or len(str(raw)) > 180:
        return None
    base, *ids = str(raw).split('~')
    option = next((o for o in item['options'] if str(o['id']) == base), None)
    if not option or not ids:
        return option
    allowed = {o['id']: o for o in item.get('toppings', ())}
    if ids != sorted(set(ids)) or len(ids) > item.get('topping_limit', 0) or not all(i in allowed for i in ids):
        return None
    if type(option.get('amount')) is not int:
        return None
    picked = [allowed[i] for i in ids]
    return {**option, "id": str(raw),
            "label": " · ".join(filter(None, [option['label'], *(t['label'] for t in picked)])),
            "amount": option['amount'] + sum(t['amount'] for t in picked)}
