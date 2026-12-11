"""Dish UI overrides for the Telegram «Разработка» entry point only.

The primary app and old chatbot keep their existing HTML/JS/CSS.
If shared source changes the anchors, update the corresponding overrides.
"""
import logging


HTML_PATCHES = (
    (r"""  <dialog id="picker-dialog" class="picker-dialog" aria-labelledby="picker-title"><div id="picker-content"></div></dialog>
  <dialog id="dish-dialog" aria-labelledby="dish-name">
    <button id="close-dialog" class="close-dialog" type="button" aria-label="Закрыть состав"><span class="icon" data-icon="x" aria-hidden="true"></span></button>
    <p id="dish-section" class="dish-section"></p>
    <h2 id="dish-name"></h2>
    <p id="dish-price" class="dish-price"></p>
    <fieldset id="dish-options" class="dish-options" hidden><legend>Выберите вариант</legend><div id="dish-option-list"></div></fieldset>
    <div id="dish-description-divider" class="detail-rule"></div>
    <h3 id="dish-description-heading">Состав и подача</h3>
    <p id="dish-description" class="dish-description"></p>
    <p id="dish-footer" class="dish-footer"></p>
    <div id="dish-quantity" class="dish-quantity" hidden><span>В корзине</span><div class="quantity-controls"><button id="quantity-minus" type="button" aria-label="Уменьшить количество">−</button><button id="quantity-value" class="quantity-value" type="button" aria-label="Изменить количество">1</button><button id="quantity-plus" type="button" aria-label="Увеличить количество">+</button></div></div>
""", r"""  <dialog id="picker-dialog" class="picker-dialog" aria-labelledby="picker-title"><div id="picker-content"></div></dialog>
  <dialog id="dish-dialog" aria-labelledby="dish-name">
    <button id="close-dialog" class="close-dialog" type="button" aria-label="Закрыть карточку блюда"><span class="icon" data-icon="x" aria-hidden="true"></span></button>
    <p id="dish-section" class="dish-section"></p>
    <h2 id="dish-name"></h2>
    <div class="dish-meta">
      <p id="dish-price" class="dish-price"></p><span id="dish-weight" class="dish-weight" hidden></span>
    </div>
    <fieldset id="dish-options" class="dish-options" hidden><legend>Выберите вариант</legend><div id="dish-option-list"></div></fieldset>
    <div id="dish-description-divider" class="detail-rule"></div>
    <h3 id="dish-description-heading">Состав и подача</h3>
    <p id="dish-description" class="dish-description"></p>
    <section id="dish-nutrition" class="dish-nutrition" aria-labelledby="dish-nutrition-title" aria-live="polite" hidden>
      <h3 id="dish-nutrition-title">Пищевая ценность <span>на 100 г</span></h3>
      <dl class="dish-nutrition-grid" id="dish-nutrition-values"></dl>
    </section>
    <p id="dish-footer" class="dish-footer"></p>
    <div id="dish-quantity" class="dish-quantity" hidden><span>В корзине</span><div class="quantity-controls"><button id="quantity-minus" type="button" aria-label="Уменьшить количество">−</button><button id="quantity-value" class="quantity-value" type="button" aria-label="Изменить количество">1</button><button id="quantity-plus" type="button" aria-label="Увеличить количество">+</button></div></div>
"""),
)

JS_PATCHES = (
    (r"""    renderHub(); updateBackButton(); scrollPage();
  }
  function showDish(item, category, editKey=null) {
    const editing=cart.get(editKey);
""", r"""    renderHub(); updateBackButton(); scrollPage();
  }
  function renderDishDetails() {
    const data=refinedDesign?currentDish?.item.dish_details:null;
    const details=data?.by_option?data.by_option[currentDish.optionId]:data;
    const weight=$('dish-weight'), box=$('dish-nutrition'), values=$('dish-nutrition-values');
    weight.hidden=!(Number.isFinite(details?.weight)&&details.weight>0);
    weight.textContent=weight.hidden?'':rubles.format(details.weight)+' г';
    weight.setAttribute('aria-label',weight.hidden?'':'Вес порции: '+weight.textContent);
    const n=details?.nutrition;
    box.hidden=!(Array.isArray(n)&&n.length===4&&n.every(v=>Number.isFinite(v)&&v>=0));
    values.replaceChildren();
    if(box.hidden)return;
    for(const [label,value,unit] of [['Энергия',n[3],'ккал'],['Белки',n[0],'г'],['Жиры',n[1],'г'],['Углеводы',n[2],'г']]){
      const cell=node('div','dish-nutrition-cell');
      cell.append(node('dt','',label),node('dd','',rubles.format(value)+' '+unit));
      values.append(cell);
    }
  }
  function showDish(item, category, editKey=null) {
    const editing=cart.get(editKey);
"""),
    (r"""    $('dish-name').textContent = item.name;
    $('dish-price').textContent = item.price;
    $('dish-description').textContent = item.description || 'Состав не указан в меню. Уточните у официанта.';
    $('dish-footer').textContent = category.footer || '';
    const showOptions=!editing&&item.options.length>1;
""", r"""    $('dish-name').textContent = item.name;
    $('dish-price').textContent = item.price;
    $('dish-description').textContent = item.description || 'Подробный состав можно уточнить у официанта.';
    $('dish-footer').textContent = category.footer || '';
    const showOptions=!editing&&item.options.length>1;
"""),
    (r"""    item.options.forEach(option=>{
      const label=node('label','option-choice'), input=node('input'); input.type='radio'; input.name='dish-option'; input.value=option.id; input.checked=option.id===currentDish.optionId;
      input.addEventListener('change',()=>{currentDish.optionId=option.id;updateDishAction();});
      label.dataset.optionId=option.id;const name=node('span','option-label');name.append(node('span','',option.label||'Стандартный'),node('small','option-cart-count'));
      label.append(input,name,node('strong','',option.price));
      $('dish-option-list').append(label);
    });
    updateDishAction();
    lockMenuScroll();
""", r"""    item.options.forEach(option=>{
      const label=node('label','option-choice'), input=node('input'); input.type='radio'; input.name='dish-option'; input.value=option.id; input.checked=option.id===currentDish.optionId;
      input.addEventListener('change',()=>{currentDish.optionId=option.id;renderDishDetails();updateDishAction();});
      label.dataset.optionId=option.id;const name=node('span','option-label');name.append(node('span','',option.label||'Стандартный'),node('small','option-cart-count'));
      label.append(input,name,node('strong','',option.price));
      $('dish-option-list').append(label);
    });
    renderDishDetails();
    updateDishAction();
    lockMenuScroll();
"""),
    (r"""      const next=query?cat.title:item.section;if(next&&next!==section)$('items').append(node('h3','subsection',next));section=next;
      const row=node('div','item-row');row.dataset.itemId=item.id;
      const open=button('','item-open',()=>showDish(item,cat));open.setAttribute('aria-label',`${item.name}, ${item.price}. Посмотреть состав`);
      const copy=node('span','item-copy');copy.append(node('span','name',item.name));
      if(item.description)copy.append(node('span','item-description',item.description));
""", r"""      const next=query?cat.title:item.section;if(next&&next!==section)$('items').append(node('h3','subsection',next));section=next;
      const row=node('div','item-row');row.dataset.itemId=item.id;
      const open=button('','item-open',()=>showDish(item,cat));open.setAttribute('aria-label',`${item.name}, ${item.price}. Открыть карточку блюда`);
      const copy=node('span','item-copy');copy.append(node('span','name',item.name));
      if(item.description)copy.append(node('span','item-description',item.description));
"""),
)

DISH_CSS = r"""
/* Guest dish sheet: keep serving size separate from the per-100 g values. */
#dish-dialog .dish-section { color: var(--green); margin: 0 42px 10px 0; padding: 0; overflow-wrap: anywhere; }
#dish-dialog h2 { font-size: clamp(22px,6.6vw,30px); line-height: 1.16; }
#dish-dialog .dish-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
#dish-dialog .dish-meta:has(> [hidden] + [hidden]) { display: none; }
#dish-dialog .dish-price { margin: 12px 0 0; font-size: 19px; }
#dish-dialog .dish-weight { display: inline-flex; align-items: center; border-radius: var(--radius-pill); color: var(--green); background: var(--soft); margin: 12px 0 0; padding: 4px 10px; font-size: 13px; font-weight: 650; }
#dish-dialog [hidden] { display: none !important; }
#dish-dialog .dish-nutrition { padding: clamp(10px,4vw,16px); margin: 16px 0; border: 1px solid var(--line); background: var(--surface); border-radius: var(--radius-control); }
#dish-dialog .dish-nutrition h3 { margin: 0 0 10px; display: flex; justify-content: space-between; gap: 4px 10px; flex-wrap: wrap; font-size: 14px; }
#dish-dialog .dish-nutrition h3 span { color: var(--green); font-size: 12px; font-weight: 500; }
.dish-nutrition-grid { display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 6px; margin: 0; }
.dish-nutrition-cell { padding: 8px 5px; background: var(--surface-alt); border-radius: 12px; text-align: center; min-width: 0; }
.dish-nutrition-cell dt { font-size: 11px; line-height: 1.3; overflow-wrap: anywhere; }
.dish-nutrition-cell dd { font-variant-numeric: tabular-nums; font-size: 13px; font-weight: 650; margin: 3px 0 0; line-height: 1.3; }
@media (max-width: 355px) {
  .dish-nutrition-grid { grid-template-columns: repeat(2, minmax(0,1fr)); }
}
"""


def dish_preview_assets(html, js):
    sources = ((html, HTML_PATCHES), (js, JS_PATCHES))
    if any(source.count(before) != 1 for source, patches in sources for before, _ in patches):
        logging.warning("Dish preview patch requires updating to match the shared assets")
        return html, js

    result = []
    for source, patches in sources:
        for before, after in patches:
            source = source.replace(before, after, 1)
        result.append(source)
    return tuple(result)
