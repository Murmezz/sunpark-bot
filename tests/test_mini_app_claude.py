"""The visual experiment shares the app's assets, API and security policy."""
import base64
import sys
import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

from test_mini_app import AppHarness, app_request
from test_menu_preview import FakeResponse
from event_poster_assets import EVENT_POSTER_FILES
from mini_app_assets import APP_HTML, APP_CSS, APP_JS, APP_ICONS
from mini_app_claude import BOOTSTRAP_HASH, CLAUDE_FONT, CLAUDE_HTML, FONT_PATH, CLAUDE_LEAF, CLAUDE_STYLE, CLAUDE_SCRIPT, SCRIPT_PATH, VERSIONED_ASSETS


class ClaudeVariantTests(unittest.IsolatedAsyncioTestCase):
    async def request(self, path, method='GET'):
        with patch.dict(sys.modules, {'workers': NS(Response=FakeResponse)}):
            return await AppHarness().mini_app_http(app_request(path=path, method=method))

    async def test_variant_shares_logic_and_opts_into_refined_presentation(self):
        response = await self.request('/app-claude')
        self.assertEqual((response.status, response.body), (200, CLAUDE_HTML))
        self.assertIn('<title>SunPark · Разработка</title>', response.body)
        self.assertIn('<body data-design="refresh-20261120">', response.body)
        self.assertNotIn('data:image/webp', response.body)
        self.assertLess(len(response.body), 20000)
        self.assertEqual((await self.request('/app')).body, APP_HTML)
        self.assertEqual((await self.request('/app/style.css')).body, APP_CSS)
        self.assertEqual((await self.request('/app/app.js')).body, APP_JS)
        self.assertEqual((await self.request(SCRIPT_PATH)).body, CLAUDE_SCRIPT)
        self.assertIn('renderDishDetails', CLAUDE_SCRIPT)
        self.assertNotIn('renderDishDetails', APP_JS)
        self.assertIn('dish-nutrition-values', CLAUDE_HTML)

    async def test_variant_styles_and_security_headers(self):
        original = await self.request('/app')
        for path, body, mime in [('/app-claude/', CLAUDE_HTML, 'text/html'),
                                 ('/app-claude/style.css', CLAUDE_STYLE, 'text/css'),
                                 ('/app/icons/brand-wordmark.svg', APP_ICONS['brand-wordmark'], 'image/svg+xml')]:
            response = await self.request(path)
            self.assertEqual((response.status, response.body), (200, body))
            self.assertTrue(response.headers['content-type'].startswith(mime))
            policy = response.headers['content-security-policy']
            if path == '/app-claude/':
                self.assertIn(f"'sha256-{BOOTSTRAP_HASH}'", policy)
                policy = policy.replace(f"'sha256-{BOOTSTRAP_HASH}' ", '')
            self.assertEqual(policy, original.headers['content-security-policy'])
            for header in ('x-content-type-options', 'referrer-policy'):
                self.assertEqual(response.headers[header], original.headers[header])
        self.assertEqual(CLAUDE_STYLE.count('@font-face'), 1)

    async def test_versioned_assets_can_be_reused_on_the_next_launch(self):
        bodies = {FONT_PATH: CLAUDE_FONT, '/app-claude/style.css': CLAUDE_STYLE, SCRIPT_PATH: CLAUDE_SCRIPT,
                  '/app-claude/leaf.webp': CLAUDE_LEAF, '/app/icons/brand-wordmark.svg': APP_ICONS['brand-wordmark']}
        bodies.update({path:base64.b64decode(record[3]) for path,record in EVENT_POSTER_FILES.items()})
        for path, version in VERSIONED_ASSETS.items():
            url = f'{path}?v={version}'
            source = CLAUDE_STYLE if path == FONT_PATH else CLAUDE_SCRIPT if path.startswith('/app-claude/event-') else CLAUDE_HTML
            self.assertIn(url, source)
            response = await self.request(url)
            self.assertEqual((response.status, response.body), (200, bodies[path]))
            if path in EVENT_POSTER_FILES:
                self.assertEqual(response.headers['content-type'], 'image/webp')
                self.assertNotIn('content-disposition', response.headers)
            self.assertEqual(response.headers['cache-control'], 'public, max-age=31536000, immutable')
            self.assertEqual((await self.request(f'{path}?v=old')).headers['cache-control'], 'no-store')
        self.assertEqual((await self.request('/app-claude')).headers['cache-control'], 'no-store')

    async def test_dish_choices_come_before_portion_and_nutrition(self):
        html = (await self.request('/app-claude')).body
        ids = ('dish-section', 'dish-name', 'dish-options', 'dish-toppings',
               'dish-facts', 'dish-weight', 'dish-nutrition', 'dish-description', 'dish-add')
        self.assertEqual([html.index(f'id="{key}"') for key in ids],
                         sorted(html.index(f'id="{key}"') for key in ids))
        self.assertIn("$('dish-facts').hidden=weight.hidden&&box.hidden", CLAUDE_SCRIPT)
        self.assertIn('grid-template-columns: repeat(2, minmax(0,1fr))', CLAUDE_STYLE)
        self.assertNotIn('id="dish-facts"', APP_HTML)

    async def test_graphite_theme_is_scoped_to_the_preview(self):
        for color in ('--paper: #141414', '--surface: #1f1f1f',
                      '--bubble: #2b2b2b', '--green: #b9d99a'):
            self.assertIn(color, CLAUDE_STYLE)
            self.assertNotIn(color, APP_CSS)
        self.assertIn("refinedDesign?(dark?'#141414':'#f5f7f0'):(dark?'#101c18':'#f8f5eb')", CLAUDE_SCRIPT)
        self.assertIn('--paper: #f5f7f0', CLAUDE_STYLE)

    async def test_variant_does_not_add_an_api_or_shared_asset_copy(self):
        self.assertEqual((await self.request('/app-claude', 'POST')).status, 405)
        self.assertEqual((await self.request('/app-claude/missing')).status, 404)
        self.assertEqual((await self.request('/app-claude/app.js')).status, 404)
        unauthorized = await self.request('/api/app', 'POST')
        self.assertEqual(unauthorized.status, 401)
        self.assertEqual(unauthorized.headers['cache-control'], 'no-store')
        self.assertIsNone(await self.request('/app-claude-other'))
