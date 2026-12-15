"""Opt-in SunPark interface refresh; the primary app keeps its existing style."""
import base64
import hashlib
import json
import re

from event_poster_assets import EVENT_POSTER_FILES
from restaurant_hall_assets import MAIN_HALL_PHOTOS, MAIN_HALL_VARIANTS
from dish_preview_assets import DISH_CSS, dish_preview_assets
from dish_topping_assets import TOPPING_CSS, topping_preview_assets

from mini_app_assets import (
    APP_CSS, APP_HTML, APP_ICONS, APP_JS, APP_LEGACY_FONT_CSS_LENGTH,
    APP_REDESIGN_CSS, APP_REDESIGN_LEAF_B64, APP_REDESIGN_FONT_B64, APP_EARLY_BOOTSTRAP,
)


def asset_version(body):
    return hashlib.sha256(body.encode() if isinstance(body, str) else body).hexdigest()[:16]


# Scoped to the opt-in guest experience; the manager layout and legacy app are unchanged.
GUEST_CHAT_STYLE = """
body:has(#chat-view[data-chat-scope=guest]:not([hidden])) {
  --nav-clearance: 0px;
}
body:has(#chat-view[data-chat-scope=guest]:not([hidden])) :is(#app-nav,#cart-launcher) { display:none; }
body.chat-open:has(#chat-view[data-chat-scope=guest]:not([hidden])) #app-scroll { height:var(--viewport-height); bottom:auto; padding-bottom:0; }
body.chat-open:has(#chat-view[data-chat-scope=guest]:not([hidden])) #app-shell {
  height:100%; padding-top:var(--safe-top); padding-inline:max(14px,var(--safe-left)) max(14px,var(--safe-right));
}
#chat-view[data-chat-scope=guest] {
  --guest-own: #e4efdf;
  height:100%; padding:0 0 max(8px,var(--safe-bottom));
}
:root[data-theme=dark] #chat-view[data-chat-scope=guest] { --guest-own:#2d3829; }
@media (prefers-color-scheme:dark) {
  :root:not([data-theme]) #chat-view[data-chat-scope=guest] { --guest-own:#2d3829; }
}
body.chat-typing #chat-view[data-chat-scope=guest] { padding-bottom:5px; }
[data-chat-scope=guest] .chat-heading {
  gap:9px; min-height:59px; padding:7px 0; margin:0; border-bottom:1px solid var(--line);
}
[data-chat-scope=guest]:has(#chat-details:not([hidden])) .chat-heading { padding-right:52px; }
[data-chat-scope=guest] .chat-heading h2 {
  display:block; font-size:17px; overflow:hidden; white-space:nowrap; text-overflow:ellipsis;
}
[data-chat-scope=guest] .guest-chat-avatar {
  display:grid; place-items:center; width:36px; height:36px; border-radius:50%;
  flex:none; background:var(--guest-own); color:var(--green); font-weight:700; font-size:15px;
}
[data-chat-scope=guest] #chat-subtitle { display:none; }
[data-chat-scope=guest] #chat-state { margin:2px 0 0; color:var(--muted); font-size:12px; }
[data-chat-scope=guest] #chat-state[hidden] { display:none; }
[data-chat-scope=guest] #chat-details {
  position:absolute; z-index:3; top:7px; right:0; width:44px;
  max-height:none; overflow:visible; border:0; padding:0; background:none;
}
[data-chat-scope=guest] #chat-summary {
  position:relative; width:44px; height:44px; min-height:44px; border-radius:13px;
  justify-content:center; padding:0; background:var(--surface-alt);
}
[data-chat-scope=guest] #chat-summary>.icon { margin:0; flex:0 0 20px; width:20px; height:20px; color:var(--ink); transform:none; }
[data-chat-scope=guest] #chat-summary .summary-label {
  position:absolute; width:1px; height:1px; padding:0; overflow:hidden; clip-path:inset(50%); white-space:nowrap;
}
[data-chat-scope=guest] #chat-details-body {
  position:absolute; right:0; top:50px; width:min(280px,calc(100vw - 42px));
  max-height:min(190px,42vh); padding:12px 14px; overflow:auto; overscroll-behavior:contain;
  border:1px solid var(--line); border-radius:16px; background:var(--surface);
  box-shadow:0 10px 24px #0004;
}
[data-chat-scope=guest] #chat-details-body>strong { display:block; margin-bottom:5px; color:var(--ink); }
[data-chat-scope=guest] .chat-bubble { max-width:min(86%,34rem); border-radius:17px 17px 17px 5px; padding:9px 12px; }
[data-chat-scope=guest] .chat-bubble.mine { background:var(--guest-own); border-radius:17px 17px 5px 17px; }
[data-chat-scope=guest] .message-time { float:none; margin:3px 0 0; font-size:11px; }
[data-chat-scope=guest] .chat-date {
  display:table; margin:0 auto 12px; padding:3px 10px; background:var(--surface-alt);
  border-radius:100px; font-size:11px;
}
[data-chat-scope=guest] .chat-date::before,[data-chat-scope=guest] .chat-date::after { display:none; }
[data-chat-scope=guest] .chat-form { padding-top:9px; }
[data-chat-scope=guest] .chat-compose { position:relative; gap:7px; }
[data-chat-scope=guest] .chat-compose #attach-button { position:absolute; left:0; bottom:0; min-height:44px; height:44px; }
[data-chat-scope=guest] .chat-compose #chat-input {
  min-height:44px; padding:10px 13px 10px 44px; border-radius:22px; background:var(--surface-alt);
  border:1px solid transparent; font-size:16px; line-height:22px;
}
[data-chat-scope=guest] .chat-compose #chat-send { min-height:44px; height:44px; }
.guest-chat-list .request-row { padding-block:14px; gap:5px; }
.guest-chat-list .request-row .request-row-top { align-items:baseline; }
.guest-chat-list .request-row .request-meta { color:var(--muted); font-size:12px; }
.guest-chat-list .request-row .status-chip { flex:none; max-width:49%; }
.guest-chat-list .request-row .status-chip[data-state=closed]::before { background:currentColor; opacity:.5; }
.guest-chat-list .request-preview { font-size:14px; }
"""

def guest_chat_preview_assets(script):
    patches = (
        ("const staff=s.args.scope==='staff';heading(root,staff?'Заявки гостей':'Сообщения'",
         "const staff=s.args.scope==='staff';root.classList.toggle('guest-chat-list',!staff);heading(root,staff?'Заявки гостей':'Сообщения'"),
        ("||'Гость'):`${label} №${t.number}`),node('span','status-chip',staff?statusLabel(t.status):guestTicketStatus(t)));b.append(top);",
         "||'Гость'):(t.request_type==='inquiry'?'Вопрос ресторану':label)),node('span','status-chip',staff?statusLabel(t.status):guestTicketStatus(t)));top.lastElementChild.dataset.state=t.status;b.append(top);"),
        ("staff?`${label} №${t.number}`:'',t.details.date,t.details.time",
         "staff?`${label} №${t.number}`:'',staff?t.details.date:(t.details.date?requestDate(t.details.date):''),t.details.time"),
        ("if(details)b.append(node('span','request-meta',details));",
         "if(details&&staff)b.append(node('span','request-meta',details));"),
        ("last.append(count);}b.append(last);root.append(b);",
         "last.append(count);}b.append(last);if(details&&!staff)b.append(node('span','request-meta',details));root.append(b);"),
        ("  if(nativeChatKey===key)return;",
         """  const view=$('chat-view'), heading=view.querySelector('.chat-heading'), name=$('chat-title').parentElement, state=$('chat-state');
  view.dataset.chatScope=scope;
  if(scope==='guest'){
    name.append(state);
    if(!view.querySelector('.guest-chat-avatar')){
      const avatar=node('span','guest-chat-avatar','S');avatar.setAttribute('aria-hidden','true');name.before(avatar);
    }
  }else{
    heading.after(state);
    view.querySelector('.guest-chat-avatar')?.remove();
  }
  if(nativeChatKey===key)return;
  const avatar=view.querySelector('.guest-chat-avatar');if(avatar)avatar.textContent='S';"""),
        ("      summary.append(node('span','summary-label','Детали заявки'),icon('caret-right'));",
         """      summary.append(node('span','summary-label','Детали заявки'),icon(scope==='guest'?'calendar-blank':'caret-right'));
      if(scope==='guest'){
        const avatar=$('chat-view').querySelector('.guest-chat-avatar');
        if(avatar)avatar.textContent=(Array.from(ticket.manager_name?.trim()||'S')[0]||'S').toLocaleUpperCase('ru-RU');
      }"""),
        ("$('chat-details-body').replaceChildren();for(const [field,value]",
         """$('chat-details-body').replaceChildren();if(scope==='guest')$('chat-details-body').append(node('strong','','Детали заявки'));for(const [field,value]"""),
        ("$('chat-back').addEventListener('click',()=>openInbox(chatScope));",
         """$('chat-back').addEventListener('click',()=>openInbox(chatScope));
  document.addEventListener('click',event=>{
    const details=$('chat-details');
    if(appView==='chat'&&chatScope==='guest'&&details.open&&!details.contains(event.target))details.open=false;
  });
  document.addEventListener('keydown',event=>{
    const details=$('chat-details');
    if(event.key==='Escape'&&appView==='chat'&&chatScope==='guest'&&details.open){
      event.preventDefault();details.open=false;$('chat-summary').focus();
    }
  });
  $('chat-input').addEventListener('focus',()=>{if(chatScope==='guest')$('chat-details').open=false;});"""),
    )
    for before, after in patches:
        if script.count(before) != 1:
            raise ValueError(f'Guest chat patch anchor changed: {before[:80]}')
        script = script.replace(before, after, 1)
    return script

TELEGRAM_CHAT_STYLE = """
[data-chat-scope=guest] .chat-transcript .chat-bubble {
  --msg-meta-width:43px; position:relative; min-width:0; margin-bottom:5px;
  padding:6px 10px 7px; line-height:1.42; background:var(--soft);
}
[data-chat-scope=guest] .chat-transcript .chat-bubble.mine { --msg-meta-width:57px; background:var(--guest-own); }
[data-chat-scope=guest] .chat-transcript .chat-bubble.is-continued { border-radius:17px; margin-bottom:2px; }
[data-chat-scope=guest] .chat-transcript .chat-bubble:last-child { margin-bottom:0; }
[data-chat-scope=guest] .chat-transcript .chat-bubble.has-meta:not(.has-document) .message-text::after {
  content:''; display:inline-block; width:var(--msg-meta-width); height:1px;
}
[data-chat-scope=guest] .chat-transcript .message-time {
  display:flex; align-items:center; gap:4px; position:absolute; right:9px; bottom:7px;
  margin:0; font-size:11px; font-variant-numeric:tabular-nums; white-space:nowrap; line-height:1.2;
}
[data-chat-scope=guest] .chat-transcript .message-time small {font-size:12px;color:var(--green);}
[data-chat-scope=guest] .chat-transcript .chat-bubble.has-document.has-meta {padding-bottom:22px;}
[data-chat-scope=guest] .chat-transcript .chat-bubble.has-photo {width:min(86%,276px); overflow:hidden; padding:0;}
[data-chat-scope=guest] .chat-transcript .chat-bubble.has-photo .message-text {
  display:block; padding:6px 10px 7px;
}
[data-chat-scope=guest] .chat-bubble.has-photo:not(.has-text) .message-time {
  padding:4px 6px; border-radius:9px; color:#fff; background:#141414ca;
}
[data-chat-scope=guest] .chat-bubble.has-photo:not(.has-text) .message-time small {color:#dcf7c7;}
[data-chat-scope=guest] .chat-photo-tile {
  display:grid; place-items:center; width:100%; min-height:110px; color:var(--ink);
  background:var(--surface-alt); text-align:center; font-size:13px; padding:0; border:0;
}
[data-chat-scope=guest] .chat-photo-tile[data-ready=true] { min-height:0; }
[data-chat-scope=guest] .chat-photo-tile>img {
  display:block; width:100%; max-height:260px; object-fit:contain; object-position:center;
}
[data-chat-scope=guest] .chat-photo-tile:focus-visible {outline-offset:-3px;}
[data-chat-scope=guest] #chat-attachment.photo-draft {padding:5px 3px 5px 5px; gap:9px;}
[data-chat-scope=guest] #chat-attachment.photo-draft img {
  flex:none; width:49px; height:45px; border-radius:9px; object-fit:cover;
}
.guest-chat-photo-view {display:block;width:100%; max-height:65dvh;object-fit:contain; border-radius:12px;}
"""

def telegram_chat_assets(script):
    patches = (
        ("function chatPhoto(url) {", """let guestPhotoObserver;
const guestPhotoRequests=new Map();
async function requestGuestPhoto(item){
  if(guestPhotoRequests.has(item.id))return guestPhotoRequests.get(item.id);
  const request=loadMedia(item);guestPhotoRequests.set(item.id,request);
  try{return await request;}finally{guestPhotoRequests.delete(item.id);}
}
function guestMediaTile(item){
  const key=nativeChatKey;
  const tile=button('Загружаем фото…','chat-photo-tile',async()=>{
    if(tile.dataset.ready==='true'){
      let source;
      try{source=await requestGuestPhoto(item);}catch(error){if(tile.isConnected)toast(error.message);return;}
      if(!tile.isConnected||key!==nativeChatKey||appView!=='chat')return;
      openPicker('Фото',root=>{
        const img=node('img','guest-chat-photo-view');img.alt='Фото в переписке';img.src=source;root.append(img);
      });
    }else if(tile.dataset.loading!=='true')renderPhoto();
  });
  async function renderPhoto(){
    if(!tile.isConnected||key!==nativeChatKey||appView!=='chat')return;
    tile.dataset.loading='true';
    try{
      const url=await requestGuestPhoto(item);
      const img=node('img');img.alt='';img.src=url;await img.decode();
      if(!tile.isConnected||key!==nativeChatKey||appView!=='chat')return;
      const log=$('chat-log'), pinned=chatAtBottom(), prior=tile.getBoundingClientRect();
      const above=prior.bottom<=log.getBoundingClientRect().top;
      tile.replaceChildren(img);tile.dataset.ready='true';tile.setAttribute('aria-label','Открыть фото');
      if(pinned)pinChatLog();
      else if(above)log.scrollTop+=tile.getBoundingClientRect().height-prior.height;
    }catch(error){
      if(tile.isConnected&&key===nativeChatKey)tile.textContent='Не загрузилось. Повторить';
    }finally{tile.dataset.loading='false';}
  }
  if('IntersectionObserver' in window){
    if(!guestPhotoObserver)guestPhotoObserver=new IntersectionObserver(entries=>{
      for(const entry of entries)if(entry.isIntersecting){
        guestPhotoObserver.unobserve(entry.target);entry.target.startGuestPhoto();
      }
    },{root:$('chat-log'),rootMargin:'90px 0px'});
    tile.startGuestPhoto=renderPhoto;guestPhotoObserver.observe(tile);
  }else queueMicrotask(renderPhoto);
  return tile;
}
function chatPhoto(url) {"""),
        ("  nativeChatKey=key;chatMessages=new Map();", "  guestPhotoObserver?.disconnect();nativeChatKey=key;chatMessages=new Map();"),
        ("clearLoading(log);log.replaceChildren();if(initial)", "clearLoading(log);guestPhotoObserver?.disconnect();log.replaceChildren();if(initial)"),
        ("      let day='';for(const item of ordered)", "      let day='',previous=null;for(const item of ordered)"),
        ("        if(item.text)bubble.append(node('span','message-text',item.text));\n        if(item.attachment){",
         """        const isGuest=scope==='guest',hasPhoto=isGuest&&item.attachment?.kind==='photo';
        if(isGuest){
          if(previous&&previous.day===day&&previous.role===item.sender_role&&previous.sender===item.sender_id&&stamp-previous.time>=0&&stamp-previous.time<=300000)previous.bubble.classList.add('is-continued');
          previous={day,role:item.sender_role,sender:item.sender_id,time:stamp,bubble};
          bubble.classList.toggle('has-meta',!Number.isNaN(stamp.getTime()));
          bubble.classList.toggle('has-photo',hasPhoto);bubble.classList.toggle('has-document',!!item.attachment&&!hasPhoto);bubble.classList.toggle('has-text',!!item.text);
        }
        if(hasPhoto)bubble.append(guestMediaTile(item));
        if(item.text)bubble.append(node('span','message-text',item.text));
        if(item.attachment&&!hasPhoto){"""),
        ("time.dateTime=stamp.toISOString();bubble.append(time);",
         """time.dateTime=stamp.toISOString();
          if(isGuest&&mine){const sent=node('small','','✓');sent.setAttribute('aria-label','Отправлено');time.append(sent);}
          bubble.append(time);"""),
        ("    const response=await fetch('/api/app/media',", "    const mediaChat=nativeChatKey;const response=await fetch('/api/app/media',"),
        ("    const url=URL.createObjectURL(await response.blob());mediaCache.set(message.id,url);",
         """    const media=await response.blob();
    if(mediaChat!==nativeChatKey||appView!=='chat')throw Error('Диалог закрыт.');
    if(mediaCache.has(message.id))return mediaCache.get(message.id);
    const url=URL.createObjectURL(media);mediaCache.set(message.id,url);"""),
        ("    if(pendingUpload){const filename", """    $('chat-attachment').classList.toggle('photo-draft',chatScope==='guest'&&!!pendingUpload?.preview);
    if(pendingUpload&&chatScope==='guest'&&pendingUpload.preview){
      const thumb=node('img');thumb.alt='Фото перед отправкой';thumb.src=pendingUpload.preview;$('chat-attachment').append(thumb);
    }
    if(pendingUpload){const filename"""),
        ("  // A tap on Send must not dismiss", """  async function uploadChatFile(file){
    const data=await new Promise((resolve,reject)=>{
      const reader=new FileReader();reader.onload=()=>resolve(String(reader.result).split(',')[1]);
      reader.onerror=reject;reader.readAsDataURL(file);
    });
    return api('upload',{name:file.name,data});
  }
  // A tap on Send must not dismiss"""),
        ("    try {const result=await api('chat_send',{ticket:chatNumber,scope:chatScope,text,upload:pendingUpload?.token});",
         """    try {
      const draft=pendingUpload, ticket=chatNumber, scope=chatScope;
      if(draft?.file&&!draft.token){
        $('attach-button').disabled=true;
        const uploaded=await uploadChatFile(draft.file);
        if(nativeChatKey!==sendingKey||appView!=='chat'||pendingUpload!==draft)return;
        draft.token=uploaded.token;
      }
      const result=await api('chat_send',{ticket,scope,text,upload:draft?.token});"""),
        ("    catch(error){toast(error.message);}finally{busy=false;$('chat-send').disabled=false;$('chat-input').readOnly=false;}",
         "    catch(error){toast(error.message);}finally{busy=false;$('chat-send').disabled=false;$('attach-button').disabled=false;$('chat-input').readOnly=false;}"),
        ("    busy=true;$('attach-button').disabled=true;toast('Загружаем вложение…');",
         """    if(busy){e.target.value='';return;}
    if(chatScope==='guest'&&['image/jpeg','image/png'].includes(file.type)){
      if(pendingUpload?.preview)URL.revokeObjectURL(pendingUpload.preview);
      pendingUpload={file,name:file.name,preview:URL.createObjectURL(file)};e.target.value='';renderAttachment();return;
    }
    busy=true;$('attach-button').disabled=true;toast('Загружаем вложение…');"""),
    )
    for before, after in patches:
        if script.count(before) != 1:
            raise ValueError(f'Telegram chat patch anchor changed: {before[:80]}')
        script = script.replace(before, after, 1)
    return script



SPACING_STYLE = """
/* One rhythm for the development app: 4px details, 8px groups, 12px cards, 16px sections. */
:root {
  --sp-detail:4px;
  --sp-group:8px;
  --sp-card:12px;
  --sp-section:16px;
  --sp-major:24px;
  --page-gutter:16px;
  --card-gap:var(--sp-card);
}
@media(min-width:600px){:root{--page-gutter:20px;}}
body.chat-open #app-shell,
body.chat-open:has(#chat-view[data-chat-scope=guest]:not([hidden])) #app-shell {
  padding-inline:calc(var(--page-gutter) + var(--safe-left)) calc(var(--page-gutter) + var(--safe-right));
}
.app-nav { gap:var(--sp-group); }
#app-nav button { gap:var(--sp-detail); }

.complex-intro { margin-block:var(--sp-group) var(--sp-section); }
#home-services-title { margin-block:0 var(--sp-card); }
.direction-grid .service-card-copy { padding:var(--sp-card); gap:var(--sp-detail); }
.home-location { margin-top:var(--sp-major); padding-top:var(--sp-section); }
.service-view > .page-title { margin-block:var(--sp-group) var(--sp-group); }
.service-view > .service-subtitle { margin-block:0 var(--sp-section); }
.service-view :is(.service-gallery,.service-photos,.service-facts) { margin-block-end:var(--sp-section); }
.service-view .service-actions { margin-block:var(--sp-section) var(--sp-major); }
.service-view .service-season { margin-block:0 var(--sp-section); }
.service-view .service-actions :is(.primary-button,.secondary-button) + :is(.primary-button,.secondary-button) { margin-top:var(--sp-group); }

#menu-hub > .page-title { margin-block:var(--sp-group) var(--sp-section); }
#menu-search.search, #groups.group-tabs { margin-block:var(--sp-card); }
#categories.category-rail { row-gap:var(--sp-group); column-gap:var(--sp-group); padding-block:var(--sp-group); }
.items .subsection { margin-block:var(--sp-group) 0; }
.items .item-row { gap:var(--sp-group) var(--sp-card); padding:var(--sp-section); }
.items .item-row .item-description { margin-top:var(--sp-detail); }
#catalog-view.is-searching > #section-title { margin-block:var(--sp-section) var(--sp-card); }
@media(max-width:360px) {
  .items .item-row { padding:var(--sp-card); }
}
:is(.cart-summary, .cart-row) { padding-block:var(--sp-section); gap:var(--sp-card); }
.cart-summary { padding-inline:var(--sp-section); margin-block:var(--sp-section); }
.cart-actions, .concept-footer.refined-dock { row-gap:var(--sp-group); }
.cart-actions > :is(.primary-button,.secondary-button) {margin-block:0;}

#dish-dialog :is(.dish-options,.dish-extras,.dish-facts,.dish-price,.dish-footer,.dish-topping-edit) {
  margin-block:var(--sp-card) 0;
}
#dish-dialog .dish-section { margin-bottom:var(--sp-detail); }
#dish-dialog .dish-options legend { margin-bottom:var(--sp-group); }
#dish-dialog :is(.dish-options>div,.dish-topping-options,.dish-nutrition-grid) { gap:var(--sp-group); }
#dish-dialog .dish-topping-options { padding:0 var(--sp-group) var(--sp-group); }
#dish-dialog .dish-facts { padding:var(--sp-card); }
#dish-dialog .dish-serving:not([hidden]) + .dish-nutrition { margin-top:var(--sp-group); padding-top:var(--sp-group); }
#dish-dialog #dish-description-divider { display:none; }
#dish-dialog #dish-description-heading { margin-block:var(--sp-card) var(--sp-detail); }
#dish-dialog .dish-description { margin-block:0; }
#dish-dialog .dish-actions { margin-top:var(--sp-card); padding-top:var(--sp-group); }
#dish-dialog .dish-quantity { margin-bottom:var(--sp-group); }
#dish-dialog .dish-actions .secondary-button { margin-top:var(--sp-detail); }

.native-view .native-title,.concept-view .concept-title { margin-block-end:var(--sp-section); }
.native-view .native-subtitle,.concept-view .concept-subtitle { margin-block:calc(-1 * var(--sp-group)) var(--sp-section); }
.native-view .step-label,.native-view .field-label { margin-bottom:var(--sp-group); }
.native-view :is(.review-row,.field-row,.request-row,.event-row) { padding-block:var(--sp-section); }
.native-view :is(.request-row-top,.request-last,.review-row) { column-gap:var(--sp-card); }
.native-view .field-error:not(:empty) { margin-top:var(--sp-detail); }
.native-view .native-footer { padding-top:var(--sp-group); margin-top:var(--sp-card); }
.concept-section-title { margin-block:var(--sp-major) var(--sp-card); }
.concept-order { padding:var(--sp-section); }
.concept-order p { margin-block:var(--sp-card) var(--sp-detail); }
.concept-summary > div { gap:var(--sp-card); padding-block:var(--sp-section); }
.concept-empty { margin-block:var(--sp-major); padding:var(--sp-section); }

.guest-chat-list .request-row { gap:var(--sp-detail); padding-block:var(--sp-section); }
#chat-view[data-chat-scope=guest] .chat-log:has(.chat-transcript) { padding-block:var(--sp-group); }
#chat-view[data-chat-scope=guest] .chat-transcript {
  display:flex; flex-direction:column; gap:var(--sp-group);
}
#chat-view[data-chat-scope=guest] .chat-transcript > :is(.chat-bubble,.chat-date,.older-messages) { margin-block:0; }
#chat-view[data-chat-scope=guest] .chat-transcript > .chat-date { align-self:center; padding:var(--sp-detail) var(--sp-card); }
#chat-view[data-chat-scope=guest] .chat-transcript > .chat-bubble.is-continued { margin-bottom:calc(var(--sp-detail) - var(--sp-group)); }
#chat-view[data-chat-scope=guest] .chat-form { padding-top:var(--sp-group); }
#chat-view[data-chat-scope=guest] .chat-compose { gap:var(--sp-group); }
#chat-view[data-chat-scope=guest] #chat-attachment { margin-bottom:var(--sp-group); }
#chat-view[data-chat-scope=guest] #chat-attachment.photo-draft { gap:var(--sp-group); padding:var(--sp-detail); }
"""

RESTAURANT_EVENT_CSS = """
#picker-content .restaurant-event-card {
  display: grid; gap: var(--sp-card); margin: var(--sp-card) 0 0;
  padding: var(--sp-section); border: 1px solid var(--line); border-radius: var(--radius-card);
  background: var(--surface);
}
.restaurant-event-card :is(h3,p,dl) { margin: 0; }
.restaurant-event-card h3 { font-size: 22px; line-height: 1.2; }
.restaurant-event-card .restaurant-event-date { color: var(--green); font-weight: 650; }
.restaurant-event-card .restaurant-event-summary { color: var(--muted); line-height: 1.5; }
.restaurant-event-tickets { display: grid; gap: var(--sp-group); }
.restaurant-event-tickets > div {
  display: grid; grid-template-columns: minmax(0,1fr) auto; gap: var(--sp-group);
  align-items: baseline;
}
.restaurant-event-tickets dd { margin: 0; font-weight: 650; white-space: nowrap; }
.restaurant-event-card .restaurant-event-pdf {
  display: flex; justify-content: center; align-items: center; margin: 0; text-align: center;
}
.restaurant-event-card .restaurant-event-contact {
  display: flex; align-items: center; min-height: 44px; margin: 0;
}
.home-event-action {
  display:block; box-sizing:border-box; width:92%; margin:0 auto var(--sp-section); padding:0;
  overflow:hidden; border:1px solid #bd827d; border-radius:18px;
  background:#f5ece1; color:#721a20; text-align:left; cursor:pointer;
  -webkit-tap-highlight-color:transparent; transition:transform .15s ease;
}
.home-event-action:active { transform:scale(.985); }
.home-event-action:focus-visible { outline:2px solid var(--primary); outline-offset:3px; }
.home-event-cover {
  display:block; width:100%; height:auto; aspect-ratio:10/9;
  object-fit:cover; object-position:center 55%;
}
.home-event-fallback { display:block; text-align:center; padding:24px 12px; font-size:22px; }
.home-event-action [hidden] { display:none !important; }
.home-event-caption {
  display:flex; align-items:center; justify-content:space-between; gap:8px;
  min-height:44px; padding:0 14px; border-top:1px solid #dec2bb;
  font-size:14px; font-weight:650; line-height:1.3;
}
.home-event-caption .icon { width:20px; height:20px; flex:none; }
@media(prefers-reduced-motion:reduce) { .home-event-action { transition:none; } }

#picker-dialog:has(.event-poster-view) { width:min(100%,630px); }
.event-poster-view { display:grid; gap:8px; margin-top:8px; }
.event-poster-controls { display:grid; grid-template-columns:1fr auto 1fr; gap:8px; align-items:center; }
.event-poster-controls .secondary-button, .event-poster-return.secondary-button { margin:0; min-height:44px; padding:8px; font-size:14px; }
.event-poster-controls button:disabled { opacity:.45; cursor:default; }
.event-poster-count { text-align:center; white-space:nowrap; font-size:14px; }
.event-poster-page {
  display:grid; place-items:center; min-width:0; position:relative;
  color:var(--text); touch-action:pan-y;
}
.event-poster-page canvas {
  display:block; height:auto; width:auto; max-width:100%;
  max-height:clamp(175px,calc(var(--viewport-height) - var(--safe-top) - var(--safe-bottom) - 232px),72dvh);
  border-radius:12px;
}
.event-poster-page[aria-busy="true"] { min-height:120px; }
.event-poster-page[aria-busy="true"] canvas { visibility:hidden; }
.event-poster-load { position:absolute; inset:auto 8px; text-align:center; margin:0; font-size:14px; }
.event-poster-view .event-poster-note { margin:0; color:var(--muted); font-size:12px; text-align:center; }
"""


def restaurant_event_preview_assets(script):
    # This listing is informational, not a reservation or live payment flow.
    before = '  function renderHome() {\n    renderServiceLinks();renderHomeLocation();'
    methods = r"""  function previewServiceContact(service){
    if(service?.id!=='hotel')return service;
    return {...service,phone:'+79119262650',phone_label:'+7 (911) 926-26-50',
      additional_phone:null,additional_phone_label:null};
  }
  function renderHomeEvent(){
    if($('home-events'))return;
    const main=button('','home-event-action',openRestaurantEvents);
    main.id='home-events';main.setAttribute('aria-haspopup','dialog');
    main.setAttribute('aria-label','Мероприятия: Новый год «A la Russ»');
    const cover=node('canvas','home-event-cover');cover.hidden=true;cover.setAttribute('aria-hidden','true');
    const fallback=node('strong','home-event-fallback','Новый год «A la Russ»');
    const caption=node('span','home-event-caption');
    caption.append(node('span','','31 декабря · Афиша и меню'),icon('caret-right'));
    main.append(cover,fallback,caption);
    drawEventImage(cover,eventHomeCover).then(()=>{cover.hidden=false;fallback.hidden=true;}).catch(()=>{});
    $('home-services').closest('.home-services').after(main);
  }
  function openRestaurantEvents(){
    openPicker('Мероприятия',panel=>{
      const card=node('article','restaurant-event-card');
      card.setAttribute('aria-labelledby','sunpark-new-year-title');
      const heading=node('h3','','Новый год «A la Russ»');
      heading.id='sunpark-new-year-title';
      card.append(heading,node('p','restaurant-event-date','31 декабря · 22:00–04:00'),
                  node('p','restaurant-event-summary','Sunpark Grill Bar. В программе ведущий, танцы, детский аниматор, Дед Мороз, фотограф и новогоднее меню.'));
      const tickets=node('dl','restaurant-event-tickets');
      tickets.setAttribute('aria-label','Стоимость билетов');
      for(const [label,amount] of [['Взрослый',17000],['Детский',9000],['Дети до 6 лет',3000]]){
        const row=node('div','');
        row.append(node('dt','',label),node('dd','',serviceMoney(amount)));
        tickets.append(row);
      }
      const show=button('Смотреть афишу и меню','primary-button restaurant-event-pdf',openEventPoster);
      const contact=serviceLink('Подробности: +7 911 714-40-12','tel:+79117144012','location-link restaurant-event-contact');
      card.append(tickets,show,contact);
      panel.append(card);
    });
    $('picker-dialog').scrollTop=0;
  }
  // Keep the cover, program, ticket details, and both menu pages.
  // The final hotel promotion in the source PDF is not shown in the viewer.
  const eventHomeCover=__SUNPARK_EVENT_HOME_COVER__;
  const eventPages=__SUNPARK_EVENT_PAGES__;
  const eventPageNames=['Обложка','Приглашение и программа','Дресс-код и билеты',
    'Меню: салаты, закуски и выпечка','Меню: горячее, десерт и напитки'];
  const eventPanelCache=new Map();
  function loadEventPanel(url){
    if(!eventPanelCache.has(url)){
      const pending=new Promise((resolve,reject)=>{
        const img=new Image();img.decoding='async';img.onload=()=>resolve(img);
        img.onerror=()=>reject(new Error('Poster panel failed'));img.src=url;
      });
      eventPanelCache.set(url,pending);
      pending.catch(()=>eventPanelCache.delete(url));
    }
    return eventPanelCache.get(url);
  }
  let menuCornerInk;
  function completeMenuCorners(ctx,img,width){
    // Reuse the printed lower ornament, rotated into the two blank top corners.
    // Isolate the red ink so the original paper texture and text remain intact.
    if(!menuCornerInk){
      const size=196;
      menuCornerInk=node('canvas');menuCornerInk.width=size;menuCornerInk.height=size;
      const ink=menuCornerInk.getContext('2d',{willReadFrequently:true});
      ink.drawImage(img,4,1122,size,size,0,0,size,size);
      const pixels=ink.getImageData(0,0,size,size), data=pixels.data;
      for(let i=0;i<data.length;i+=4){
        const chroma=data[i]-Math.max(data[i+1],data[i+2]);
        data[i]=174;data[i+1]=29;data[i+2]=49;
        data[i+3]=Math.max(0,Math.min(255,(chroma-26)*2.9));
      }
      ink.putImageData(pixels,0,0);
    }
    const inset=12,size=100;
    for(const mirror of [false,true]){
      ctx.save();
      ctx.translate(mirror?width-inset:inset,inset+size);
      ctx.scale(mirror?-1:1,-1);
      ctx.drawImage(menuCornerInk,0,0,size,size);
      ctx.restore();
    }
  }
  async function drawEventImage(canvas,[url,width,height],shouldDraw=()=>true,completeCorners=false){
    const img=await loadEventPanel(url);
    if(!shouldDraw())return;
    if(img.naturalWidth!==width||img.naturalHeight!==height)throw new Error('Poster dimensions changed');
    canvas.width=width;canvas.height=height;
    const ctx=canvas.getContext('2d');
    ctx.drawImage(img,0,0);
    if(completeCorners)completeMenuCorners(ctx,img,width);
  }
  function openEventPoster(){
    openPicker('Афиша и меню',panel=>{
      const view=node('div','event-poster-view');
      const controls=node('div','event-poster-controls');
      const count=node('span','event-poster-count');count.setAttribute('aria-live','polite');
      const stage=node('div','event-poster-page');stage.tabIndex=0;
      const canvas=node('canvas');canvas.setAttribute('role','img');
      const status=node('p','event-poster-load');status.setAttribute('role','status');
      stage.append(canvas,status);
      const prev=button('← Назад','secondary-button',()=>turn(-1));
      const next=button('Дальше →','secondary-button',()=>turn(1));
      controls.append(prev,count,next);
      view.append(controls,stage,node('p','event-poster-note','Листайте влево или вправо'),
        button('К мероприятию','secondary-button event-poster-return',openRestaurantEvents));
      panel.append(view);
      let index=0,revision=0,start=null;
      function render(){
        const token=++revision;
        count.textContent=`${index+1} / ${eventPageNames.length}`;
        prev.disabled=index===0;next.disabled=index===eventPageNames.length-1;
        canvas.setAttribute('aria-label',eventPageNames[index]);stage.setAttribute('aria-busy','true');
        status.textContent='Загрузка…';
        drawEventImage(canvas,eventPages[index],()=>token===revision,index===4).then(()=>{
          if(token!==revision)return;
          status.textContent='';stage.setAttribute('aria-busy','false');
        }).catch(()=>{
          if(token===revision)status.textContent='Страница не загрузилась. Нажмите, чтобы повторить.';
        });
      }
      function turn(step){
        const target=Math.max(0,Math.min(eventPageNames.length-1,index+step));
        if(target!==index){index=target;render();}
      }
      stage.addEventListener('keydown',e=>{
        if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
          e.preventDefault();turn(e.key==='ArrowLeft'?-1:1);
        }else if((e.key==='Enter'||e.key===' ')&&status.textContent.startsWith('Страница')){e.preventDefault();render();}
      });
      stage.addEventListener('click',()=>{if(status.textContent.startsWith('Страница'))render();});
      stage.addEventListener('pointerdown',e=>{if(e.isPrimary&&e.button===0)start=[e.pointerId,e.clientX,e.clientY];});
      stage.addEventListener('pointercancel',()=>{start=null;});
      stage.addEventListener('pointerup',e=>{
        if(!start||start[0]!==e.pointerId)return;
        const dx=e.clientX-start[1],dy=e.clientY-start[2];start=null;
        if(Math.abs(dx)>=42&&Math.abs(dx)>Math.abs(dy)*1.3)turn(dx<0?1:-1);
      });
      render();
    });
    $('picker-dialog').scrollTop=0;
  }

"""
    images = {url: [f'{url}?v={sha}', width, height]
              for url, (width, height, sha, _encoded) in EVENT_POSTER_FILES.items()}
    cover = images['/app-claude/event-2027-cover.webp']
    pages = [images[f'/app-claude/event-2027-page-{index}.webp'] for index in range(1, 6)]
    after = (methods.replace('__SUNPARK_EVENT_HOME_COVER__', json.dumps(cover))
                    .replace('__SUNPARK_EVENT_PAGES__', json.dumps(pages))
             + before + 'renderHomeEvent();')
    if script.count(before) != 1:
        raise ValueError('Home event patch anchor changed')
    script = script.replace(before, after, 1)
    contact_anchors = (
        ('for(const service of catalog.services?.items||[]){const block=',
         'for(const service of (catalog.services?.items||[]).map(previewServiceContact)){const block='),
        ('const service=catalog.services?.items.find(s=>s.id===id);if(!service)return;',
         'const service=previewServiceContact(catalog.services?.items.find(s=>s.id===id));if(!service)return;'),
    )
    for original, replacement in contact_anchors:
        if script.count(original) != 1:
            raise ValueError('Hotel contact patch anchor changed')
        script = script.replace(original, replacement, 1)
    return script

WAVE_CATALOG_CSS = """
.wave-catalog { display:grid; gap:8px; margin:0 0 var(--sp-section); }
.wave-catalog > h2 { margin:0 0 4px; }
.wave-group { border:1px solid var(--line); border-radius:16px; background:var(--surface); }
.wave-group summary, .wave-rate summary { list-style:none; cursor:pointer; -webkit-tap-highlight-color:transparent; }
.wave-group summary:focus-visible { outline:2px solid var(--accent); outline-offset:-2px; border-radius:12px; }
.wave-group summary::-webkit-details-marker, .wave-rate summary::-webkit-details-marker { display:none; }
.wave-group > summary {
  display:flex; align-items:center; justify-content:space-between; gap:10px;
  min-height:58px; padding:10px 12px; box-sizing:border-box;
}
.wave-group-title { display:grid; gap:3px; }
.wave-group-title strong { font-size:16px; line-height:1.2; }
.wave-group-title small { font-size:13px; color:var(--muted); line-height:1.3; }
.wave-group summary > .icon, .wave-rate summary > .icon { width:16px; height:16px; flex:none; transform:rotate(90deg); }
.wave-group[open] > summary > .icon, .wave-rate[open] > summary > .icon { transform:rotate(270deg); }
.wave-group-content { display:grid; gap:6px; padding:0 12px 12px; }
.wave-group-content > p, .wave-rate p { margin:0; color:var(--muted); font-size:14px; line-height:1.5; }
.wave-rate { border-top:1px solid var(--line); }
.wave-rate summary {
  display:grid; grid-template-columns:minmax(0,1fr) max-content 16px; gap:6px;
  align-items:center; min-height:48px; font-size:14px; padding:4px 0;
}
.wave-rate-price { display:grid; text-align:right; line-height:1.2; }
.wave-rate-price small { font-size:11px; color:var(--muted); }
.wave-rate p { padding-bottom:8px; }
.wave-catalog .wave-booking { margin:2px 0 4px; }
.wave-catalog .wave-source { display:inline-flex; min-height:40px; align-items:center; }
"""


def wave_catalog_preview(script):
    methods = r'''  const waveGroups=[
    {title:'Групповое катание', teaser:'3–8 человек · 30 или 60 минут',
      copy:['Цена указана за участника. В неё входят вводный инструктаж и аренда бодиборда или флоуборда.',
        'Стандартная группа катается час. Если набралось только 3–4 человека, сеанс сокращается до получаса. Администратор может добавить участников до восьми; при аренде всей волны это правило не действует.',
        'Детям младше 14 лет, пенсионерам и людям с инвалидностью предоставляют скидку 20% на катание при предъявлении документов.'],
      rates:[
        ['3–4 человека · 30 мин',2200,'за человека','Получасовой сеанс для небольшого состава; цена за участника не меняется.'],
        ['5–8 человек · 60 мин',2200,'за человека','Часовой сеанс для стандартной группы.']]},
    {title:'Индивидуальное катание',teaser:'1–2 человека · 15 или 30 минут',
      copy:['Вводный инструктаж и доска уже в цене. Если нужно отдельное сопровождение тренера, посмотрите раздел «Инструктор».'],
      rates:[['1 человек · 15 мин',2650,'за сеанс','Индивидуальный 15-минутный сеанс для одного участника.'],
        ['1–2 человека · 30 мин',5300,'за сеанс','Полчаса индивидуального катания для одного или двоих.']]},
    {title:'Пакет «Начинающий сёрфер»',teaser:'1–2 человека · тренер и экипировка',
      copy:['Подходит для первого занятия: индивидуальное катание с тренером, прокат снаряжения включён.'],
      rates:[['Индивидуальный сеанс · 30 мин',6900,'за пакет','Пакет рассчитан на одного или двух человек.']]},
    {title:'Аренда всей волны',teaser:'До 20 человек · 1 час',
      copy:['На время аренды волна только для вашей компании. Посторонних участников не добавляют.'],
      rates:[['Закрытый сеанс · 60 мин',25000,'за группу','В стоимость входят два инструктора. Максимум 20 участников.']]},
    {title:'Инструктор',teaser:'Дополнительно к катанию',
      copy:['Это отдельная услуга тренера. Стоимость катания смотрите в соответствующем разделе.'],
      rates:[['1 человек · 15 мин',800,'за занятие','Короткое занятие с тренером для одного участника.'],
        ['1–2 человека · 30 мин',1600,'за занятие','Полчаса работы с тренером для одного или двух участников.'],
        ['1–3 человека · 45 мин',2400,'за занятие','Занятие на 45 минут для группы до трёх человек.'],
        ['1–4 человека · 60 мин',3200,'за занятие','Час с тренером для группы до четырёх человек.'],
        ['5–8 человек · 60 мин',650,'за человека','Для группы от пяти до восьми человек цена считается на каждого.']]},
    {title:'Абонемент',teaser:'10 индивидуальных сетов',
      copy:['Абонемент именной, действует один год. Для детей младше 14 лет, пенсионеров и людей с инвалидностью предусмотрена скидка 10%.'],
      rates:[['Индивидуальное катание · 10 сетов',23200,'за абонемент','Один абонемент на десять индивидуальных сетов.']]},
    {title:'Перед посещением',teaser:'Запись, что взять и правила',
      copy:['Лучше записаться заранее. Новые группы стартуют каждые полчаса или час. Приезжайте минимум за 30 минут.',
        'Возьмите купальник или плавки и полотенце. Полотенце можно арендовать у администратора. Есть раздевалки и шкафчики. Залог за ключ — 200 ₽, при потере ключа его не возвращают.',
        'По правилам комплекса дети катаются с 6 лет в сопровождении взрослого. Максимальный вес участника — 120 кг. Перед катанием нужно принять душ и заполнить расписку. Для ограничений по здоровью и других условий смотрите полные правила.'],
      rules:true}
  ];
  function renderWaveCatalog(root){
    const area=node('section','wave-catalog');area.setAttribute('aria-labelledby','wave-catalog-title');
    const heading=node('h2','','Форматы и цены');heading.id='wave-catalog-title';area.append(heading);
    if(catalog.booking_features?.ready)
      area.append(button('Выбрать время','primary-button wave-booking',()=>openConcept('landing',{service:'wave'},true)));
    for(const entry of waveGroups){
      const group=node('details','wave-group'),head=node('summary'),label=node('span','wave-group-title');
      label.append(node('strong','',entry.title),node('small','',entry.teaser));
      head.append(label,icon('caret-right'));
      const content=node('div','wave-group-content');
      for(const [name,amount,unit,detail] of entry.rates||[]){
        const row=node('details','wave-rate'),label=node('summary'),price=node('span','wave-rate-price');
        price.append(node('strong','',serviceMoney(amount)),node('small','',unit));
        label.append(node('span','',name),price,icon('caret-right'));
        row.append(label,node('p','',detail));content.append(row);
      }
      for(const line of entry.copy)content.append(node('p','',line));
      if(entry.rules)content.append(serviceLink('Полные правила SunPark','https://sunparkspb.ru/waverules/','location-link wave-source'));
      group.append(head,content);area.append(group);
    }
    area.append(serviceLink('Прайс на сайте SunPark','https://sunparkspb.ru/surfprice/','location-link wave-source'));
    root.append(area);
  }

'''
    anchors = (
        ('  function renderHomeEvent(){', methods + '  function renderHomeEvent(){'),
        ("if(id!=='restaurant'&&catalog.booking_features?.ready)", "if(id!=='wave'&&id!=='restaurant'&&catalog.booking_features?.ready)"),
        ('if(service.groups.length){', "if(id==='wave')renderWaveCatalog(root);\n  else if(service.groups.length){"),
    )
    for original, replacement in anchors:
        if script.count(original) != 1:
            raise ValueError(f'Wave catalog patch anchor changed: {original}')
        script = script.replace(original, replacement, 1)
    return script


def restaurant_hall_preview(script):
    updates = (
        ("    if(service?.id!=='hotel')return service;",
         "    if(service?.id==='restaurant')return {...service,photos:" + json.dumps([MAIN_HALL_PHOTOS[2], *MAIN_HALL_PHOTOS[:2]]) + "};\n"
         "    if(service?.id!=='hotel')return service;"),
        ("[...(catalog.services?.items||[])].sort(",
         "[...(catalog.services?.items||[])].map(previewServiceContact).sort("),
        ("const servicePhotoVariants = {",
         "const servicePhotoVariants = {" + json.dumps(MAIN_HALL_VARIANTS)[1:-1] + ","),
        ("id==='hotel'?'Интерьер отеля':'SunPark · '+service.title",
         "id==='hotel'?'Интерьер отеля':id==='restaurant'?'Основной зал SunPark':'SunPark · '+service.title"),
    )
    for before, after in updates:
        if script.count(before) != 1:
            raise ValueError(f'Hall gallery patch anchor changed: {before}')
        script = script.replace(before, after, 1)
    return script


SERVICE_GALLERY_CSS = """
.service-photos { touch-action: pan-x pan-y pinch-zoom; overscroll-behavior-x: contain; }
.service-photos .service-photo { scroll-snap-stop: always; }
.service-photos .service-photo img { user-select: none; -webkit-user-drag: none; -webkit-touch-callout: none; }
"""


def swipeable_service_galleries(script):
    # Reuse the same native scroll-snap gallery in information and booking views.
    start = "  const gallery=node('div','service-gallery'),track=node('div','service-photos');"
    end = "if(id==='hotel')root.append(node('p','gallery-caption','Интерьеры отеля'));"
    booking_start = 'function cPhoto(root,service){'
    booking_end = '\nfunction cSaveDraft()'
    for anchor in (start, end, booking_start, booking_end):
        if script.count(anchor) != 1:
            raise ValueError(f'Service gallery patch anchor changed: {anchor}')
    first, last = script.index(start), script.index(end)
    body = script[first:last]
    body = body.replace(
        "    slide.prepend(serviceImage(service.photos[index],alt));",
        "    const image=serviceImage(service.photos[index],alt);image.draggable=false;slide.prepend(image);",
    ).replace(
        "  if (refinedDesign) loadPhoto(0);",
        "  if (refinedDesign){loadPhoto(0);loadPhoto(1);}",
    ).replace(
        "    const index=photoIndex+delta;",
        "    const index=Math.max(0,Math.min(slides.length-1,photoIndex+delta));",
    ).replace(
        "    counter.textContent=",
        "    loadPhoto(photoIndex-1);loadPhoto(photoIndex+1);\n    counter.textContent=",
    ).replace(
        "  controls.append(previous,counter,next);gallery.append(track,controls);root.append(gallery);",
        """  track.tabIndex=0;
  track.setAttribute('role','region');
  track.addEventListener('keydown',event=>{
    if(event.key!=='ArrowLeft'&&event.key!=='ArrowRight')return;
    event.preventDefault();move(event.key==='ArrowRight'?1:-1);
  });
  gallery.append(track);
  if(slides.length>1){controls.append(previous,counter,next);gallery.append(controls);}
  root.append(gallery);
""",
    )
    script = script[:first] + '  cPhoto(root,service);' + script[last:]
    first, last = script.index(booking_start), script.index(booking_end)
    return script[:first] + (booking_start +
        "\n  if(!service?.photos?.length)return;\n  const id=service.id;\n" + body + "}"
    ) + script[last:]


BOOTSTRAP_HASH = base64.b64encode(hashlib.sha256(APP_EARLY_BOOTSTRAP.encode()).digest()).decode()
FONT_PATH = '/app-claude/golos.woff2'
CLAUDE_FONT = base64.b64decode(APP_REDESIGN_FONT_B64)
CLAUDE_LEAF = base64.b64decode(APP_REDESIGN_LEAF_B64)
LOGO_PATH = '/app/icons/brand-wordmark.svg'
STYLE_PATH = '/app-claude/style.css'
LEAF_PATH = '/app-claude/leaf.webp'
SHARED_SCRIPT_PATH = '/app/app.js'
SCRIPT_PATH = '/app-claude/dish-app.js'
DISH_HTML, CLAUDE_SCRIPT = topping_preview_assets(*dish_preview_assets(APP_HTML, APP_JS))
CLAUDE_SCRIPT = restaurant_event_preview_assets(telegram_chat_assets(guest_chat_preview_assets(CLAUDE_SCRIPT)))
CLAUDE_SCRIPT = wave_catalog_preview(CLAUDE_SCRIPT)
CLAUDE_SCRIPT = swipeable_service_galleries(restaurant_hall_preview(CLAUDE_SCRIPT))

CART_DEMO_QR_CSS = """
#picker-content .cart-demo-qr-frame {
  width: min(100%, 256px); margin: var(--sp-section) auto var(--sp-card);
  padding: 0; border-radius: var(--radius-control); overflow: hidden;
}
#picker-content .cart-demo-qr-note {
  text-align: center; margin: 0 auto; max-width: 32ch; color: var(--muted);
}
"""


# The guest preview retains the local cart; it is not a preorder or payment flow.
def guest_cart_only(html, script):
    html_changes = (
        ('Блюда оплачиваются при оформлении', 'Покажите список официанту, когда будете за столом.'),
        ('После оплаты появится QR. При оформлении предзаказа стол не выбирается: его назначит официант при посадке.',
         'Корзина ничего не отправляет в ресторан.'),
        ('<button id="preorder-checkout" class="primary-button" type="button">Указать время прихода</button>',
         '<button id="cart-demo-qr" class="primary-button" type="button" aria-haspopup="dialog" hidden>Показать QR</button>'),
    )
    script_changes = (
        ("$('preorder-checkout').hidden=!cart.size;$('preorder-checkout').disabled=!!total.unknown;", "$('cart-demo-qr').hidden=!cart.size;"),
        ("$('preorder-checkout').addEventListener('click',()=>{const v=cDraft('restaurant');v.items=[...cart.values()].map(line=>({...line}));v.guests=v.guests||2;openConcept('arrival',{service:'restaurant',returnToCart:true,cartScrollTop:pageScrollTop()},true,v);});",
         r"""$('cart-demo-qr').addEventListener('click',()=>{
           if(!cartOpen||!cart.size)return;
           openPicker('QR-код',panel=>{
             const qr=window.qrcode(0,'M');
             qr.addData('SUNPARK-DEMO-QR');qr.make();
             const frame=node('div','concept-qr cart-demo-qr-frame'),image=node('img');
             image.alt='Демонстрационный QR-код SunPark';
             image.src=qr.createDataURL(8,32);
             frame.append(image);
             panel.append(frame,node('p','cart-demo-qr-note','Пример для просмотра. Не отправляет заказ в ресторан.'));
           });
         });"""),
        ("['preorder-checkout','cart-clear','cart-clear-confirm']", "['cart-demo-qr','cart-clear','cart-clear-confirm']"),
        ('Оформленные брони и оплаченные предзаказы появятся здесь.', 'Оформленные брони появятся здесь.'),
    )
    for before, after in html_changes:
        if html.count(before) != 1:
            raise ValueError(f'Cart HTML anchor changed: {before}')
        html = html.replace(before, after, 1)
    for before, after in script_changes:
        if script.count(before) != 1:
            raise ValueError(f'Cart script anchor changed: {before}')
        script = script.replace(before, after, 1)
    return html, script


DISH_HTML, CLAUDE_SCRIPT = guest_cart_only(DISH_HTML, CLAUDE_SCRIPT)
VERSIONED_ASSETS = {
    FONT_PATH: asset_version(CLAUDE_FONT),
    LOGO_PATH: asset_version(APP_ICONS['brand-wordmark']),
    LEAF_PATH: asset_version(CLAUDE_LEAF),
    SCRIPT_PATH: asset_version(CLAUDE_SCRIPT),
    **{url: value[2] for url, value in EVENT_POSTER_FILES.items()},
}


def cache_url(path):
    return f'{path}?v={VERSIONED_ASSETS[path]}'

CLAUDE_EXTRA_CSS = APP_REDESIGN_CSS.replace(FONT_PATH, cache_url(FONT_PATH))
CLAUDE_STYLE = (APP_CSS[APP_LEGACY_FONT_CSS_LENGTH:] + "\n" + CLAUDE_EXTRA_CSS + '\n' + DISH_CSS + TOPPING_CSS + GUEST_CHAT_STYLE + TELEGRAM_CHAT_STYLE + SPACING_STYLE + RESTAURANT_EVENT_CSS + WAVE_CATALOG_CSS + CART_DEMO_QR_CSS + SERVICE_GALLERY_CSS).replace(LOGO_PATH, cache_url(LOGO_PATH))
VERSIONED_ASSETS[STYLE_PATH] = asset_version(CLAUDE_STYLE)
CLAUDE_HTML = re.sub(
    r'src="data:image/webp;base64,[^"]+"',
    f'src="{cache_url(LEAF_PATH)}" width="352" height="528" decoding="async"',
    DISH_HTML,
    count=1,
)
CLAUDE_HTML = (
    CLAUDE_HTML.replace('/app/style.css', cache_url(STYLE_PATH))
    .replace(SHARED_SCRIPT_PATH, cache_url(SCRIPT_PATH))
    .replace('/app/logo.svg', cache_url(LOGO_PATH))
    .replace('<link rel="icon"', f'<script>{APP_EARLY_BOOTSTRAP}</script><link rel="icon"', 1)
    .replace('<title>SunPark</title>', '<title>SunPark · Разработка</title>')
    .replace('<body>', '<body data-design="refresh-20261120">', 1)
)
