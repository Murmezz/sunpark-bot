"""Opt-in SunPark interface refresh; the primary app keeps its existing style."""
import base64
import hashlib
import re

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
CLAUDE_SCRIPT = guest_chat_preview_assets(CLAUDE_SCRIPT)
VERSIONED_ASSETS = {
    FONT_PATH: asset_version(CLAUDE_FONT),
    LOGO_PATH: asset_version(APP_ICONS['brand-wordmark']),
    LEAF_PATH: asset_version(CLAUDE_LEAF),
    SCRIPT_PATH: asset_version(CLAUDE_SCRIPT),
}


def cache_url(path):
    return f'{path}?v={VERSIONED_ASSETS[path]}'

CLAUDE_EXTRA_CSS = APP_REDESIGN_CSS.replace(FONT_PATH, cache_url(FONT_PATH))
CLAUDE_STYLE = (APP_CSS[APP_LEGACY_FONT_CSS_LENGTH:] + "\n" + CLAUDE_EXTRA_CSS + '\n' + DISH_CSS + TOPPING_CSS + GUEST_CHAT_STYLE).replace(LOGO_PATH, cache_url(LOGO_PATH))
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
