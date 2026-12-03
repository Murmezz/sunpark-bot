# SunPark Mini App — development integration

The requested concept is being integrated into the existing administrator-only Mini App at `/admin → Разработка → Sunpark`. The old interface remains available at `/app/legacy`; it is frozen from the live version, not regenerated from the changed UI.

Backup completed before editing:

- Source commit `f822404072b39c3bb556024c4ca53b1ffe66a703`.
- GitHub branch `backup/miniapp-before-full-concept-20261115` and annotated tag `miniapp-before-full-concept-20261115`.
- Live Worker version `0020f18b-4b87-4065-b89f-8cdc131f7db0`.
- Private full backup `/workspace/backups/sunpark-miniapp-before-concept-20261115.tar.gz`; SHA-256 `d8a54c01861fbbeac149a4c794b9b414acb3155156c6d9818e92569ae5dc8190`.
- Full D1 SQL export restored into an isolated SQLite database and passed integrity checking. No database rollback was performed. SQL/Worker raw backups contain private operational data and are kept outside Git.

Implementation scope: new UI with actual catalogue and current session/auth; automatic availability for wave/wake/hotel; full-payment checkout contract; prepaid restaurant preorder and staff QR/table workflow; existing restaurant/banquet messaging, team and events stay available. No guest wishes, wave-manager chat, manual approval, or guest cancellation/refund action.

There is no payment provider secret in the current Worker. Checkout must fail closed until `PAYMENT_PROVIDER_TOKEN` is configured; never manufacture paid bookings or active QR codes. Slots, room numbers and restaurant tables must come from configured inventory rather than the gallery's demonstrative data. Existing `MINIAPP_ADMIN_ONLY` remains enabled.

New records use the `miniapp_v2_` namespace. Migrations are additive; old tickets, messages and menu configuration are retained. The gallery remains the visual reference and feedback channel.

Baseline: 63 server tests pass. Chromium and Playwright are available for loopback fixture tests; no physical Telegram device is available. Closed administrator development is for that device review; no guest rollout is requested.

## Setup and rollback

Apply the two SQL migrations in filename order. They create only `miniapp_v2_*` tables, indexes and triggers; the second file seeds verified catalogue prices and known installations. It does **not** publish slots or invent room/table numbers. Reapplying is safe through `IF NOT EXISTS` and `INSERT OR IGNORE`.

In the administrator UI, open Messages → Management → Services and resources. Configure real room numbers with hotel rates, restaurant tables, staff Telegram IDs, stock and wave/wake slots. Slots sharing an installation or trainer cannot overlap. A slot's capacity is places for group rates and one booking for a private rate. Closing sales does not cancel an existing payment hold. Blocks cannot displace occupied bookings. Unblocking preserves the block record as inactive.

`PAYMENT_PROVIDER_TOKEN` must be a Cloudflare secret for a Telegram-supported RUB provider. Optional `PAYMENT_PROVIDER_DATA` is passed through to that provider. Provider-specific receipt/configuration requirements and a real test-mode payment need verification before enabling guest access. Current deployments retain the administrator-only gate. The callback's `paid` value never settles an order. Duplicate charge IDs are rejected, and capacity conflicts after a late payment enter `payment_review` for manager handling; no automatic refund is implemented.

Rules (`miniapp_v2_settings.rules`): hold length is a backend setting (default 900 seconds, no invented countdown shown); guest transfer and children's accommodation start disabled; restaurant lead time starts at zero. Transfers keep the original booking until one atomic update succeeds and currently support the same format/category and paid amount. Different-price transfers require a future settlement policy. No restaurant table is reserved in advance: the staff member chooses an available fitting table at arrival.

Restore code by deploying the backup tag or original Worker version. The legacy screen is available without a rollback. Additive v2 tables can remain when restoring old code. Do not restore the full SQL export over current operational data without a separately authorized database recovery; doing so would erase later work. The backup manifest includes the original D1 bookmark and module hashes.

## Verification

- 88 Python unit tests, including 25 booking/payment/seating tests with isolated SQLite and mocked Telegram calls.
- Chromium loopback browser tests at 320×640, 390×844 and 820×1024, both themes: wave/time drums, hotel date range and whole-period price, real-menu cart, prepaid restaurant flow, server-only payment confirmation, QR, seating/completion and inventory forms. No JavaScript errors.
- Fullscreen safe-area regression at widths 320, 393 and 820 with device/content top inset pairs 32+56, 44+64 and 0+0; legacy Mini App boots with its original navigation.
- Generated static bundle passes JS syntax checking; original frozen legacy constants match the backup source.

No physical Telegram device or real provider payment has been tested. This is a closed development publication for the owner's device review, not a guest release. Tests use local fixture inventory only. Browser QA photos are verified source photographs routed locally; no fixture code ships in the Worker.

## Closed development publication

Published 2026-11-15 at 20:15 UTC to `sunparkbot`, Worker version `e4d77a2e-6820-4dc9-9a80-7760df4b641f`, deployment `42ac076e-cb96-4edb-8d94-1f7d5f176968`. Runtime source: `508881720cd6af0aede1c2bbe30c31a6bf73f39d`. The content-only API upload preserved all 47 module paths (including existing runtime packages), compatibility settings, D1 binding and existing secrets. Uploaded source hashes match the tested files.

Applied 48 additive migration statements. Verification found 15 source-price rates and zero v2 orders, published slots, room records or restaurant tables. The existing ticket count stayed 18. No fixture records were inserted into D1.

The new and legacy HTML/JS/CSS endpoints return HTTP 200 and exactly match the tested bundles. Icons return 200; unauthenticated API access returns 401. Chromium also loaded the deployed shell successfully. Python HTTP checks use the descriptive `SunPark-Development-Verification/1.0` user agent because Cloudflare rejects default urllib clients on workers.dev ([Cloudflare error 1010](https://developers.cloudflare.com/support/troubleshooting/http-status-codes/cloudflare-1xxx-errors/error-1010/)). No security setting was changed. Authenticated business flows were checked on isolated local data; the owner's physical Telegram review remains outstanding.

GitHub Actions passed for the runtime commit: [Tests](https://github.com/Murmezz/sunpark-bot/actions/runs/43756666083). Source review: [draft PR #7](https://github.com/Murmezz/sunpark-bot/pull/7). Main branch remains at the backup commit.

## Phone responsive fix — 16 November 2026

The owner's 393×853-equivalent phone screenshot exposed overly wide fixed page gutters and the bottom bar meeting the last row of cards. The current app now uses a shared 12–18 px fluid gutter (13.75 px at 393 px), a wider fluid shell, viewport-aware home photos and a four-column layout for wide landscape phones. Forms, menu rails, cards, cart, QR and modals use the same available width.

Navigation clearance is measured from the rendered bottom bar, including both native inset families. Keyboard editing temporarily hides navigation, viewport changes are clamped to the actual window, and SDK inset properties back up missing CSS variables. The calendar's top edge now respects Telegram controls in landscape; chat also reserves the native top inset. Physical page zoom remains available.

Chromium and WebKit each passed 14 viewport profiles from 280 px wide phones through 1024 px tablets, both themes and twelve page/state checks per profile. A separate 393 px regression covers keyboard resize and rotation of the existing form. Results are in `artifacts/responsive/*-results.json`; fixture photos and screenshots stay outside tracked source. WebKit ran headlessly with missing Debian libraries extracted into the task user's browser cache, without changing system packages or app dependencies. This validates layout engines, not every physical phone.

The 88 server tests still pass. No booking rules, database, payment configuration, access gate or frozen legacy assets change. The pre-fix source is tagged `miniapp-before-responsive-20261116`; the prior Worker version is `e4d77a2e-6820-4dc9-9a80-7760df4b641f`.

Responsive assets were published on 2026-11-16 at 20:18 UTC from `571c5a25ce33507426414f0e1e8400eef922290a`, Worker version `4287ce09-81ba-46db-8bb6-052ba001f375`, deployment `1cdc9dac-5e47-437f-91db-fe57e418cea0`. Only `mini_app_assets.py` changed in the 47-module runtime. Live new and frozen legacy HTML/CSS/JS return 200 and match the tested source; unauthenticated API returns 401. [GitHub Actions passed](https://github.com/Murmezz/sunpark-bot/actions/runs/43948309554). No database operation or configuration mutation was performed for this UI fix.

## Whole botanical asset — 16 November 2026

The prior `monstera.webp` was cropped inside its source image, not only by layout. A generated complete-leaf transparent cutout replaces it in the current UI as `monstera-whole.webp` (512×512, 78,346 bytes). The visible alpha silhouette has clear margins on all four sides. The original generated PNG remains in `/workspace/generated_images/exec-a7c520da-efc2-41b6-a047-a5ce03d2fd8f.png`; production conversion preserves transparency. The old asset and frozen legacy module are unchanged. Header text and the leaf now occupy separate grid columns at all breakpoints. Responsive browser checks additionally reject leaf clipping and intersections with either title or subtitle.

The whole-leaf header was published on 2026-11-16 at 20:45 UTC from `7f2b1d2df52b4759016df6665a6e240238e87f56`, Worker version `02b9db6d-db01-4dc2-8e02-7f5de92f6c44`. Current HTML/CSS and legacy HTML return 200 and match source. Chromium and WebKit passed all 14 viewport profiles with the added leaf containment/no-text-overlap assertions; [CI passed](https://github.com/Murmezz/sunpark-bot/actions/runs/43952956438). The original cropped asset and legacy UI remain preserved under the backup tag.

## Restored decoration and loading motion — 17 November 2026

The owner explicitly requested the old `monstera.webp` image back. Its original bytes are restored as the current header asset, contained in the existing separate column. The complete-leaf alternative remains available in source. No new botanical image or unrelated redesign is introduced.

A shared branded bootstrap screen, foreground request loaders, skeleton placeholders, button waiting states, image waiting/failure states and short opacity-only transitions now cover the current app. They follow actual request lifetimes, use existing wordmark/type and Phosphor wave assets, never show invented percentages, and never delay cached navigation. Native reduced-motion preferences disable the motion. A request-scoped completion token prevents stale responses from clearing a newer screen's loader. Initial failures can retry; background chat/payment refreshes retain the existing data. Authentication, payment verification and idempotency are unchanged.

Product Design guidance was used for the existing selected UI and state consistency. Its saved-context preflight found no saved profile. The plugin's shared browser surface is not exposed in this chat; verification uses this repository's existing Chromium/WebKit headless runners, not a claim of a separate Product Design prototype/browser handoff. Canva assets are unnecessary for this code-level motion change.

Restored art and loading states were published on 2026-11-17 at 05:53 UTC from `e6b6722fc2313c38f787c8f6553b7dd9e8ed339e`, Worker version `193d81c4-f95e-4ea1-831a-c25742cfb34e`. Only `mini_app_assets.py` changed in the preserved 47-module runtime. Live current and legacy HTML/CSS/JS return 200 and match source; unauthenticated API returns 401. [CI passed](https://github.com/Murmezz/sunpark-bot/actions/runs/44027124986). No database or deployment binding was changed.


## Decorative edge placement — 17 November 2026

The original portrait decoration has an intrinsic straight crop at its right edge. Its natural proportions are retained, and that source edge now sits 10 CSS px beyond the viewport. A dedicated viewport-wide transparent wrapper clips only the decoration; it accounts for page gutters, Telegram side insets and a centered tablet shell. The app shell lets that wrapper reach the viewport. Header text keeps its own reserved column. This replaces the prior contained-picture placement requested to be corrected in the owner's phone review.

Responsive checks now assert the source edge is offscreen, the clipping wrapper ends exactly at the viewport, the image keeps its 2:3 aspect ratio, text stays clear and the document has no horizontal overflow. Existing page, modal, keyboard and rotation checks remain. Original picture bytes, JavaScript/loading behavior and frozen legacy assets are unchanged. The prior version is preserved under `miniapp-before-leaf-edge-20261117`; deployment and browser results are recorded with this change.

Chromium and WebKit each passed all 14 viewport profiles in both themes, including keyboard resize and rotation at 393 px. Published at 06:35 UTC from `60604b59a266119deb86ab532448ca228cba68be`, Worker version `b5a8807b-1ec1-4b61-b6c3-2acc07c3d7f3`. Only `mini_app_assets.py` changed in the preserved 47-module runtime. Current and legacy static endpoints return 200 and match source; unauthenticated API access returns 401. [CI passed](https://github.com/Murmezz/sunpark-bot/actions/runs/44032231477). No database or configuration operation was required.


The owner's follow-up increases the original botanical decoration by 12% at every breakpoint. Its clipping area extends upward by 8 px and fits the image's full height, while the right source edge remains 10 px offscreen. Chromium and WebKit passed the 280, 320, 393, 844 and 1024 px profiles in both themes, including the existing form/keyboard/rotation checks. The layout regression additionally verifies vertical containment in the decoration wrapper.


## Separate Клод тест variant — 17 November 2026

The supplied instruction is implemented as an additive `/app-claude` route, stylesheet wrapper and administrator Development button. The variant imports the existing generated HTML/CSS, changes only its stylesheet URL and title, and shares `/app/app.js`, icons and `/api/app`. No generated bundle was rebuilt or edited. The supplied visual layer required stronger selectors for home cards, their typography and group pills because the existing direction-grid and ID selectors otherwise overrode those properties. The current and frozen legacy bundles remain byte-identical to the pre-change deployed source.

Main contains only the five-file variant patch at `c19e23fc4ed99f25f0b6145fb6ab2b8f30da3e63`, based on its existing `f822404` tree. That tree predates the owner's current closed development UI. To avoid rolling that UI back, this specific automatic main build ran with temporary exact-commit guards, completed successfully, and the original build/deploy commands were restored and verified immediately afterward. The live publication is the tested additive integration on the current development tree at `b17daad95219c20ce93aa7e473da206d6499cec7`; no broader development merge into main was made. The established difference between the main tree and the active development publication therefore remains.

Published at 21:57 UTC, Worker version `509a8bf2-2437-42eb-90f1-4825b0ff1511`. The content-only upload preserves the existing 47 modules and changes `menu_preview.py` and `mini_app.py`, plus adds `mini_app_claude.py` as module 48. D1, secrets, access gate and business logic remain unchanged. All eight current/variant/legacy static endpoints return 200 and match tested source, with unauthenticated API access returning 401. Main passes 66 tests and the active development tree passes 91; both GitHub Actions runs pass. Chromium and WebKit pass home, restaurant, menu, dish dialog, hotel and inbox at 320, 390 and 820 px in both themes. Reports are in `artifacts/claude/`, and `tests/browser_claude_check.py` retains the local fixture flow.


## Shared quantities and SunPark identity — 18 November 2026

Menu rows now keep their add control and display a persistent minus/count/plus group after selection. The last minus removes a line; totals and controls update together in the menu, dish sheet and cart, including clearing and local draft restoration. Multiple options show an aggregate menu count and a per-option count in the sheet. Removing one option leaves the others intact. The existing 99-per-option limit and storage/authentication/payment identifiers remain unchanged. Hover feedback retains the green control background.

Visible app/bot labels, titles and service copy use SunPark. Existing cached Telegram display-name metadata migrates to the new spelling on the next administrator bootstrap; this operation sends no messages. The owner's supplied wordmark was cleaned with Image Gen, with the tagline and photographic background removed. Its transparent generated source is embedded in `sunpark-logo.svg`; the UI uses its alpha silhouette with the current theme ink on the home heading and startup loader. The alpha display filter suppresses negligible background residue, and the entire wordmark retains clear margins. The frozen legacy bundle remains byte-identical.

Published at 05:47 UTC, Worker version `d9a93cc5-75d3-4747-bc5d-529ce187d8c3`, from development source `b86715f9f0c705a17954f79fda5e935ba100a950`. All 48 runtime modules were retained, with eight changed source modules; no schema, payment setting or authentication boundary changed. The pre-change source is tagged `miniapp-before-cart-brand-20261118`. The matching main patch is `51d4f08dd7ccea958d68bd2796f622adacf27161`. Its automatic build used the existing exact-commit guard approach to preserve the active development layout; the original build/deploy commands were restored and verified after the successful build.

Both GitHub CI runs pass: 66 tests on main and 91 on the active development tree. Chromium and WebKit each pass eight combinations of app/variant, theme and widths 280/393 for add, remove-to-zero, option isolation, totals, reload persistence, the 99-item bound and clear-cart synchronization. Chromium additionally passes the existing responsive flow at 280, 393 and 844 px, including keyboard/rotation. Current, variant and frozen legacy static endpoints match the tested source, the logo returns 200, and unauthenticated API access returns 401. JSON reports are in `artifacts/cart-brand/`; screenshots stay local.


## Coherent Клод тест refinement — 20 November 2026

The owner rejected nearly identical font mockups and asked for a full product design improvement, informed by leading products. The current-run review captures 34 states of the active development app with fixture APIs and official category photos. Published Airbnb service/detail examples, Booking.com and Uber Eats App Store screenshots, and Apple design guidance inform the hierarchy, grouped dates and primary-action layout. This is reference research, not an authenticated competitor checkout audit. The screen-by-screen evidence, retained strengths, implemented fixes and limits are recorded in `artifacts/redesign/audit.json`; a self-contained local PDF pairs all 34 before/after states.

The opt-in `/app-claude` variant now uses locally embedded variable Golos Text with real Cyrillic weights, consistent type/spacing/surface tokens in both themes, clearly selected navigation and form controls. Long booking screens keep the actual price and primary action above the measured bottom navigation; their content reserves the measured dock height. Docks become normal-flow controls when the software keyboard opens. Booking steps, labelled hotel arrival/departure, distinct paid/pending states, visible receipt QR actions and guest-facing room copy improve the complete journey. Restaurant rows retain the same height and price position while quantity changes. Dish actions, cart, empty/error/loading states, inbox, chat and staff components share the visual system. Short landscape screens release the sticky menu back/category bars so they cannot block item controls in WebKit.

Only the variant opts into the new DOM presentation through a body data attribute; API calls, availability, pricing, payment verification, permissions and identifiers remain shared. `/app` HTML/CSS/logo/icons and the frozen legacy bundle are byte-identical to the pre-refresh source. The original enlarged botanical decoration retains its 10 px offscreen edge. No guest wishes, cancellation/refund action, wave-manager conversation or manager confirmation is introduced. No database, payment configuration or authentication setting is changed.

Validation covers unit tests; the complete booking, hotel, prepaid restaurant, QR/seating and occupied-inventory browser flow; quantity/option/persistence checks on both engines; responsive geometry, fixed-action hit testing, stable menu rows, safe areas, keyboard and rotation. Browser data are isolated fixtures. Device/Telegram chrome and keyboard behavior are emulated, so the owner's physical-device review remains useful; no full WCAG or real payment-provider certification is claimed.

Published on 20 November at 12:16 Moscow time, Worker version `02ebdc49-2244-42a2-b8d5-e8a755b61d58`, from tested development source `918f8f50bb1233208faecd03eef726ad076c6eb7`. The content-only upload retains all 48 runtime modules and replaces only `mini_app_assets.py` and `mini_app_claude.py`. Current, variant and frozen legacy endpoints match tested source; unauthenticated API access still returns 401. Source backup tag: `miniapp-before-design-refresh-20261120`.

The matching common presentation patch on main is `68b871f81f4209e1c49169fd8038096dd25f3d03`. Main's existing earlier booking/bootstrap tree was retained, and its automatic build used temporary guards for that exact commit to avoid rolling back the active development runtime. Build `b36b0afe-3a9c-45df-8a99-030ccda00492` succeeded; the original build/deploy commands were restored and verified, along with the unchanged new live version. Main and development GitHub tests pass (66 and 91 tests). The known main/live tree difference remains documented in main's integration artifact.

Chromium passes 14 responsive profiles from 280 px phones through 1024 px tablets, with the short-landscape profiles rechecked after the WebKit finding. WebKit passes 280, 320, 393, 844 and 1024 px, including keyboard/rotation, stable menu geometry and unobscured fixed actions. The full 320/390/820 px booking flow also verifies the dock price changes from 2,200 to 4,400 RUB and back with participant count. Reports and HTTP verification are in `artifacts/redesign/` and `artifacts/responsive/*refresh*.json`; all screenshots and the 20-page comparison PDF stay local for owner review.


## One development launch button — 20 November 2026

At the owner's request the Development chooser now exposes one Mini App button, `Разработка`, targeting the refreshed `/app-claude` route. The separate `SunPark`, `Клод тест` and previous-version launch buttons are removed; the return to the administration panel remains. Both earlier `/app` and frozen `/app/legacy` routes, all assets and their source backups remain intact. Existing Telegram messages refresh their keyboard when the administrator reopens the chooser; no unsolicited messages or history edits are sent.

Only `menu_preview.py` is replaced in the active 48-module runtime. Development and main retain their existing source-tree separation; the main mirror changes only the chooser and its existing regression expectation. Both unit suites pass, 91 and 66 tests. Source backup tag: `development-menu-before-single-button-20261120`. Publication details are in `artifacts/redesign/development-button-publication.json`.


## Touch menu and fixed navigation corrections — 21 November 2026

The owner's phone screenshots revealed retained dark quantity buttons, a strip of underlying dish content between the sticky return/category bars, and host movement affecting the apparent bottom navigation. A current-run touch browser reproduction confirms retained `:hover` backgrounds in both themes and a 2 px gap: the back button measured 46 px while the category offset assumed 48 px. The bottom bar itself remains CSS-fixed during document scrolling; native Telegram sheet dragging cannot be physically reproduced by a browser fixture.

The refreshed variant now applies quantity hover colour only to a fine pointer with hover support, while retaining press feedback and keyboard focus. Native touch highlight is suppressed on quantity controls. The return bar has a 48 px minimum, and a ResizeObserver supplies its actual height to the sticky category offset, keeping the shared opaque header stack sealed. The bottom navigation explicitly anchors to the viewport; root overscroll is suppressed. Supported Telegram clients disable host vertical-swipe minimisation (SDK 7.7+, capability checked), while normal document scrolling and the native close/back controls remain available. Older SDKs retain the existing fallback.

The fix is confined to `ui/app/redesign.css`, `ui/app/redesign.js` and their generated static bundle. The primary presentation, preserved legacy module, booking/payment APIs, single Development button and inventory rules are untouched. Regression evidence is in `artifacts/menu-chrome/`: touch release, exact sticky stack geometry, obstruction probes, bottom bounds over repeated scrolling, basket clearance, keyboard restore, desktop hover/focus and older-SDK fallback. Browser checks use isolated fixtures, not real guest data or physical-device certification.

Published at 14:49 Moscow time on 21 November, Worker version `5a5eb316-cfa1-4fa7-a904-7b2261ec2771`, tested development source `59eeeacc31db8142bc60e2930702a9e664fc0efd`. The one-module overlay retains all 48 runtime modules. Nine static endpoints match tested source, including both preserved versions; unauthenticated API access still returns 401. Backup tag: `miniapp-before-menu-chrome-fix-20261121`.

Chromium and WebKit each pass eight touch combinations (320, 393, 430, 844 px in both themes), plus desktop hover/keyboard focus and old-SDK fallback. Sticky gaps are zero in all portrait combinations. Existing responsive keyboard/rotation flows pass at 320, 393 and 844 px. Development and main unit suites and CI pass (91/66). The matching main patch is `43a3fb9d049fa0c4d998bb3c03f27e3bf5f30ac3`; its exact-commit guarded build `f6ab1ad1-8316-4344-84d5-fe250a774cff` succeeded, original build/deploy commands were restored and verified, and the active live version remains the tested development publication. Screenshots remain local; JSON evidence and HTTP checks are in `artifacts/menu-chrome/`.


On 21 November the owner reported that the WebView still stretched during edge swipes. Development now scrolls an internal container beneath the fixed navigation. A touch boundary handler stops outward vertical pans while allowing ordinary scrolling, horizontal gestures and nested controls. Returning from the cart, a dish dialog or a booking step restores the relevant content position. Chromium browser-dispatched swipes verify top and bottom limits and a stable navigation bar throughout the gesture. Chromium and WebKit also pass menu, booking, keyboard and rotation fixture checks.

Runtime `f06ee3d6-52f9-455c-a79e-f88fd5554dec` publishes the one-module asset update from `c85f9883b11f7522a03b1df599bec00189c95da2`. The common main patch is `c8a27c0f6e3e212de4a56ce6b7befb5f2e4a46db`. Backup tag `miniapp-before-independent-scroll-20261121` preserves the previous source.
The exact main commit built successfully with the temporary deployment guard, and the original build commands were restored. The active development version and static endpoints were verified after release. Both GitHub test runs passed.

## IDBI design review — 27 November 2026

Reviewed 36 states before and after applying the navigation, consistency, and asset-size principles in [the IDBI article](https://idbi.ru/blogs/blog/osnovnye-pravila-veb-dizayna). The refreshed route adds a search shortcut to the sticky menu header. Booking errors focus the first invalid field and associate the error description with it. The departure calendar starts at the first valid date after check-in, including across month boundaries. The original wordmark is reused as a compact alpha mask. The refreshed stylesheet drops the older embedded fonts and uses Golos Text for the time wheels and other controls. Stylesheet and logo response bodies total 252 KB, down from 998 KB before compression. Chromium and WebKit fixture checks cover scrolling, focus, both themes, narrow screens, and landscape. Booking and checkout flows use test data.

Published runtime `2d71e555-c14d-4248-835f-93b3bcec45dd` from `9aefd872db9eb092996cbc0057d6fffb6e526a59`, replacing only `mini_app_assets.py` and `mini_app_claude.py`. The previous source is tagged `miniapp-before-idbi-refinement-20261127`. The common main changes are in `d6978f1d389fa4e10fd007c38a75909515d4225e`. The temporary build guard was removed after build `9bb6b5eb-6b10-4110-8c95-747f97f9530c`, and automated checks verified the new active version and static responses. The development and main test runs passed.

## Startup and interface consistency — 28 November 2026

The owner chose the home screen on each launch. The refreshed HTML is 10 KB, down from 393 KB. The decorative WebP is 62 KB and keeps the original proportions. The styles, script, wordmark and leaf use content-versioned URLs with immutable caching. The HTML and API responses are served without caching. Persistent browser profiles in Chromium and WebKit both reopen on home with zero additional requests for the four versioned files and retain the local cart. Authorization and current booking information still use the server.

The bot records successful schema preparation in `config` under `bot_schema_version`. The next request reads current configuration without repeating the 22 preparation statements. Local SQL traces for bootstrap, wave availability and tickets fall from 26, 26 and 24 statements to 4, 4 and 2, respectively. An existing database prepares the schema once after publication. The cookie-free fixture checks retain Telegram authentication policy, and the live static assets and cache headers match the tested source.

Telegram clients with native BackButton support show one back control. The in-app controls serve older clients. Ordinary copy uses one ink color per theme, and adjacent cards share a 12 px gap. Accent, payment, validation and disabled states stay distinguishable. Navigation, narrow and landscape layouts, booking and preorders passed their browser checks.

Published runtime `a62a693b-78a4-48ef-b754-eaf48fc16ba6` from `1b8bb1cbaaa750248f3576915f5ac079ca1f39f9`. Replaced `entry.py`, `mini_app.py`, `mini_app_assets.py` and `mini_app_claude.py`. Backup tag `miniapp-before-startup-20261128` preserves the previous source. Main patch `a334c4c74644370c276b4250a1439b9a4179414e` passed its guarded build `c61156f4-f260-4531-b27d-f20aa1ca9d15`. Original build commands and the active runtime were verified after main was pushed.

## Faster development Mini App — 3 December 2026

The home shell starts its authenticated bootstrap during HTML parsing when Telegram provides signed launch data in the fragment. The SDK path handles other launches. Compact bootstrap sends current introductory rates and rules. Slots, room availability, final prices and payment still require fresh server reads. Restaurant menu preparation runs after visible home images finish, during idle time, or immediately on restaurant entry. The app skips speculative loads with Save-Data enabled. Published photo variants and the Golos font have versioned cacheable URLs on the app origin.

Three fresh Chromium profiles with the official Telegram SDK, a 390 × 844 viewport at DPR 3, 3 Mbit/s, configured network latency of 120 ms and an additional 350 ms per fixture API call produced these cold-load medians. Tappable home went from 1.49 to 1.12 seconds, all four home photos from 5.36 to 1.76 seconds, and wave formats from 398 to 100 ms. Warm home interaction was about 0.65 seconds in both versions. The four images selected at this density total 158,502 bytes. Chromium and WebKit verified the cache, navigation and cart. The restaurant call control shares a row with the title. Tariff descriptions have more room and a single available time value appears once.

Published from development commit `31ff96673e40df8c73f65baaa21713bb54a64401`. Worker version `fd1e25f3-3012-493f-a737-b56d0846f34f` received 100% in deployment `9049361f-c1d6-47f7-9064-eb6e14d3ec2a`. The previous source is tagged `miniapp-before-fast-sections-20261202`. Verified live static responses for the active and archived routes, all 16 photo assets, content hashes, cache headers and unauthorized API access. All 96 Python tests passed.
