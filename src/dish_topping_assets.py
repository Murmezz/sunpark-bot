"""Additional guest preview UI, layered after the base dish detail patch."""
import logging


TOPPING_HTML = r"""    <details id="dish-toppings" class="dish-extras" hidden>
      <summary><span>Топинги</span><strong id="dish-topping-summary"></strong></summary>
      <div id="dish-topping-options" class="dish-topping-options" role="group" aria-label="Выбор топинга"></div>
    </details>
    <p id="dish-topping-edit" class="dish-topping-edit" hidden></p>
    <details id="dish-existing" class="dish-extras" hidden>
      <summary><span>Уже в корзине</span><strong>Изменить</strong></summary>
      <div id="dish-existing-lines" class="dish-topping-options"></div>
    </details>
"""

TOPPING_CSS = r"""
/* Compact portrait sheet; leave 44px targets for real controls. */
#dish-dialog, .items .item-row[data-item-id] { user-select: none; -webkit-user-select: none; -webkit-tap-highlight-color: transparent; }
#dish-dialog button, #dish-dialog summary, .items .item-row button { -webkit-tap-highlight-color: transparent; }
.items .item-row[data-item-id] { cursor: pointer; }
.items .item-row:active { background: var(--surface-alt); }
#dish-dialog { padding-top: 21px; }
#dish-dialog::before { margin: -10px auto 10px; height: 3px; }
#dish-dialog .dish-section { margin: 0 42px 3px 0; line-height: 1.3; }
#dish-dialog h2 { font-size: clamp(22px,6.1vw,27px); }
#dish-dialog .dish-price, #dish-dialog .dish-weight { margin-top: 5px; }
#dish-dialog .detail-rule { margin: 10px 0; }
#dish-dialog #dish-description-heading { margin: 0 0 3px; font-size: 14px; }
#dish-dialog .dish-description { margin: 0 0 8px; line-height: 1.45; }
#dish-dialog .dish-options { margin: 8px 0; }
#dish-dialog .dish-options legend { font-size: 14px; margin-bottom: 5px; }
#dish-dialog .option-choice { min-height: 44px; padding: 7px 10px; }
#dish-dialog .dish-options>div { gap: 5px; }
#dish-dialog .dish-nutrition { padding: 8px 10px; margin: 8px 0; border-radius: var(--radius-detail); }
#dish-dialog .dish-nutrition h3 { margin-bottom: 5px; }
#dish-dialog .dish-nutrition-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 4px; }
#dish-dialog .dish-nutrition-cell { padding: 4px 2px; }
#dish-dialog .dish-nutrition-cell dd { margin-top: 2px; font-size: 12px; }
#dish-dialog .dish-footer { margin: 7px 0 0; line-height: 1.4; }
#dish-dialog .dish-actions { margin-top: 8px; padding-top: 8px; padding-bottom: max(10px, var(--safe-bottom)); bottom: calc(-1 * max(20px, var(--safe-bottom))); }
#dish-dialog .dish-quantity { margin: 0 0 6px; }
#dish-dialog #dish-add { min-height: 46px; }
#dish-dialog .dish-actions .secondary-button { margin-top: 3px; }
.dish-extras { border: 1px solid var(--line); margin: 8px 0; background: var(--surface); border-radius: var(--radius-detail); }
.dish-extras summary { display: flex; align-items: center; gap: 8px; min-height: 44px; padding: 6px 10px; font-size: 14px; cursor: pointer; list-style: none; }
.dish-extras summary::-webkit-details-marker { display: none; }
.dish-extras summary strong { margin-left: auto; font-size: 13px; font-weight: 600; text-align: right; overflow-wrap: anywhere; color: var(--green); }
.dish-extras summary::after { content: ''; width: 7px; height: 7px; border-right: 1.5px solid var(--green); border-bottom: 1.5px solid var(--green); transform: rotate(45deg); margin: -4px 3px 0 2px; flex: none; }
.dish-extras[open] summary::after { transform: rotate(225deg); margin-top: 4px; }
.dish-topping-options { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 5px; padding: 1px 7px 7px; }
.dish-topping-choice { min-height: 44px; padding: 3px 7px; border: 1px solid var(--line); border-radius: 12px; background: var(--paper); text-align: left; font-size: 13px; line-height: 1.25; overflow-wrap: anywhere; }
.dish-topping-choice small { display: block; color: var(--green); font-size: 12px; }
.dish-topping-choice[aria-pressed=true] { border-color: var(--green); background: var(--surface-alt); font-weight: 650; }
.dish-topping-edit { font-size: 13px; color: var(--green); margin: 6px 0; }
"""

REPLACEMENTS = (
    (r"""  $('search').addEventListener('input',e=>{""", r"""
  // The tabs retain their native horizontal scroll. Swipes elsewhere in the
  // restaurant menu page the visible category, never the outer Telegram sheet.
  function setupMenuSwipe() {
    const menu=$('menu-view');
    let gesture=null, blockTouchClick=false;
    const enabled=()=>appView==='menu'&&!menu.hidden&&!$('menu-hub').hidden&&!query&&
      document.activeElement!==$('search')&&!document.querySelector('dialog[open]');
    menu.addEventListener('touchstart',event=>{
      gesture=null;
      blockTouchClick=false;
      if(!enabled()||event.touches.length!==1||
          event.target.closest?.('#categories,#groups,#menu-search,input,textarea,select,[contenteditable=true]'))return;
      const t=event.touches[0];
      gesture={id:t.identifier,x:t.clientX,y:t.clientY,axis:null,cat:categoryKey,group:groupIndex};
    },{passive:true});
    menu.addEventListener('touchmove',event=>{
      if(!gesture)return;
      if(!enabled()||event.touches.length!==1){gesture=null;return;}
      const t=event.touches[0];
      if(t.identifier!==gesture.id){gesture=null;return;}
      const dx=Math.abs(t.clientX-gesture.x), dy=Math.abs(t.clientY-gesture.y);
      if(!gesture.axis&&Math.max(dx,dy)>=12){
        if(dx>dy*1.35)gesture.axis='horizontal';
        else if(dy>=dx)gesture.axis='vertical';
      }
      if(gesture.axis==='horizontal'&&event.cancelable)event.preventDefault();
    },{passive:false});
    menu.addEventListener('touchcancel',()=>{gesture=null;},{passive:true});
    menu.addEventListener('touchend',event=>{
      const g=gesture;
      gesture=null;
      if(g?.axis!=='horizontal'||!enabled()||g.cat!==categoryKey||g.group!==groupIndex||event.touches.length)return;
      const t=Array.from(event.changedTouches).find(x=>x.identifier===g.id);
      if(!t)return;
      const dx=t.clientX-g.x, dy=t.clientY-g.y;
      const threshold=Math.max(46,Math.min(72,menu.clientWidth*.14));
      if(Math.abs(dx)<threshold||Math.abs(dx)<Math.abs(dy)*1.4)return;
      blockTouchClick=true;
      if(event.cancelable)event.preventDefault();
      const chips=Array.from($('categories').querySelectorAll('button[data-category]'));
      const current=chips.findIndex(b=>b.dataset.category===categoryKey);
      const next=current>=0?chips[current+(dx<0?1:-1)]:null;
      if(!next)return;
      next.click();
      scrollPage();
    },{passive:false});
    menu.addEventListener('click',event=>{
      if(blockTouchClick&&(event.pointerType==='touch'||event.sourceCapabilities?.firesTouchEvents)){
        event.preventDefault();
        event.stopImmediatePropagation();
        blockTouchClick=false;
      }
    },true);
  }
  setupMenuSwipe();
  $('search').addEventListener('input',e=>{""", 1),
    (r"""$('dish-add').disabled=!option||!line&&currentDish.item.available===false;""", r"""$('dish-add').disabled=!option||(!line||currentDish.adding)&&currentDish.item.available===false||currentDish.adding&&!!line&&line.quantity>=99;""", 1),
    (r"""$('dish-add').textContent=line?'Готово':option?""", r"""$('dish-add').textContent=line&&!currentDish.adding?'Готово':option?""", 1),
    (r"""if(cart.has(selectedDishKey())) { closeDish(); return; }""", r"""if(!currentDish.adding&&cart.has(selectedDishKey())) { closeDish(); return; }""", 1),
    (r"""  function cartKey(itemId,optionId)""", r"""  function dishOption(item, encoded) {
    if(typeof encoded!=='string') return null;
    const [baseId,...ids]=encoded.split('~');
    const base=item.options.find(o=>o.id===baseId);
    if(!base||!ids.length) return base||null;
    const allowed=item.toppings||[];
    const picked=ids.map(id=>allowed.find(t=>t.id===id));
    if(picked.some(t=>!t)||ids.length>(item.topping_limit||0)||ids.join('~')!==[...new Set(ids)].sort().join('~')||!Number.isSafeInteger(base.amount))return null;
    const amount=base.amount+picked.reduce((sum,t)=>sum+t.amount,0);
    return {...base,id:encoded,amount,price:money(amount),label:[base.label,...picked.map(t=>t.label)].filter(Boolean).join(' · ')};
  }
  function dishSelectionId() {
    return currentDish?.optionId?[currentDish.optionId,...currentDish.toppingIds].join('~'):null;
  }
  function paintDishToppings() {
    const {item,editKey,toppingIds}=currentDish;
    const field=$('dish-toppings'), list=$('dish-topping-options');
    const selected=(item.toppings||[]).filter(t=>toppingIds.includes(t.id));
    const label=selected.map(t=>t.label).join(', ')||'Без топинга';
    $('dish-topping-summary').textContent=label;
    $('dish-topping-edit').hidden=!editKey||!selected.length;
    $('dish-topping-edit').textContent=selected.length?'Топинги: '+label:'';
    field.hidden=!item.toppings?.length||!!editKey;
    list.replaceChildren();
    if(field.hidden)return;
    const available=!!currentDish.item.options.find(o=>o.id===currentDish.optionId&&Number.isSafeInteger(o.amount));
    const make=(name,pressed,suffix,apply,disabled=false)=>{
      const b=button('', 'dish-topping-choice',apply);
      b.setAttribute('aria-pressed',String(pressed));b.disabled=disabled;
      b.append(node('span','',name),node('small','',suffix));
      return b;
    };
    const toggle=ids=>{
      currentDish.toppingIds=ids.sort();
      const index=[...list.children].indexOf(document.activeElement);
      paintDishToppings(); updateDishAction();
      if(index>=0)list.children[index]?.focus({preventScroll:true});
    };
    list.append(make('Без топинга',!selected.length,'',()=>toggle([])));
    for(const t of item.toppings){
      const on=toppingIds.includes(t.id), max=item.topping_limit||1;
      list.append(make(t.label,on,'+'+money(t.amount),()=>{
        if(on)toggle(toppingIds.filter(id=>id!==t.id));
        else if(max===1)toggle([t.id]);
        else if(toppingIds.length<max)toggle([...toppingIds,t.id]);
      },!available||(!on&&max>1&&toppingIds.length>=max)));
    }
  }
  function paintExistingDishLines() {
    const {item,category,editKey}=currentDish;
    const field=$('dish-existing'), list=$('dish-existing-lines');
    field.hidden=!!editKey||!item.toppings?.length||itemCartLines(item.id).length<2;
    list.replaceChildren();
    if(field.hidden)return;
    for(const [key,line] of itemCartLines(item.id)){
      const opt=dishOption(item,line.optionId);
      if(!opt)continue;
      list.append(button((opt.label||'Без топинга')+' · '+line.quantity+' шт.', 'dish-topping-choice',()=>{
        closeDish();showDish(item,category,key);
      }));
    }
  }
  function cartKey(itemId,optionId)""", 1),
    (r"""option=product?.item.options.find(o=>o.id===line.optionId);""", r"""option=product?dishOption(product.item,line.optionId):null;""", 1),
    (r"""return currentDish?.optionId?cartKey(currentDish.item.id,currentDish.optionId):null;""", r"""return currentDish?.optionId?cartKey(currentDish.item.id,dishSelectionId()):null;""", 1),
    (r"""item.options.length===1&&quantity>=99""", r"""item.options.length===1&&!item.toppings?.length&&quantity>=99""", 1),
    (r"""(item.options.length===1?(quantity?'Увеличить: ':'Добавить: '):'Выбрать вариант: ')""", r"""(item.toppings?.length?'Выбрать топинг: ':item.options.length===1?(quantity?'Увеличить: ':'Добавить: '):'Выбрать вариант: ')""", 1),
    (r"""currentDish.item.options.find(o=>o.id===currentDish.optionId);""", r"""dishOption(currentDish.item,dishSelectionId());""", 3),
    (r"""const {item,optionId}=currentDish,option=item.options.find(o=>o.id===optionId);""", r"""const {item}=currentDish,option=dishOption(item,dishSelectionId());""", 1),
    (r"""$('dish-quantity').hidden=!option;""", r"""$('dish-quantity').hidden=!option||(!line&&!!currentDish.item.toppings?.length);""", 1),
    (r"""const quantity=cart.get(cartKey(currentDish.item.id,label.dataset.optionId))?.quantity||0;""", r"""const quantity=itemCartLines(currentDish.item.id).reduce((sum,[,l])=>sum+(l.optionId.split('~')[0]===label.dataset.optionId?l.quantity:0),0);""", 1),
    (r"""function showDish(item, category, editKey=null) {""", r"""function showDish(item, category, editKey=null, revealToppings=false, revealExisting=false) {""", 1),
    (r"""    currentDish={item,category,editKey,optionId:editing?.optionId??(item.options.length===1?item.options[0].id:selected.length===1?selected[0][1].optionId:null)};""", r"""    const [existingOption,...toppingIds]=(editing?.optionId||'').split('~');
    currentDish={item,category,editKey,toppingIds,adding:revealToppings,optionId:existingOption||(item.options.length===1?item.options[0].id:selected.length===1?selected[0][1].optionId.split('~')[0]:null)};
    $('dish-toppings').open=revealToppings;
    $('dish-existing').open=revealExisting;""", 1),
    (r"""$('dish-description').textContent = item.description || 'Подробный состав можно уточнить у официанта.';""", r"""$('dish-description').textContent = (item.toppings_source==='description'?'':item.description) || 'Подробный состав можно уточнить у официанта.';""", 1),
    (r"""$('dish-footer').textContent = category.footer || '';""", r"""$('dish-footer').textContent = item.toppings_source==='footer'?'':(category.footer||'');""", 1),
    (r"""currentDish.optionId=option.id;renderDishDetails();updateDishAction();""", r"""currentDish.optionId=option.id;renderDishDetails();paintDishToppings();updateDishAction();""", 1),
    (r"""    renderDishDetails();
    updateDishAction();""", r"""    renderDishDetails();
    paintDishToppings();
    paintExistingDishLines();
    updateDishAction();""", 1),
    (r"""const row=node('div','item-row');row.dataset.itemId=item.id;""", r"""const row=node('div','item-row');row.dataset.itemId=item.id;
      row.addEventListener('click',e=>{if(!e.defaultPrevented&&!e.target.closest?.('button,a,input,label'))showDish(item,cat);});""", 1),
    (r"""if(item.options.length===1&&Number.isSafeInteger(item.options[0].amount))addProduct(item,item.options[0]);else showDish(item,cat);""", r"""if(item.toppings?.length)showDish(item,cat,null,true);else if(item.options.length===1&&Number.isSafeInteger(item.options[0].amount))addProduct(item,item.options[0]);else showDish(item,cat);""", 1),
    (r"""else if(lines.length)showDish(item,cat);""", r"""else if(lines.length)showDish(item,cat,null,false,true);""", 1),
    (r"""        if(item.options.length!==1){showDish(item,cat);return;}
        editProductQuantity(item,item.options[0]);""", r"""        const lines=itemCartLines(item.id);
        if(lines.length===1){const opt=dishOption(item,lines[0][1].optionId);if(opt)editProductQuantity(item,opt);return;}
        if(item.options.length!==1||item.toppings?.length){showDish(item,cat,null,false,true);return;}
        editProductQuantity(item,item.options[0]);""", 1),
)

def topping_preview_assets(html, js):
    anchor = '    <p id="dish-footer" class="dish-footer"></p>'
    if html.count(anchor) != 1 or any(js.count(before) != count for before, _, count in REPLACEMENTS):
        logging.warning("Dish topping preview anchors changed; leaving the base dish UI intact")
        return html, js
    for before, after, _ in REPLACEMENTS:
        js = js.replace(before, after)
    return html.replace(anchor, TOPPING_HTML + anchor), js
