"""Opt-in SunPark interface refresh; the primary app keeps its existing style."""
import base64
import hashlib
import re

from mini_app_assets import (
    APP_CSS, APP_HTML, APP_ICONS, APP_JS, APP_LEGACY_FONT_CSS_LENGTH,
    APP_REDESIGN_CSS, APP_REDESIGN_LEAF_B64,
)


def asset_version(body):
    return hashlib.sha256(body.encode() if isinstance(body, str) else body).hexdigest()[:16]


CLAUDE_LEAF = base64.b64decode(APP_REDESIGN_LEAF_B64)
LOGO_PATH = '/app/icons/brand-wordmark.svg'
STYLE_PATH = '/app-claude/style.css'
LEAF_PATH = '/app-claude/leaf.webp'
SCRIPT_PATH = '/app/app.js'
VERSIONED_ASSETS = {
    LOGO_PATH: asset_version(APP_ICONS['brand-wordmark']),
    LEAF_PATH: asset_version(CLAUDE_LEAF),
    SCRIPT_PATH: asset_version(APP_JS),
}


def cache_url(path):
    return f'{path}?v={VERSIONED_ASSETS[path]}'

CLAUDE_EXTRA_CSS = APP_REDESIGN_CSS
CLAUDE_STYLE = (APP_CSS[APP_LEGACY_FONT_CSS_LENGTH:] + "\n" + CLAUDE_EXTRA_CSS).replace(LOGO_PATH, cache_url(LOGO_PATH))
VERSIONED_ASSETS[STYLE_PATH] = asset_version(CLAUDE_STYLE)
CLAUDE_HTML = re.sub(
    r'src="data:image/webp;base64,[^"]+"',
    f'src="{cache_url(LEAF_PATH)}" width="352" height="528" decoding="async"',
    APP_HTML,
    count=1,
)
CLAUDE_HTML = (
    CLAUDE_HTML.replace('/app/style.css', cache_url(STYLE_PATH))
    .replace(SCRIPT_PATH, cache_url(SCRIPT_PATH))
    .replace('/app/logo.svg', cache_url(LOGO_PATH))
    .replace('<title>SunPark</title>', '<title>SunPark · Разработка</title>')
    .replace('<body>', '<body data-design="refresh-20261120">', 1)
)
