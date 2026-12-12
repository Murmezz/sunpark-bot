"""Resolve guest add-ons and their authoritative prices."""
import re
import unicodedata


_NAMES = dict(zip(
    'greens tomatoes paprika mushrooms cheese bacon trout shrimp mint lemon honey ginger syrup milk cream oatmilk poached_egg crab thyme'.split(),
    ('зелень', 'томаты', 'паприка', 'грибы', 'сыр', 'бекон', 'форель с.с.', 'креветки',
     'мята', 'лимон', 'мёд', 'имбирь', 'сироп', 'молоко', 'сливки', 'растительное молоко', 'яйцо пашот', 'краб', 'чабрец'),
))
_IDS = {label.casefold().replace('ё', 'е'): code for code, label in _NAMES.items()}
_IDS['тимьян'] = 'thyme'
_FREE_HOT_HERBS = ('mint', 'thyme')
_FREE_HOT_NOTE = 'Мята и чабрец — бесплатно к горячим напиткам.'


def _without_herbs(text):
    groups = []
    for group in re.split(r'[/;]', text):
        labels = (label.strip() for label in group.split(','))
        kept = [label for label in labels if label and _IDS.get(label.casefold()) not in _FREE_HOT_HERBS]
        if kept:
            groups.append(', '.join(kept))
    return ' / '.join(groups)


def _hot_footer(original, choices):
    # Existing public footer uses one surcharge for the whole list.
    fixed = re.fullmatch(r'(топпинги\s*\+\d{1,4}\s*₽\s*:\s*)(.+)', original, re.I)
    if fixed:
        labels = _without_herbs(fixed[2])
        return '\n'.join(filter(None, (fixed[1] + labels if labels else '', _FREE_HOT_NOTE)))
    # Keep arbitrary notes; if the footer is a multi-price topping list, reprint just its paid options.
    if original.casefold().startswith('топпинги:'):
        paid = [f"{t['label'].lower()} +{t['amount'] // 100} ₽" for t in choices
                if t['id'] not in _FREE_HOT_HERBS]
        original = 'Топпинги: ' + ' · '.join(paid) if paid else ''
    return '\n'.join(filter(None, (original, _FREE_HOT_NOTE)))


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
        hot = category['key'] == 'hot_drinks'
        footer = category['footer']
        if hot:
            # This same catalog transformation runs for the UI and for checkout validation.
            footer = footer.removesuffix('\n' + _FREE_HOT_NOTE)
            if footer == _FREE_HOT_NOTE:
                footer = ''
            category['footer'] = _hot_footer(footer, _parse(footer))
        for item in category['items']:
            desc = item['description']
            if hot and re.fullmatch(r'топп?инги', item['name'].strip(), re.I):
                # Preserve the ID, price and other ingredients of the paid menu row.
                item['description'] = _without_herbs(desc)
                continue
            from_description = desc.casefold().lstrip().startswith('можно добавить:')
            if from_description:
                source = desc
            elif category['key'] in ('breakfast', 'hot_drinks'):
                # The menu lists these add-ons in the category footer.
                source = footer
            else:
                continue
            choices = _parse(source)
            if hot:
                choices = [t for t in choices if t['id'] not in _FREE_HOT_HERBS]
                choices += [{"id": code, "label": _NAMES[code].capitalize(), "amount": 0} for code in _FREE_HOT_HERBS]
            if choices:
                item['toppings'] = choices
                item['topping_limit'] = len(choices)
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
