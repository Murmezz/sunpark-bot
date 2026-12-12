"""Opt-in SunPark interface refresh; the primary app keeps its existing style."""
import base64
import hashlib
import json
import re

from event_poster_assets import EVENT_POSTER_FILES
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
  display:block; box-sizing:border-box; width:100%; margin:0 0 var(--sp-section); padding:0;
  overflow:hidden; border:1px solid #bd827d; border-radius:18px;
  background:#f5ece1; color:#721a20; text-align:left; cursor:pointer;
  -webkit-tap-highlight-color:transparent; transition:transform .15s ease;
}
.home-event-action:active { transform:scale(.985); }
.home-event-action:focus-visible { outline:2px solid var(--primary); outline-offset:3px; }
.home-event-action img {
  display:block; width:100%; height:clamp(128px,38vw,178px); object-fit:contain; object-position:center;
}
.home-event-caption {
  display:flex; align-items:center; justify-content:space-between; gap:8px;
  min-height:44px; padding:0 14px; border-top:1px solid #dec2bb;
  font-size:14px; font-weight:650; line-height:1.3;
}
.home-event-caption .icon { width:20px; height:20px; flex:none; }
@media(prefers-reduced-motion:reduce) { .home-event-action { transition:none; } }

#picker-dialog:has(.event-poster-view) { width:min(100%,630px); }
.event-poster-view { display:grid; gap:8px; margin-top:8px; }
.event-poster-controls { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
.event-poster-controls .secondary-button { margin:0; min-height:44px; padding:8px; font-size:14px; }
.event-poster-scroll {
  overflow:auto; overscroll-behavior:contain; touch-action:pan-x pan-y; scrollbar-width:thin;
  max-height:clamp(120px,calc(var(--viewport-height) - var(--safe-top) - var(--safe-bottom) - 164px),75dvh);
  border-radius:12px; background:#e9dfd4;
}
.event-poster-strip { width:100%; }
.event-poster-scroll.is-zoomed .event-poster-strip { width:clamp(580px,170%,800px); }
.event-poster-strip img { display:block; width:100%; height:auto; margin:0; }
.event-poster-view .event-poster-note { margin:0; color:var(--muted); font-size:12px; }
"""


# Original title crop from the official New Year A la Russ poster.
EVENT_HOME_LOGO = (
    'UklGRmp4AABXRUJQVlA4IF54AAAQVwGdASpsAikBPnk6mEkkoyKhKNRo8JAPCUrLlLKfe5f+G2Wo/+1/9njafu89zuv/o9R/hDyZ'
    '/0//96u3MX/7833wC/uXmg/faWE7OSGF2cJEJsj4Ax2f+Y7gjrX+X9gDjA2gKjJ/neKn9l/3nqG8tT2i/3O4Ie4Og/z/+F/ar3Ie'
    'Ve4r1x93/UntR/5XlN195Q3lP6t/pPtt+jH+w/5/su/zv+q/3HuG/2b+9/8z/B/4b42+hD90vUP/O/7t/5f8P7qH+0/8v+b91n9N'
    '/wv/W/t3+I+QD+gf1z/w+zd/zf/d7sv86/3v/69xL+S/4H/w+0t/1f3L+Fr+wf8L9wPal//PsAf/X1AP/dzq8D30H+g73/0Hytfj'
    'iuP/PeCv9a/RH8T/A+2Ps//YfEI8f+jDA66uUC/Y3zhPz/Rn9+/3X/k/xftC/sPrX/1/I29M9gT+Y/4P9tfdu8Huoz03/SWKCT/l'
    '3U+jLUYOMJa/6yhic+BM3m5v+EZDF1KRY/1hN6uLze88Po4HZRtlXYd4p9GIBx/Pw92Q6uC7uaf+sDN1VwiIjR7n0O5wCvnSwiL1'
    'syr6hqko8Ew/GrplZzQf5i9Z4uUh9g37ya5PRFHUSWVpJHrly80KDCJw54Wty/xUU/FNx227qb9BykXQ9w5QjLs/Gbvd2bntDRmP'
    'vSmDbabgs33Z5tp8wUh++KrtIfS6u23ZKfDnbLlqcMbXYoWiLfvm+voJGjZyeCv2AbrF0nXJ8Z84/uJ3Sc6t1NUA3u0jQfu7Sqx4'
    'TrdioSUKSqJ/aaKcS9tKPJyklsqUkaBcehC8IQuRQrEo6cP6m5DDiW79DS2ZCvWyjE3TtutBXpZ3a/ZQ3GdFziLzV867CzJqAxnC'
    '+bEV1Q+FUd7JpulK4Q/fq5KU+AhrayapAg2Jl6lscpUe6ZpY0I06Xp8Q6PrqFYM7BM+3BrePmkMOOU9TgVd8syhpa3uJVlNXy3GP'
    'VEOWdPwe1qS//aekEXNE/9FKnv9/TYGGAeqJPUgxyctNgdTjsq65SzMyytr/fvVpjwRQs8M9r69DsUw4dDeqxgvT9G49c6dIH7xK'
    '8hI/P1grFE8pwWokeqWXegg9Pij2oUDiFT3HRY10EZrShJjwCMjKpetZL+20cjnGxNDlyycnqM936e6r8i7NRX11wPbOPMqM5oa+'
    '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'
    'Dga2nOx4ALlBHC/QrYmQrNYlVaJ2X1kyCJBx2qaCb6wGnkd9N6gfxSpIYAMPSmxysEvUyjx+p2JTb933wHGvFx1Y4uBtY/ltIrQd'
    'N1fev1I1SutJv9HGXvm1o8nx9blUDRG2HqGO4uNwth3Y6JNz5Q9k13gMd1xhveaiHHCCQlPqf/Gsel6Q6Pcu0EupJ3tWYvLh7loO'
    'udgAnOSlM4dxaEo7ANdbK/buH7DuJG39MH9muoydF+o4Ayeu8/hxWgjGhGO7vrklvsO1496b/Efd2yLEgHVJZObgdEXYdCzcpop8'
    'a+Qf4iPp0VQQHvBNK2LrpJQ9EZWDeoMwE1ShNs0ZVidsX7RujOai7aMq2hcxle/DPF3KfnNAi63GkrInklody1mIt/1QImW5uWC8'
    'QOfWuhTVJmax7OV6fxIkMbpi81/7Z0m/f6OzX2DITEe/3p2ITCNk5teqT2sk6k1cRIpXzDPSoURZA+cyE7iG7Ojx0Ie6KYGA4sz8'
    'k2XzpBuXcN94Eu/OwT/wZpNtdiLfaUE4Tc6goc3e7VVgmkCS3uyYo1g8713H5tXqUgytkdnkFrj0t1t4WTltUaFpEYcPjK22ivJj'
    'nrUdXYnhmzJSkb5lVKhykNAB46Ju6z4owoUunu/CLs6q/WfLWIYYCdn3nk5OQYCX2EdPX2Xj317PBfw56zDTS275BJyZ6ZlhGxoj'
    'BK6IoSsbYh8kTbFhmAtSQ1ekjpWDD2hI96gMdPVq8nseKZWf2n7/WA+xrFIeZnunr7E0qAu221LvX7QLmD5VoD+1evDw+hvciU8I'
    'rd9zLTehd4fGsX02qksQihFyy0pZIoRXSdNrLGCrlwvyLkdZi1uIOPK8qp9Fcs11pH70a6GmizsoGrkK4bA55E8usj1+aHYNAoC/'
    'YxeeG0Qqfd3uq/eVQyR1Qd8J2h8sFw8WSWfmOrr0t8wk3rO91tN6pDp4vUqU/ko2btcja/Mk0HuzBZWKMgQESt71ybJBRHqw7l9n'
    'tGtCwatWL9fM5MOYGJbahUsWgG56LtwEWwghckcuD7uWE46aSxF6BzFmc5QjQeYav+i4DCVa7oczvcBTbgkFSwCZ8jBmD5Tcfc3I'
    'nkWL6ty8+pYqPxnhuJKh9+yyOReyAmvI1qBqC7kj3pMmPN8wz2/WZTWfYddWGEdcmvzv8m8jedvw+8/4x/RPgVdyuttnaWnSnMBW'
    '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'
    '+Wiyk+gEjQAA'
)

def restaurant_event_preview_assets(script):
    # This listing is informational, not a reservation or live payment flow.
    before = '  function renderHome() {\n    renderServiceLinks();renderHomeLocation();'
    methods = r"""  function renderHomeEvent(){
    if($('home-events'))return;
    const main=button('','home-event-action',openRestaurantEvents);
    main.id='home-events';main.setAttribute('aria-haspopup','dialog');
    main.setAttribute('aria-label','Мероприятия: Новый год «A la Russ»');
    const mark=node('img');mark.alt='';mark.width=620;mark.height=297;mark.decoding='async';
    mark.src=__SUNPARK_EVENT_LOGO__;
    const caption=node('span','home-event-caption');
    caption.append(node('span','','31 декабря · Афиша и меню'),icon('caret-right'));
    main.append(mark,caption);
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
  function openEventPoster(){
    openPicker('Афиша и меню',panel=>{
      const view=node('div','event-poster-view');
      const actions=node('div','event-poster-controls');
      const scroll=node('div','event-poster-scroll');scroll.tabIndex=0;
      scroll.setAttribute('role','region');scroll.setAttribute('aria-label','Афиша и меню, прокрутка');
      const strip=node('div','event-poster-strip');
      for(const [i,[url,width,height]] of __SUNPARK_EVENT_POSTER__.entries()){
        const img=node('img');img.alt=i===0?'Афиша «Новый год A la Russ»':`Афиша и меню, часть ${i+1}`;
        img.width=width;img.height=height;img.decoding='async';if(i>0)img.loading='lazy';
        img.src=url;strip.append(img);
      }
      scroll.append(strip);
      const zoom=button('Увеличить','secondary-button',()=>{
        const fraction=scroll.scrollTop/Math.max(1,strip.offsetHeight);
        const large=scroll.classList.toggle('is-zoomed');
        zoom.setAttribute('aria-pressed',String(large));zoom.textContent=large?'Уместить':'Увеличить';
        scroll.scrollTop=fraction*strip.offsetHeight;scroll.scrollLeft=0;
      });
      zoom.setAttribute('aria-pressed','false');
      actions.append(button('К мероприятию','secondary-button',openRestaurantEvents),zoom);
      view.append(actions,scroll,node('p','event-poster-note','Прокрутите афишу вниз, чтобы посмотреть меню.'));
      panel.append(view);
    });
    $('picker-dialog').scrollTop=0;
  }

"""
    pages = [[f'{url}?v={sha}', width, height]
             for url, (width, height, sha, _encoded) in EVENT_POSTER_FILES.items()]
    methods = methods.replace('__SUNPARK_EVENT_LOGO__', json.dumps('data:image/webp;base64,' + EVENT_HOME_LOGO))
    after = methods.replace('__SUNPARK_EVENT_POSTER__', json.dumps(pages)) + before + 'renderHomeEvent();'
    if script.count(before) != 1:
        raise ValueError('Home event patch anchor changed')
    return script.replace(before, after, 1)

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
CLAUDE_STYLE = (APP_CSS[APP_LEGACY_FONT_CSS_LENGTH:] + "\n" + CLAUDE_EXTRA_CSS + '\n' + DISH_CSS + TOPPING_CSS + GUEST_CHAT_STYLE + TELEGRAM_CHAT_STYLE + SPACING_STYLE + RESTAURANT_EVENT_CSS).replace(LOGO_PATH, cache_url(LOGO_PATH))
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
