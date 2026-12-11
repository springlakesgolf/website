# springlakesgolf.com rebuild

Static site that replaces the Lightspeed WordPress site after the 2026 season.
Page folders match the live URLs so no links break.

- Source design: `~/Downloads/Marketing & Promotions/springlakes-site/` (June 2026)
- Rebuild: `python3 tools/build.py` (copies the June pages into live URL folders, applies brand/content fixes)
- Photos: the 2026 photo set lives in `tools/photos/` and is laid over the June images on every rebuild. See `PHOTO-REFRESH.md`. On the PC (no June source folder): `python tools/photos/photos.py`
- Launch form: one setting, `LAUNCH` at the top of `tools/build.py`. `"soft"` (the default) builds what goes live first: the flying heron, and only the members area pieces switched on in `MEMBER_PIECES` just below it (restaurant reservations are off). To flip to the full launch on the logo release date, change it to `LAUNCH = "full"` and run `python3 tools/build.py`. `SLG_LAUNCH=full python3 tools/build.py` builds the other form once without changing the file (the build prints which form it made; a leftover `SLG_LAUNCH` in the shell wins over the file, so unset it). Each members area piece goes live by setting its own line to `True`.
- Shop (Braeden, 2026-12-11): `SHOP_LIVE = True` in `tools/build.py` shows Shop in the top menu, phone menu and footer in both forms. Every link opens the `/shop/` page; only its gold button goes to the Shopify store (`SHOP_URL`). Set `SHOP_LIVE = False` if the store is still behind its Shopify password when the site goes live.
- League hub (members page): each league opens its own page in the club app. `APP_URL` and `LEAGUES` sit at the top of `tools/build.py`. Each spring, copy every league's new event code from its Event Portal page in the app into `LEAGUES` and rebuild; a league with `None` opens the app's "Enter your event code" page. `python3 tools/check_leagues.py` then confirms each code opens its league in the live app. When the app moves to its club address, change `APP_URL`.
- Tests: `python3 tools/run_tests.py` runs every Python and JS test in `tools/` (each `test_*.py` and `*.test.js`, JS needs node) and exits 1 if any fails; `python3 tools/run_tests.py dining` runs only the files whose path contains a word. `python3 -m unittest tools/test_build.py` on its own builds both forms in temporary folders and checks them (soft: no standing heron file).
- Local preview: `.claude/launch.json` (port 8742 on the Mac, 8743 on the PC)

Preview build: noindex, forms inert, member documents left out.
