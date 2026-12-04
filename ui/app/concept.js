// Functional screens for the approved SunPark concept; authenticated API only.
let conceptState=null,conceptStack=[],conceptSequence=0,conceptPoll=null;
let offersRequest = null;
const confirmedRestaurantOrders = new Map();
function invalidateOffers() {
  offersValidUntil = 0;
  offersRequest = null;
}
function serviceOffers(service) {
  const select = offers => ({rates:offers.rates.filter(rate => rate.service===service), rules:offers.rules});
  if (Date.now() < offersValidUntil) return select(catalog.booking_features.offers);
  if (!offersRequest) {
    const request = api('booking_read',{action:'offers'}).then(offers => {
      if (offersRequest === request) {
        catalog.booking_features.offers = offers;
        offersValidUntil = Date.now() + 60_000;
      }
      return offers;
    }).finally(() => { if (offersRequest===request) offersRequest=null; });
    offersRequest = request;
  }
  return offersRequest.then(select);
}
const conceptLabels={wave:'Волна',wake:'Вейк',hotel:'Отель',restaurant:'Ресторан'};
const conceptStatus={paid:'Оплачено',hold:'Ожидает оплаты',checkout:'Ожидает оплаты',expired:'Оплата не завершена',payment_error:'Оплата не завершена',payment_review:'Платёж проверяется'};
const moscowClock = new Intl.DateTimeFormat('en-CA', {
  timeZone:'Europe/Moscow', year:'numeric', month:'2-digit', day:'2-digit',
  hour:'2-digit', minute:'2-digit', hourCycle:'h23',
});
function cParts(stamp=Date.now()/1000){const p=Object.fromEntries(moscowClock.formatToParts(new Date(stamp*1000)).map(p=>[p.type,p.value]));return {day:`${p.year}-${p.month}-${p.day}`,time:`${p.hour}:${p.minute}`};}
function cStamp(stamp){const p=cParts(stamp);return displayDate(p.day,{day:'numeric',month:'long'})+' · '+p.time;}
function cTitle(root,title,subtitle=''){refinedProgress(root);root.append(node('h1','concept-title',title));if(subtitle)root.append(node('p','concept-subtitle',subtitle));}
function cHint(root,text){const e=node('p','concept-hint',text);root.append(e);return e;}
function cTag(root,text,paid=false){const tag=node('span','concept-tag'+(paid?' paid':''),text);refinedTag(tag,paid?'paid':Object.keys(conceptStatus).find(key=>conceptStatus[key]===text)||'');root.append(tag);}
function cNotice(root,title,text){const box=node('section','concept-notice');box.append(icon('info'),node('div'));box.lastChild.append(node('strong','',title),node('p','',text));root.append(box);}
function cRows(root,rows){const list=node('dl','concept-summary');for(const [label,value] of rows){const r=node('div');r.append(node('dt','',label),node('dd','',String(value)));list.append(r);}root.append(list);return list;}
function cEmpty(root,title,copy,ico='calendar-blank'){const box=node('section','concept-empty');box.append(icon(ico),node('h2','',title),node('p','',copy));root.append(box);}
function cFooter(root,label,action,secondary){const box=node('div','concept-footer');const b=button(label,'primary-button',action);box.append(b);if(secondary)box.append(button(secondary[0],'text-button',secondary[1]));root.append(box);refinedDock(root,box);return b;}
function cTotal(root,sum,label='Итого'){const total=node('div','concept-total');total.append(node('span','',label),node('strong','',money(sum)));root.append(total);return total;}
function cField(root, values, key, label, type = 'text', optional = false) {
  const box = node('div', 'form-field');
  const caption = node('label', 'field-label', label);
  const input = node('input', 'field-input');
  input.type = type;
  input.name = key;
  input.id = 'concept-' + key;
  caption.htmlFor = input.id;
  input.value = values[key] ?? '';
  input.required = !optional;
  input.maxLength = key === 'phone' ? 25 : 200;
  if (type === 'tel') input.autocomplete = 'tel';
  if (key === 'name') input.autocomplete = 'name';
  const error = node('p', 'field-error');
  error.id = input.id + '-error';
  error.dataset.field = key;
  error.setAttribute('role', 'alert');
  input.addEventListener('input', () => {
    values[key] = type === 'number' ? Number(input.value) : input.value;
    input.removeAttribute('aria-invalid');
    input.removeAttribute('aria-describedby');
    error.textContent = '';
    cSaveDraft();
  });
  box.append(caption, input, error);
  root.append(box);
  return input;
}
function cSelect(root,v,key,label,values){const box=node('div','form-field'),l=node('label','field-label',label),input=node('select','field-input');input.id='concept-'+key;l.htmlFor=input.id;for(const [value,text] of values){const option=node('option','',text);option.value=String(value);option.selected=String(v[key])===String(value);input.append(option);}if(!values.some(([value])=>String(value)===String(v[key])))v[key]=values[0]?.[0]||'';input.value=String(v[key]);input.addEventListener('change',()=>{v[key]=input.value;cSaveDraft();});box.append(l,input);root.append(box);return input;}
function cCheck(root,v,key,label){const l=node('label','concept-check'),i=node('input');i.type='checkbox';i.checked=!!v[key];i.addEventListener('change',()=>v[key]=i.checked);l.append(i,node('span','',label));root.append(l);return i;}
function cCounter(root,v,key,label,min=1,max=200,onchange,editable=false){
  const row=node('div','concept-counter');
  const controls=node('div',editable?'number-stepper editable-stepper':'number-stepper');
  row.append(node('span','',label));
  const output=editable?node('input','stepper-value'):node('output');
  if(editable){
    output.type='text';
    output.inputMode='numeric';
    output.autocomplete='off';
    output.setAttribute('aria-label','Количество гостей');
  }
  const down=button('','icon-button',()=>setValue(v[key]-1,true));
  const up=button('','icon-button',()=>setValue(v[key]+1,true));
  down.append(icon('minus'));up.append(icon('plus'));
  down.setAttribute('aria-label','Уменьшить: '+label);
  up.setAttribute('aria-label','Увеличить: '+label);
  function setValue(value,show,notify=true){
    const previous=v[key];
    v[key]=Math.max(min,Math.min(max,Number(value)||min));
    if(editable){if(show)output.value=String(v[key]);}
    else output.textContent=String(v[key]);
    down.disabled=v[key]<=min;up.disabled=v[key]>=max;cSaveDraft();
    if(notify&&v[key]!==previous)onchange?.();
  }
  if(editable){
    output.addEventListener('focus',()=>output.select());
    output.addEventListener('input',()=>{
      const digits=output.value.replace(/[^0-9]/g,'');
      if(digits!==output.value)output.value=digits;
      if(digits)setValue(digits,false);
    });
    output.addEventListener('blur',()=>setValue(v[key],true,false));
    output.addEventListener('keydown',event=>{
      if(event.key==='Enter'){event.preventDefault();output.blur();}
    });
  }
  controls.append(down,output,up);row.append(controls);root.append(row);
  setValue(v[key]??min,true,false);
  return row;
}
function cChoice(root,title,detail,price,selected,action){const b=button('','concept-choice'+(selected?' selected':''),action);b.setAttribute('aria-pressed',String(selected));const copy=node('span');copy.append(node('strong','',title));if(detail)copy.append(node('small','',detail));b.append(icon(selected?'check-circle':'circle'),copy,node('b','',price));root.append(b);return b;}
function cOrderCard(root,order){const b=button('','concept-order',()=>openConcept('order',{order:order.id}));const head=node('div'),status=node('span','concept-tag',conceptStatus[order.status]||order.status);refinedTag(status,order.status);head.append(node('strong','',conceptLabels[order.service]||order.service),status);b.append(head,node('p','',order.service==='hotel'?displayDate(order.data.arrival)+' – '+displayDate(order.data.departure):cStamp(order.starts_at)),node('small','',order.data.title||''),node('b','',money(order.amount)));root.append(b);return b;}
function cPhoto(root,service){if(!service?.photos?.length)return;let index=0;const frame=node('figure','concept-photo');let image=serviceImage(service.photos[0],service.id==='hotel'?'Интерьер SunPark Hotel':service.title);const prev=button('','concept-photo-prev',()=>move(-1)),next=button('','concept-photo-next',()=>move(1)),count=node('figcaption','','1 / '+service.photos.length);prev.append(icon('arrow-left'));next.append(icon('arrow-right'));prev.setAttribute('aria-label','Предыдущее фото');next.setAttribute('aria-label','Следующее фото');function move(delta){index=(index+delta+service.photos.length)%service.photos.length;const replacement=serviceImage(service.photos[index],service.id==='hotel'?'Интерьер SunPark Hotel':service.title);image.replaceWith(replacement);image=replacement;frame.classList.remove('image-missing');count.textContent=(index+1)+' / '+service.photos.length;}frame.append(image,node('span','photo-fallback','Фото временно недоступно'),prev,next,count);root.append(frame);}
function cSaveDraft(){const s=conceptState;if(!s?.values?.service||!catalog?.user?.id)return;try{localStorage.setItem(`sunpark:v2:draft:${catalog.user.id}:${s.values.service}`,JSON.stringify(s.values));}catch(_){}}
function cDraft(service){let saved={};try{saved=JSON.parse(localStorage.getItem(`sunpark:v2:draft:${catalog.user.id}:${service}`)||'{}');}catch(_){}if(!saved||typeof saved!=='object'||Array.isArray(saved))saved={};return {...saved,service,guests:Number.isInteger(saved.guests)?saved.guests:service==='hotel'?2:1,name:typeof saved.name==='string'?saved.name:catalog.user.first_name||'',phone:typeof saved.phone==='string'?saved.phone:'',addons:Array.isArray(saved.addons)?saved.addons:[],children:Array.isArray(saved.children)?saved.children:[]};}
function cReport(error) {
  const root = $('concept-content');
  for (const field of root.querySelectorAll('.form-field')) {
    const input = field.querySelector('input[name]');
    const slot = field.querySelector('.field-error');
    if (!input || !slot) continue;
    const message = error.fields?.[input.name];
    slot.textContent = message || '';
    if (message) {
      input.setAttribute('aria-invalid', 'true');
      if (refinedDesign) input.setAttribute('aria-describedby', slot.id);
    } else {
      input.removeAttribute('aria-invalid');
      input.removeAttribute('aria-describedby');
    }
  }

  let banner = $('concept-error');
  if (!banner) {
    banner = node('p', 'native-error');
    banner.id = 'concept-error';
    banner.setAttribute('role', 'alert');
    root.append(banner);
  }
  const firstInvalid = refinedDesign ? root.querySelector('input[aria-invalid=true]') : null;
  banner.textContent = firstInvalid ? '' : error.message;
  if (firstInvalid) {
    firstInvalid.focus({ preventScroll: true });
    firstInvalid.closest('.form-field').scrollIntoView({ block: 'nearest' });
  } else {
    banner.scrollIntoView({ block: 'center' });
  }
}
async function cSubmit(action,values,done,buttonNode){if(busy)return;busy=true;const restore=buttonLoading(buttonNode,action==='checkout'?'Открываем оплату…':'Сохраняем…');try{const result=await api('booking_write',{action,values});if(['save_rules','save_rate'].includes(action))invalidateOffers();await done(result);}catch(error){cReport(error);}finally{busy=false;restore();}}
function cLoad(s){const {screen,args,values:v}=s;
 const offers=catalog.booking_features?.offers;
 if(offers && ['landing','hotel_dates'].includes(screen))return serviceOffers(v.service);
 if(['landing','time','hotel_dates','rooms'].includes(screen))return api('booking_read',{action:'availability',service:v.service,month:v.month||cParts().day.slice(0,7),arrival:screen==='rooms'?v.arrival:undefined,departure:screen==='rooms'?v.departure:undefined,guests:v.guests,children:v.children,addons:v.addons});
 if(screen==='addons')return api('booking_read',{action:'addons',service:v.service});
 if(screen==='review')return api('booking_read',{action:'quote',values:v});
 if(screen==='plans')return api('booking_read',{action:'plans'});
 if(['order','qr','payment','transfer'].includes(screen))return api('booking_read',{action:'order',order:args.order});
 if(screen==='staff_tables')return api('booking_read',{action:'staff_tables'});
 if(screen==='scan_result')return api('booking_read',args.token?{action:'qr',token:args.token}:{action:'lookup_order',code:args.code});
 if(['inventory','edit'].includes(screen))return api('booking_read',{action:'inventory'});
 if(['calendar','preorders'].includes(screen))return api('booking_read',{action:screen,service:args.service||'wave',date:args.date||cParts().day});
 return {};
}
async function openConcept(screen,args={},reset=false,values){clearTimeout(conceptPoll);cSaveDraft();if(reset)conceptStack=[];else if(conceptState?.data&&appView==='concept')conceptStack.push({...conceptState,values:clone(conceptState.values),scroll:pageScrollTop()});
 const seq=++conceptSequence;const v=values||args.values||(args.service?cDraft(args.service):conceptState?.values||{});conceptState={screen,args,values:v,data:null};setView('concept');scrollPage();const root=$('concept-content');clearLoading(root);
 let finish;
 try {
   const result=cLoad(conceptState);
   if(result instanceof Promise)finish=beginLoading(root,conceptLoadingLabel(screen,v.service));
   const data=finish?await result:result;
   if(seq!==conceptSequence||appView!=='concept')return;
   conceptState.data=data;cRender();
 } catch(error){if(seq!==conceptSequence||appView!=='concept')return;root.replaceChildren();if(error.status===401)renderSessionRecovery(root,error);else if(screen==='review'&&conceptStack.length){conceptBack();cReport(error);}else{cEmpty(root,'Не удалось продолжить',error.message,'info');cFooter(root,'Попробовать снова',()=>openConcept(screen,args,false,v));}}finally{finish?.();if(seq===conceptSequence&&appView==='concept')revealContent(root);}
}
function conceptBack(){
  clearTimeout(conceptPoll);
  conceptSequence++;
  clearLoading($('concept-content'));
  cSaveDraft();
  if(conceptStack.length){
    conceptState=conceptStack.pop();setView('concept');cRender();
    revealContent($('concept-content'));scrollPage(conceptState.scroll||0);
    return;
  }
  const fromCart=conceptState?.args.returnToCart;
  const previousScroll=conceptState?.args.cartScrollTop||0;
  conceptState=null;
  if(fromCart){
    cartOpen=true;setView('cart');scrollPage(previousScroll);
  }else{
    setView('home');scrollPage();
  }
}
$('concept-back').addEventListener('click',conceptBack);
$('preorder-checkout').addEventListener('click',()=>{const v=cDraft('restaurant');v.items=[...cart.values()].map(line=>({...line}));v.guests=v.guests||2;openConcept('arrival',{service:'restaurant',returnToCart:true,cartScrollTop:pageScrollTop()},true,v);});
function cRender(){const s=conceptState;if(!s||!s.data)return;const root=$('concept-content');root.replaceChildren();root.className='';root.dataset.screen=s.screen;if(s.screen==='landing')return cLanding(root,s);if(s.screen==='addons')return cAddons(root,s);if(s.screen==='time')return cTime(root,s);if(s.screen==='hotel_dates')return cHotelDates(root,s);if(s.screen==='rooms')return cRooms(root,s);if(s.screen==='contacts')return cContacts(root,s);if(s.screen==='arrival')return cArrival(root,s);if(s.screen==='review')return cReview(root,s);if(s.screen==='plans')return cPlans(root,s);if(s.screen==='order')return cOrder(root,s);if(s.screen==='qr')return cQR(root,s);if(s.screen==='payment')return cPayment(root,s);if(s.screen==='transfer')return cTransfer(root,s);if(s.screen==='staff_tables')return cStaff(root,s);if(s.screen==='scan')return cScanner(root,s);if(s.screen==='scan_result')return cScanned(root,s);if(s.screen==='calendar'||s.screen==='preorders')return cCalendarView(root,s);if(s.screen==='inventory')return cInventory(root,s);if(s.screen==='edit')return cEdit(root,s);}
function cLanding(root,s){const service=catalog.services.items.find(item=>item.id===s.values.service);cTitle(root,service.title,service.subtitle);cPhoto(root,service);if(service.id==='hotel'){cHint(root,'19 номеров у Суздальского озера. Завтрак включён в стоимость.');cRows(root,[['Стоимость',s.data.rates.length?'от '+money(Math.min(...s.data.rates.map(r=>r.amount)))+' / ночь':'Цена уточняется'],['Завтрак','Включён']]);cFooter(root,'Выбрать даты',()=>openConcept('hotel_dates',{},false,s.values));return;}cHint(root,service.id==='wave'?'Доска и вводный инструктаж включены.':'Катание сезонное. Тарифы каталога относятся к лету 2026; брони доступны только на опубликованные сеансы.');root.append(node('h2','concept-section-title','Выберите формат'));
 for(const rate of s.data.rates){if(!s.data.rates.some(r=>r.id===s.values.rate_id))s.values.rate_id=rate.id;const per=rate.unit==='person'?' / чел.':rate.unit==='night'?' / ночь':'';cChoice(root,rate.title,rate.included,money(rate.amount)+per,s.values.rate_id===rate.id,()=>{s.values.rate_id=rate.id;s.values.slot='';s.values.addons=[];cSaveDraft();cRender();});}
 cFooter(root,'Выбрать дату',()=>{const selected=s.data.rates.find(r=>r.id===s.values.rate_id);s.values.guests=Math.min(selected?.max_guests||1,s.values.guests||1);openConcept(service.id==='wake'&&!/оборудован/i.test(selected?.included||'')?'addons':'time',{},false,s.values);});if(service.id==='wave'){cHint(root,'Приходите за 30 минут. Возьмите купальник или плавки и полотенце.');}root.append(actionRow('Правила и контакты','info',()=>openNative('info',{},true)));}
function cAddons(root,s){cTitle(root,'Снаряжение');cHint(root,'Выберите необходимое до поиска свободного времени.');s.values.addons=s.values.addons||[];cChoice(root,'Своя экипировка','Без проката','',!s.values.addons.length,()=>{s.values.addons=[];cRender();});for(const addon of s.data.addons)cChoice(root,addon.title,'На одного участника',money(addon.amount),s.values.addons.includes(addon.id),()=>{s.values.addons=s.values.addons.includes(addon.id)?s.values.addons.filter(id=>id!==addon.id):[...s.values.addons,addon.id];cSaveDraft();cRender();});if(!s.data.addons.length)cHint(root,'Доступный прокат на выбранное направление пока не опубликован.');cFooter(root,'Выбрать время',()=>openConcept('time',{},false,s.values));}
function cWheel(values, selected, onchange, unit) {
  const group = node('div', 'concept-drum-group');
  const wheel = node('div', 'concept-wheel');
  const suffix = node('span', '', unit);
  const label = unit === 'ч' ? 'Часы' : 'Минуты';
  suffix.setAttribute('aria-hidden', 'true');
  group.append(wheel, suffix);

  if (refinedDesign && values.length === 1) {
    wheel.classList.add('fixed-time-value');
    wheel.setAttribute('role', 'group');
    wheel.setAttribute('aria-label', label);
    wheel.append(node('div', 'selected', values[0]));
    return group;
  }

  wheel.tabIndex = 0;
  wheel.setAttribute('role', 'listbox');
  wheel.setAttribute('aria-label', label);
  const cycles = 21;
  const middle = Math.floor(cycles / 2) * values.length;
  const rowHeight = 52;
  for (let cycle = 0; cycle < cycles; cycle++) {
    for (const value of values) {
      const row = node('div', '', value);
      row.setAttribute('role', 'option');
      row.setAttribute('aria-selected', 'false');
      wheel.append(row);
    }
  }

  let selectedIndex = -1;
  let currentValue = selected;
  let moving = false;
  let timer;
  function update(notify = true) {
    const index = Math.max(0, Math.min(wheel.children.length - 1, Math.round(wheel.scrollTop / rowHeight)));
    if (index === selectedIndex) return index;
    const previous = wheel.children[selectedIndex];
    if (previous) {
      previous.classList.remove('selected');
      previous.setAttribute('aria-selected', 'false');
    }
    const row = wheel.children[index];
    row.classList.add('selected');
    row.setAttribute('aria-selected', 'true');
    selectedIndex = index;
    const value = values[index % values.length];
    if (currentValue !== value) {
      currentValue = value;
      if (notify) onchange(value);
    }
    return index;
  }
  wheel.addEventListener('scroll', () => {
    if (moving) return;
    update();
    clearTimeout(timer);
    timer = setTimeout(() => {
      const index = update(false);
      if (index >= values.length * 2 && index <= values.length * (cycles - 2)) return;
      moving = true;
      wheel.style.scrollSnapType = 'none';
      wheel.scrollTop = (middle + index % values.length) * rowHeight;
      requestAnimationFrame(() => {
        wheel.style.scrollSnapType = '';
        moving = false;
        update(false);
      });
    }, 140);
  }, { passive: true });
  wheel.addEventListener('keydown', event => {
    if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
    event.preventDefault();
    wheel.scrollBy({top: event.key === 'ArrowUp' ? -rowHeight : rowHeight, behavior: 'smooth'});
  });
  requestAnimationFrame(() => {
    if (!wheel.isConnected) return;
    wheel.scrollTop = (middle + Math.max(0, values.indexOf(selected))) * rowHeight;
    update(false);
  });
  return group;
}
function cPickCalendar(title,selected,allowed,done,loadMonth,minDate){openPicker(title,root=>{let date=selected||'';const options={available:allowed,minDate,loadMonth:loadMonth?async month=>{allowed=await loadMonth(month);return allowed;}:undefined};calendar(root,date,cParts().day,value=>date=value,options);const save=button('Выбрать дату','primary-button',()=>{if(!date||(allowed&&!allowed.has(date))){toast('Выберите доступную дату');return;}closePicker();done(date);});root.append(save);});}
function cTime(root,s){const v=s.values;const rate=s.data.rates.find(r=>r.id===v.rate_id);if(!rate){cEmpty(root,'Выберите формат','Тариф больше недоступен.');cFooter(root,'К форматам',()=>openConcept('landing',{service:v.service},true,v));return;}cTitle(root,'Дата и время');cTag(root,rate.title);const limit=rate.max_guests;const participants=cCounter(root,v,'guests','Участники',1,limit,()=>{v.slot='';cRender();}),capacityHint=refinedDesign?node('small','session-availability'):null;if(capacityHint){const label=participants.firstElementChild,copy=node('div','counter-label');copy.append(label,capacityHint);participants.prepend(copy);}const unitCount=rate.unit==='person'?v.guests:1;const slots=s.data.slots.filter(slot=>slot.rate_id===v.rate_id&&slot.remaining>=unitCount);const dates=[...new Set(slots.map(slot=>cParts(slot.starts_at).day))];if(!dates.includes(v.day))v.day=dates[0]||'';
 const monthControls=node('div','concept-month-controls');const previous=button(refinedDesign?'':'Предыдущий месяц',refinedDesign?'icon-button':'text-button',()=>changeMonth(-1)),next=button(refinedDesign?'':'Следующий месяц',refinedDesign?'icon-button':'text-button',()=>changeMonth(1));previous.setAttribute('aria-label','Предыдущий месяц');next.setAttribute('aria-label','Следующий месяц');if(refinedDesign){previous.append(icon('arrow-left'));next.append(icon('arrow-right'));}monthControls.append(previous,node('span','',displayDate((v.month||cParts().day.slice(0,7))+'-01',{month:'long',year:'numeric'})),next);root.append(monthControls);function changeMonth(delta){const [y,m]=(v.month||cParts().day.slice(0,7)).split('-').map(Number);v.month=new Date(Date.UTC(y,m-1+delta,1)).toISOString().slice(0,7);conceptStack.pop();openConcept('time',{},false,v);}
 root.append(button(v.day?displayDate(v.day,{day:'numeric',month:'long',weekday:'long'}):'Выберите дату','date-control',()=>cPickCalendar('Свободные даты',v.day,new Set(dates),date=>{v.day=date;v.month=date.slice(0,7);cSaveDraft();cRender();},async month=>{const data=await api('booking_read',{action:'availability',service:v.service,month,guests:v.guests,addons:v.addons});s.data=data;return new Set(data.slots.filter(slot=>slot.rate_id===v.rate_id&&slot.remaining>=unitCount).map(slot=>cParts(slot.starts_at).day));})));
 if(!slots.length){cEmpty(root,'Нет подходящих сеансов',refinedDesign?'Попробуйте другой месяц или измените количество участников.':'Измените месяц или количество участников. Показаны только опубликованные свободные места.');if(catalog.admin)root.append(actionRow('Настроить расписание','gear-six',()=>openConcept('inventory',{},true)));return;}
 const daily=slots.filter(slot=>cParts(slot.starts_at).day===v.day);let selected=daily.find(slot=>slot.id===v.slot)||daily[0];v.slot=selected.id;let hour=cParts(selected.starts_at).time.slice(0,2),minute=cParts(selected.starts_at).time.slice(3);const hours=[...new Set(daily.map(slot=>cParts(slot.starts_at).time.slice(0,2)))];const drums=node('div','concept-drums'),minuteHolder=node('div'),summary=node('div');function selectTime(h,m){const match=daily.find(slot=>cParts(slot.starts_at).time===h+':'+m);if(!match)return;selected=match;v.slot=match.id;cSaveDraft();summary.replaceChildren();cHint(summary,'Московское время · '+cParts(match.starts_at).time+'–'+cParts(match.ends_at).time);if(capacityHint)capacityHint.textContent=rate.unit==='person'?'Свободно: '+refinedPlaces(match.remaining):'Сеанс доступен';if(!refinedDesign)cRows(summary,[['Свободно',rate.unit==='person'?match.remaining+' места':'Сеанс доступен'],['Участников',v.guests]]);cTotal(summary,match.amount*(rate.unit==='person'?v.guests:1),'Катание');}
 function minutes(h){const values=[...new Set(daily.filter(slot=>cParts(slot.starts_at).time.startsWith(h+':')).map(slot=>cParts(slot.starts_at).time.slice(3)))];if(!values.includes(minute))minute=values[0];minuteHolder.replaceChildren(cWheel(values,minute,m=>{minute=m;selectTime(hour,minute);},'мин'));selectTime(hour,minute);}
 drums.append(cWheel(hours,hour,h=>{if(hour!==h){hour=h;minutes(h);}},'ч'),minuteHolder);root.append(drums,summary);minutes(hour);cFooter(root,'Далее · контакты',()=>openConcept('contacts',{},false,v));}
function cHotelDates(root,s){const v=s.values;let earliestDeparture;
 if (refinedDesign && v.arrival) {
   const nextDay = new Date(v.arrival + 'T12:00Z');
   if (Number.isFinite(nextDay.getTime())) {
     nextDay.setUTCDate(nextDay.getUTCDate() + 1);
     earliestDeparture = nextDay.toISOString().slice(0, 10);
   }
 }
 cTitle(root,'Даты и гости');cHint(root,'Проверим подходящий номер на весь период проживания.');const arrival=button(v.arrival?displayDate(v.arrival):'Дата заезда','date-control',()=>cPickCalendar('Дата заезда',v.arrival,null,date=>{v.arrival=date;if(v.departure&&v.departure<=date)v.departure='';cSaveDraft();cRender();}));const departure=button(v.departure?displayDate(v.departure):'Дата выезда','date-control',()=>cPickCalendar('Дата выезда',v.departure,null,date=>{if(date<=v.arrival){toast('Выезд должен быть позже заезда');return;}v.departure=date;cSaveDraft();cRender();},undefined,earliestDeparture));root.append(arrival,departure);refinedHotelRange(root,arrival,departure,v);cCounter(root,v,'guests','Взрослые',1,20);if(s.data.rules.children_enabled){v.child_count=v.children?.length||0;cCounter(root,v,'child_count','Дети',0,10,()=>{v.children=Array.from({length:v.child_count},(_,i)=>v.children?.[i]??null);cRender();});for(let i=0;i<(v.children||[]).length;i++){const ageKey='child_age_'+i,value={[ageKey]:v.children[i]??''};const field=cSelect(root,value,ageKey,`Возраст ребёнка ${i+1}`,[['','Укажите возраст'],...Array.from({length:18},(_,n)=>[n,n===0?'Меньше года':n+' лет'])]);field.addEventListener('change',()=>{v.children[i]=value[ageKey]===''?null:Number(value[ageKey]);cSaveDraft();});}}else cHint(root,'Для размещения с детьми уточните действующие условия отеля в контактах.');cFooter(root,'Показать свободные номера',()=>{if(!v.arrival||!v.departure){toast('Выберите заезд и выезд');return;}openConcept('rooms',{},false,v);});}
function cRooms(root,s){const v=s.values;cTitle(root,'Свободные номера',displayDate(v.arrival)+' – '+displayDate(v.departure)+' · '+s.data.nights+' ночи');if(!s.data.rooms.length){cEmpty(root,'Нет подходящих номеров','На весь выбранный период подходящего размещения нет. Можно изменить даты или гостей.','bed');cFooter(root,'Изменить даты',conceptBack);return;}const grouped=new Map();for(const room of s.data.rooms){if(!grouped.has(room.rate_id))grouped.set(room.rate_id,[]);grouped.get(room.rate_id).push(room);}for(const rooms of grouped.values()){const room=rooms[0];const box=node('article','concept-room');box.append(node('h2','',room.title));cHint(box,room.included);cHint(box,`Подходит для ${v.guests+(v.children?.length||0)} гостей · доступно ${rooms.length}`);cTotal(box,room.amount,'За весь период');box.append(button('Выбрать номер','primary-button',()=>{v.room=room.id;v.category=room.rate_id;openConcept('contacts',{},false,v);}));root.append(box);}cHint(root,refinedDesign?'В карточках указана стоимость за весь выбранный период.':'Фотографии интерьеров доступны на странице отеля; они не привязаны к категории без проверки.');}
function cContacts(root,s){const v=s.values;cTitle(root,'Ваши контакты');cHint(root,'Для брони и уведомлений о посещении.');cField(root,v,'name','Имя');cField(root,v,'phone','Телефон','tel');cFooter(root,'Проверить бронь',()=>openConcept('review',{},false,v));}
function cArrival(root,s){const v=s.values;cTitle(root,'Когда вас ждать?');const now=cParts(Date.now()/1000+3600);if(!v.arrival)v.arrival=now.day+'T'+now.time;cField(root,v,'arrival','Приход по московскому времени','datetime-local');cCounter(root,v,'guests','Гостей',1,200,undefined,true);cField(root,v,'name','Имя');cField(root,v,'phone','Телефон','tel');cNotice(root,'Стол назначат при посадке','Покажите оплаченный QR официанту. Он выберет стол и примет ваш предзаказ.');cFooter(root,'Проверить предзаказ',()=>{v.items=[...cart.values()].map(line=>({...line}));openConcept('review',{},false,v);});}
function cQuoteRows(root,quote){if(quote.service==='hotel')cRows(root,[['Проживание',displayDate(quote.data.arrival)+' – '+displayDate(quote.data.departure)],['Номер',quote.data.title],['Гости',quote.guests],['Завтрак','Включён']]);else cRows(root,[...(!refinedDesign||conceptState?.screen!=='order'?[['Направление',conceptLabels[quote.service]]]:[]),['Дата и время',cStamp(quote.starts_at)],['Гости',quote.guests],...(quote.kind==='booking'?[['Формат',quote.data.title]]:[])]);if(quote.data.items)for(const line of quote.data.items)cRows(root,[[line.name+(line.option?' · '+line.option:''),line.quantity+' × '+money(line.amount)]]);for(const addon of quote.addons||[])cRows(root,[[addon.title,addon.quantity+' × '+money(addon.amount)]]);}
function cReview(root,s){const q=s.data,v=s.values;cTitle(root,q.kind==='preorder'?'Проверка предзаказа':'Проверка брони');cQuoteRows(root,q);cRows(root,[['Имя',q.name],['Телефон',q.phone]]);cTotal(root,q.amount,'К оплате');if(!q.payments){cNotice(root,'Оплата пока недоступна','Оформление откроется после подключения платёжного сервиса. Данные не отправляются менеджеру.');return;}const pay=cFooter(root,'Оплатить · '+money(q.amount),()=>{v.expected_amount=q.amount;cSubmit('checkout',v,result=>cOpenInvoice(result.order,result.invoice_url),pay);});}
function cClearPaidCart(order){
  if(order.status!=='paid'||order.service!=='restaurant')return;
  try{
    const key='sunpark:v2:pendingCart:'+catalog.user.id;
    const pending=JSON.parse(localStorage.getItem(key)||'null');
    if(pending?.order!==order.id||!Array.isArray(pending.lines)){
      confirmedRestaurantOrders.delete(order.id);
      return;
    }
    if(!catalog.groups){
      confirmedRestaurantOrders.set(order.id,order);
      // A paid order can be opened before the menu has restored the local cart.
      loadMenu().catch(()=>{});
      return;
    }
    confirmedRestaurantOrders.delete(order.id);
    const before=new Map(cart);
    for(const used of pending.lines){
      if(!used||!Number.isInteger(used.quantity)||used.quantity<1)continue;
      const id=cartKey(used.itemId,used.optionId),line=cart.get(id);
      if(!line)continue;
      const quantity=line.quantity-used.quantity;
      if(quantity>0)cart.set(id,{...line,quantity});else cart.delete(id);
    }
    if(!saveCart()){
      cart.clear();
      for(const [id,line] of before)cart.set(id,line);
      return;
    }
    localStorage.removeItem(key);
    renderCart();
  }catch(_){}
}
function cOpenInvoice(order,url){if(conceptState?.screen==='review'&&conceptState.values.service==='restaurant'){try{localStorage.setItem('sunpark:v2:pendingCart:'+catalog.user.id,JSON.stringify({order,lines:[...cart.values()]}));}catch(_){}}if(tg?.openInvoice){try{tg.openInvoice(url,()=>openConcept('payment',{order},true));return openConcept('payment',{order},true);}catch(_){}}openConcept('payment',{order,invoice:url},true);}
function cPayment(root,s){const order=s.data.order;cTitle(root,'Проверяем оплату');if(order.status==='paid'){conceptStack=[];openConcept('order',{order:order.id},true);return;}if(['expired','payment_error'].includes(order.status)){cEmpty(root,'Оплата не завершена','Деньги не подтверждены. Перед повторной оплатой нужно проверить доступность.','credit-card');cFooter(root,'Мои планы',()=>openConcept('plans',{},true));return;}if(order.status==='payment_review'){cEmpty(root,'Платёж проверяется','Платёж получен, но запись требует проверки. Не оплачивайте повторно.','clock');cFooter(root,'Проверить статус',()=>openConcept('payment',{order:order.id},true));return;}cHint(root,refinedDesign?'Проверяем платёж. Статус обновится автоматически — повторно платить не нужно.':'Пожалуйста, дождитесь проверенного результата. Повторно платить не нужно.');cRows(root,[['Сумма',money(order.amount)],['Заказ',order.id.slice(0,8).toUpperCase()]]);if(s.args.invoice)root.append(button('Открыть счёт','secondary-button',()=>{try{tg?.openTelegramLink?.(s.args.invoice);}catch(_){}}));cFooter(root,'Открыть мои планы',()=>openConcept('plans',{},true));const id=order.id,seq=conceptSequence;conceptPoll=setTimeout(async()=>{if(seq!==conceptSequence||authExpired||document.hidden||appView!=='concept')return;try{const data=await api('booking_read',{action:'order',order:id});if(seq!==conceptSequence)return;conceptState.data=data;cRender();}catch(error){if(error.status===401)renderSessionRecovery(root,error);else cHint(root,error.message);}},3000);}
function cPlans(root,s){cTitle(root,'Мои планы');const tabs=node('div','group-tabs');for(const [key,label] of [['future','Предстоящие'],['past','История']]){const b=button(label,'',()=>{s.args.tab=key;cRender();revealContent($('concept-content'));});b.setAttribute('aria-pressed',String((s.args.tab||'future')===key));tabs.append(b);}root.append(tabs);const now=Date.now()/1000;const rows=s.data.orders.filter(order=>{const done=order.assignment&&!order.assignment.active;const past=done||(order.service==='restaurant'?cParts(order.starts_at).day<cParts().day:order.ends_at<now);return s.args.tab==='past'?past:!past;});if(!rows.length){cEmpty(root,s.args.tab==='past'?'История пока пуста':'Пока нет планов','Оформленные брони и оплаченные предзаказы появятся здесь.');cFooter(root,'Выбрать отдых',()=>{conceptState=null;setView('home');});return;}for(const order of rows)cOrderCard(root,order);}
function cOrder(root,s){const order=s.data.order;cClearPaidCart(order);cTitle(root,conceptLabels[order.service]||'Бронь','№'+order.id.slice(0,8).toUpperCase());cTag(root,conceptStatus[order.status]||order.status,order.status==='paid');cQuoteRows(root,order);cRows(root,[['Контакт',order.name],...(order.phone?[['Телефон',order.phone]]:[])]);cTotal(root,order.amount,order.status==='paid'?'Оплачено':'Сумма');if(order.status==='paid'&&order.service==='wave')cHint(root,'Приходите за 30 минут. Возьмите купальник или плавки и полотенце.');if(order.assignment){cRows(root,[['Стол',order.assignment.table_name],['Официант',order.assignment.waiter_name],['Посадка',order.assignment.active?'За столом':'Обслуживание завершено']]);if(catalog.admin||catalog.booking_features?.role==='manager')root.append(actionRow('Передать стол','users-three',()=>openConcept('edit',{kind:'transfer_table',values:{order:order.id,previous_waiter:order.assignment.waiter_id}},false)));}if(order.assignment?.active&&(order.assignment.waiter_id===catalog.user.id||catalog.admin||catalog.booking_features?.role==='manager')){const finish=cFooter(root,'Завершить обслуживание',()=>confirmAction('Завершить обслуживание?','Стол станет свободен. Оплаченный предзаказ останется в истории.','Завершить',()=>cSubmit('complete_table',{order:order.id},()=>openConcept('staff_tables',{},true),finish)));}if(order.qr)cFooter(root,'Показать QR официанту',()=>openConcept('qr',{order:order.id}));if(order.status==='paid'&&order.kind==='booking'&&order.starts_at>Date.now()/1000)root.append(actionRow(order.service==='hotel'?'Изменить даты':'Перенести бронь','calendar-blank',()=>{if(!s.data.rules.transfers_enabled){toast('Условия переноса ещё не опубликованы. Текущая бронь сохраняется.');return;}openConcept('transfer',{order:order.id});}));if(order.service==='restaurant'&&order.status==='paid')root.append(actionRow('Вопрос ресторану','chat-circle',()=>openNative('inquiry',{},true)));if(order.invoice_url)cFooter(root,'Продолжить оплату',()=>cOpenInvoice(order.id,order.invoice_url));}
function cQR(root,s){const order=s.data.order;cTitle(root,'Покажите QR официанту');if(!order.qr){cHint(root,order.assignment?'Предзаказ уже принят. Данные стола находятся в его карточке.':'Действующий QR доступен после проверенной оплаты.');return;}const qr=window.qrcode(0,'M');qr.addData(order.qr);qr.make();const frame=node('div','concept-qr'),image=node('img');image.src=qr.createDataURL(6,24);image.alt='QR оплаченного предзаказа';frame.append(image);root.append(frame,node('p','concept-code',order.id.slice(0,8).toUpperCase()));cHint(root,'Официант выберет стол при посадке и примет предзаказ на себя.');}
function cTransfer(root,s){const order=s.data.order;cTitle(root,order.service==='hotel'?'Изменить даты':'Перенести сеанс');cRows(root,[['Сейчас',cStamp(order.starts_at)],['Формат',order.data.title]]);cHint(root,'Прежняя бронь сохраняется до успешного изменения. Доступны варианты без изменения оплаченной суммы.');const v=s.args.values||(s.args.values={order:order.id,expected_start:order.starts_at,guests:order.data.adults||order.guests,children:order.data.children||[]});
 if(order.service==='hotel'){cField(root,v,'arrival','Новый заезд','date');cField(root,v,'departure','Новый выезд','date');const check=cFooter(root,'Проверить новый период',async()=>{const restore=buttonLoading(check,'Проверяем доступность…');try{const result=await api('booking_read',{action:'availability',service:'hotel',...v});const rooms=result.rooms.filter(room=>room.rate_id===order.data.rate_id&&room.amount===order.amount);if(!rooms.length){toast('На эти даты нет подходящего номера с той же суммой');return;}v.room=rooms[0].id;const review=node('section');cRows(review,[['Будет',displayDate(v.arrival)+' – '+displayDate(v.departure)],['Стоимость',money(order.amount)]]);const save=cFooter(review,'Сохранить перенос',()=>cSubmit('transfer',v,result=>openConcept('order',{order:result.order.id},true),save));root.append(review);check.hidden=true;}catch(error){cReport(error);}finally{restore();}});return;}
 const field=cField(root,v,'date','Новая дата','date');field.min=cParts().day;const check=cFooter(root,'Показать свободное время',async()=>{const restore=buttonLoading(check,'Проверяем доступность…');try{const result=await api('booking_read',{action:'availability',service:order.service,month:String(v.date||'').slice(0,7),guests:order.guests,addons:(order.addons||[]).map(addon=>addon.id)});const slots=result.slots.filter(slot=>slot.rate_id===order.data.rate_id&&slot.remaining>=order.units&&cParts(slot.starts_at).day===v.date&&slot.id!==order.slot_id);if(!slots.length){toast('На этот день нет подходящих сеансов');return;}let selected='';const options=node('section');for(const slot of slots){const b=cChoice(options,cParts(slot.starts_at).time,slot.title,money(order.amount),false,()=>{selected=slot.id;v.slot=selected;for(const child of options.querySelectorAll('.concept-choice'))child.setAttribute('aria-pressed',String(child===b));save.disabled=false;});}const save=cFooter(options,'Сохранить перенос',()=>cSubmit('transfer',v,result=>openConcept('order',{order:result.order.id},true),save));save.disabled=true;root.append(options);check.hidden=true;}catch(error){cReport(error);}finally{restore();}});}
function cStaff(root,s){cTitle(root,'Мои столы');if(!s.data.orders.length)cEmpty(root,'Пока нет столов','Отсканируйте оплаченный QR гостя и выберите стол при посадке.','fork-knife');for(const order of s.data.orders)cOrderCard(root,order);cFooter(root,'Сканировать QR',()=>openConcept('scan',{},false));}
function cScanner(root,s){cTitle(root,'Сканировать QR');cHint(root,'Проверьте предзаказ, затем выберите стол при посадке.');const launch=button('Открыть сканер','primary-button',()=>{if(typeof tg?.showScanQrPopup==='function'&&tg?.isVersionAtLeast?.('6.4')){try{tg.showScanQrPopup({text:'QR оплаченного предзаказа SunPark'},text=>{if(text){openConcept('scan_result',{token:text});return true;}return false;});}catch(_){toast('Камера недоступна. Используйте код предзаказа.');}}else toast('Сканер недоступен в этом клиенте. Введите код предзаказа.');});root.append(launch);const value={code:''};cField(root,value,'code','Код из карточки гостя');cFooter(root,'Найти по коду',()=>openConcept('scan_result',{code:value.code}));}
function cScanned(root,s){const order=s.data.order;cTitle(root,'Выберите стол');cRows(root,[['Предзаказ',order.id.slice(0,8).toUpperCase()],['Гость',order.name],['Гости',order.guests],['Оплачено',money(order.amount)]]);if(order.assignment){cNotice(root,order.assignment.waiter_id===catalog.user.id?'Этот стол уже ваш':'Стол уже принят',`Стол ${order.assignment.table_name} · ${order.assignment.waiter_name}. Повторное сканирование не меняет ответственного.`);cFooter(root,'Мои столы',()=>openConcept('staff_tables',{},true));return;}const tables=s.data.tables;if(!tables.length){cEmpty(root,'Нет свободных столов','Повторите проверку, когда освободится подходящий стол.');return;}const grid=node('div','concept-tables');let selected='';const assign=button('Выберите стол','primary-button',async()=>{if(!selected)return;busy=true;const restore=buttonLoading(assign,'Назначаем стол…');try{const result=await api('booking_write',{action:'assign_table',token:s.data.token,table:selected});conceptStack=[];openConcept('order',{order:result.order.id},true);}catch(error){cReport(error);}finally{busy=false;restore();}});assign.disabled=true;for(const table of tables){const b=button('','concept-table',()=>{selected=table.id;for(const child of grid.children)child.classList.toggle('selected',child===b);assign.textContent='Посадить за стол '+table.name;assign.disabled=false;});b.disabled=table.seats<order.guests;b.append(node('strong','',table.name),node('small','',table.seats+' места'+(table.zone?' · '+table.zone:'')));grid.append(b);}root.append(grid,assign);}
function cCalendarView(root,s){const preorders=s.screen==='preorders';cTitle(root,preorders?'Предзаказы ресторана':'Календарь занятости');const values={date:s.args.date||cParts().day,service:s.args.service||'wave'};const date=cField(root,values,'date','Дата','date');date.addEventListener('change',()=>openConcept(s.screen,{...s.args,date:values.date},true));if(!preorders){const select=cSelect(root,values,'service','Направление',[['wave','Волна'],['wake','Вейк'],['hotel','Отель']]);select.addEventListener('change',()=>openConcept('calendar',{...values},true));}if(s.data.slots){for(const slot of s.data.slots){const b=button('','concept-calendar-slot',()=>openConcept('edit',{kind:'save_slot',values:{...slot,start:cParts(slot.starts_at).day+'T'+cParts(slot.starts_at).time}},false));b.append(node('strong','',cParts(slot.starts_at).time+' · '+slot.title),node('span','',slot.occupied+' / '+slot.capacity+' занято'),node('small','',slot.active?'Открыт для записи':'Закрыт'));root.append(b);}if(!s.data.slots.length)cEmpty(root,'Нет опубликованных сеансов','Добавьте расписание и вместимость; занятые ресурсы не будут доступны гостям.');}else{for(const order of s.data.orders||[])cOrderCard(root,order);if(!s.data.orders?.length)cEmpty(root,'На этот день записей нет','Брони и оплаченные предзаказы появятся здесь после оформления.');}if(!preorders)cFooter(root,'Управлять расписанием',()=>openConcept('inventory',{tab:'slots'},true));}
const cTabs=[['rates','Тарифы'],['slots','Расписание'],['resources','Ресурсы и номера'],['addons','Снаряжение'],['menu','Стоп-лист меню'],['tables','Столы'],['staff','Сотрудники'],['rules','Правила']];
function cInventory(root,s){cTitle(root,'Услуги и ресурсы');const tabs=node('div','category-rail');const tab=s.args.tab||'rates';for(const [key,title] of cTabs){const b=button(title,'category-chip',()=>{s.args.tab=key;cRender();revealContent($('concept-content'));});b.setAttribute('aria-pressed',String(tab===key));tabs.append(b);}root.append(tabs);const defs={rates:['save_rate','Тариф'],resources:['save_resource','Ресурс'],tables:['save_table','Стол'],staff:['save_staff','Сотрудник'],addons:['save_addon','Снаряжение'],slots:['save_slot','Сеанс']};if(tab==='rules'){cRows(root,[['Оплата',s.data.payments?'Подключена':'Не подключена'],['Удержание',s.data.rules.hold_seconds+' сек.'],['Перенос',s.data.rules.transfers_enabled?'Разрешён по настроенным условиям':'Пока не опубликован'],['Дети в отеле',s.data.rules.children_enabled?'Правило настроено':'Правило не опубликовано']]);cHint(root,'Настройки применяются к новым оформлениям. Секрет платёжного сервиса задаётся в Cloudflare, не в гостевой форме.');cFooter(root,'Изменить правила',()=>openConcept('edit',{kind:'save_rules',values:{...s.data.rules}},false));return;}if(tab==='menu'){for(const item of s.data.menu_items||[]){const row=node('div','concept-menu-stock');const v={available:item.available};row.append(node('strong','',item.name),node('small','',item.category+' · '+item.price));const input=cCheck(row,v,'available',item.available?'Доступно':'В стоп-листе');input.addEventListener('change',()=>cSubmit('menu_status',{item_id:item.id,available:input.checked},()=>{item.available=input.checked;setDishAvailability(item.id,input.checked);cRender();},input));root.append(row);}return;}const [kind,label]=defs[tab];if(tab!=='slots'){for(const item of s.data[tab]||[]){const title=item.title||item.name;const detail=item.amount!==undefined?money(item.amount)+(item.unit==='person'?' / человек':item.unit==='night'?' / ночь':''):item.role||item.zone||item.kind||'';root.append(actionRow(title,tab==='resources'?'bed':tab==='tables'?'fork-knife':'gear-six',()=>openConcept('edit',{kind,values:{...item}},false)));if(detail)cHint(root,detail);}if(!s.data[tab]?.length)cHint(root,'Пока нет записей. Добавьте реальные данные комплекса.');}else cHint(root,'В календаре видны существующие сеансы. Новый сеанс проверяется на пересечение ресурсов.');cFooter(root,'Добавить: '+label.toLocaleLowerCase('ru'),()=>openConcept('edit',{kind,values:{}},false));if(tab==='slots'){for(const block of s.data.blocks||[]){const box=node('section','concept-menu-stock');box.append(node('strong','',block.resource_name),node('p','',cStamp(block.starts_at)+' – '+cStamp(block.ends_at)),node('small','',block.reason));const remove=button('Открыть интервал','text-button',()=>confirmAction('Открыть интервал?',block.resource_name+' · '+cStamp(block.starts_at),'Открыть',()=>cSubmit('unblock',{id:block.id},()=>openConcept('inventory',{tab:'slots'},true),remove)));box.append(remove);root.append(box);}}if(tab==='slots')root.append(actionRow('Открыть календарь','calendar-blank',()=>openConcept('calendar',{},true)),actionRow('Закрыть интервал','lock-key',()=>openConcept('edit',{kind:'block',values:{}},false)));}
function cEdit(root,s){const kind=s.args.kind,v=s.args.values||{};s.args.values=v;const data=s.data;const titles={save_rate:'Тариф',save_resource:'Ресурс или номер',save_table:'Стол ресторана',save_staff:'Сотрудник',save_addon:'Снаряжение',save_slot:'Сеанс',block:'Закрыть интервал',save_rules:'Правила услуг',transfer_table:'Передать стол'};cTitle(root,titles[kind]||'Настройки');
 if(['save_rate','save_resource','save_addon'].includes(kind))cSelect(root,v,'service','Направление',[['wave','Волна'],['wake','Вейк'],['hotel','Отель']].filter(([id])=>kind!=='save_addon'||id!=='hotel'));
 if(kind==='save_rate'){cField(root,v,'title','Название');v.price=v.price??(v.amount?String(v.amount/100):'');cField(root,v,'price','Цена в рублях','number');cSelect(root,v,'unit','Единица цены',[['person','За человека'],['session','За сеанс'],['night','За ночь']]);v.duration=v.duration||30;v.max_guests=v.max_guests||1;cField(root,v,'duration','Длительность, минут','number');cField(root,v,'max_guests','Максимум гостей в одной брони','number');cField(root,v,'included','Что включено','text',true);}
 if(kind==='save_resource'){cField(root,v,'name','Название или номер');cSelect(root,v,'kind','Тип',[['installation','Установка'],['room','Номер отеля'],['trainer','Тренер / связанный ресурс']]);cSelect(root,v,'rate_id','Категория номера',[['','Не требуется'],...data.rates.filter(r=>r.service==='hotel').map(r=>[r.id,r.title])]);v.capacity=v.capacity||1;cField(root,v,'capacity','Количество мест','number');}
 if(kind==='save_table'){cField(root,v,'name','Номер стола');v.seats=v.seats||4;cField(root,v,'seats','Количество мест','number');cField(root,v,'zone','Зона','text',true);}
 if(kind==='save_staff'){cField(root,v,'user_id','Telegram ID сотрудника','number');cField(root,v,'name','Имя');cSelect(root,v,'role','Роль',[['waiter','Официант'],['manager','Управляющий']]);cHint(root,'ID должен принадлежать сотруднику. Общий доступ Mini App пока остаётся закрытым для гостей.');}
 if(kind==='save_addon'){cField(root,v,'title','Название');v.price=v.price??(v.amount?String(v.amount/100):'');cField(root,v,'price','Цена в рублях','number');v.capacity=v.capacity??0;cField(root,v,'capacity','Доступных комплектов','number');}
 if(kind==='save_slot'){cSelect(root,v,'rate_id','Тариф',data.rates.filter(r=>r.service!=='hotel').map(r=>[r.id,r.title]));cSelect(root,v,'resource_id','Основной ресурс',data.resources.filter(r=>r.kind==='installation').map(r=>[r.id,r.name]));cField(root,v,'start','Начало по Москве','datetime-local');v.capacity=v.capacity||1;cField(root,v,'capacity','Мест или броней в сеансе','number');v.resources=Array.isArray(v.resources)?v.resources:typeof v.resources==='string'?JSON.parse(v.resources):[];for(const resource of data.resources.filter(r=>r.kind==='trainer')){const selected={checked:v.resources.includes(resource.id)};const input=cCheck(root,selected,'checked',resource.name);input.addEventListener('change',()=>{v.resources=input.checked?[...new Set([...v.resources,resource.id])]:v.resources.filter(id=>id!==resource.id);});}cHint(root,'Индивидуальный сеанс или аренда — одна бронь. Для группы укажите количество мест. Связанные ресурсы тоже проверяются на пересечения.');}
 if(kind==='block'){cSelect(root,v,'resource_id','Ресурс',data.resources.map(r=>[r.id,r.name]));cField(root,v,'start','Начало по Москве','datetime-local');cField(root,v,'end','Окончание по Москве','datetime-local');cSelect(root,v,'reason','Причина',[['Обслуживание','Обслуживание'],['Техническая недоступность','Техническая недоступность'],['Другой канал','Запись из другого канала']]);}
 if(kind==='save_rules'){cField(root,v,'hold_seconds','Удержание мест, секунд','number');cCheck(root,v,'transfers_enabled','Разрешить перенос по настроенным условиям');cCheck(root,v,'children_enabled','Настроено размещение детей');v.child_price=String((v.child_night_amount||0)/100);cField(root,v,'child_price','Доплата за ребёнка / ночь, ₽','number');cField(root,v,'restaurant_lead_minutes','Минимум минут до прихода','number');cHint(root,'Условия нужно согласовать с комплексом до открытия гостям. Эти поля не публикуют выдуманные часы заезда или стоимость переноса.');}
 if(kind==='transfer_table'){cSelect(root,v,'waiter_id','Новый официант',data.staff.filter(person=>person.active).map(person=>[person.user_id,person.name]));cHint(root,'Предзаказ и стол перейдут выбранному сотруднику. Передача будет сохранена в истории.');}
 if(['save_rate','save_resource','save_table','save_staff','save_addon','save_slot'].includes(kind)){if(v.active===undefined)v.active=true;cCheck(root,v,'active','Активно');}
 if(v.id){for(const key of kind==='save_resource'?['service','kind']:kind==='save_rate'?['service']:[]){const input=root.querySelector('[name="'+key+'"]')||root.querySelector('#concept-'+key);if(input)input.disabled=true;}}const save=cFooter(root,'Сохранить',()=>{const values={...v};if('price'in values){values.amount=Math.round(Number(values.price)*100);delete values.price;}if(kind==='save_rules'){values.child_night_amount=Math.round(Number(values.child_price)*100);delete values.child_price;}if(kind==='transfer_table')values.waiter_id=Number(values.waiter_id);cSubmit(kind,values,()=>{toast('Сохранено');conceptBack();if(conceptState?.screen==='inventory')openConcept('inventory',{tab:conceptState.args.tab},true);},save);});}

document.addEventListener('visibilitychange',async()=>{if(document.hidden||authExpired||appView!=='concept'||conceptState?.screen!=='payment')return;const seq=conceptSequence;try{const result=await api('booking_read',{action:'order',order:conceptState.args.order});if(seq!==conceptSequence)return;conceptState.data=result;cRender();}catch(error){if(error.status===401)renderSessionRecovery($('concept-content'),error);}});
