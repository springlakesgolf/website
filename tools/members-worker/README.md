# Members area Worker

A Cloudflare Worker for springlakesgolf.com at launch. Built and tested, **not deployed**.
Deploying needs the club's own Cloudflare account and Cullen's yes.

## What it does
- Serves the built website from the Worker's own static assets.
- Keeps `/members/` and everything under it behind one shared members password. A correct
  password sets a signed cookie for 30 days (`__Host-slg_members`, HttpOnly, Secure,
  SameSite=Lax). Changing the password signs everyone out.
- Adds the club platform's security headers to every page (no framing by other sites, no
  content sniffing, HTTPS only, no camera, microphone or location).
- If either secret or the rate limit binding is missing, `/members/` answers 503. It never opens by mistake.
- Password tries are capped at 10 a minute per network address; the login form only takes a small form posted from this site.
- Paths are checked in one canonical spelling, so `/Members/`, `/%6dembers/`, `//members/`
  and `/assets/../members/` all get the password form.

## Why it serves the site itself (read before launch)
A Worker that only proxies GitHub Pages protects nothing: the github.io copy of
`/members/` stays open, and the website repo is public, so anything committed there is
published. So:
- At launch the Worker serves the site from `./site` (staged by `stage.sh`), and the
  domain points at the Worker, not at GitHub Pages.
- Member documents (2027 forms, calendar, menus, wine list) live in a private folder
  outside this repo. `stage.sh` copies them into `site/members/docs/` at deploy time.
  Never commit them.
- The GitHub Pages preview stays a staff preview with no member documents.

## Files
- `worker.js` the Worker. `worker.test.js` its tests (`node --test tools/members-worker/worker.test.js`, also run by `python3 tools/run_tests.py`).
- `wrangler.toml` deploy settings, no account id and no secrets (the repo is public).
- `stage.sh` copies the launch build into `./site` with the same allow-list GitHub Pages uses (`tools/publish.py`), plus the private member documents. It refuses a documents folder inside this repo.
- `dev.mjs` local harness, no Cloudflare account needed.

## Try it locally
```bash
MEMBERS_PASSWORD=some-test-password node tools/members-worker/dev.mjs
```
Open http://localhost:8787 (it proxies the staff preview). `/members/` shows the password
form. Leave `MEMBERS_PASSWORD` out to see the closed (503) page.

## Deploy at launch (Cullen's yes, club Cloudflare account)
1. Build the launch form: `LAUNCH` in `tools/build.py`, then `python3 tools/build.py`.
2. `tools/members-worker/stage.sh ~/path/to/private/member-documents` (or `--no-docs` for a first test deploy)
3. `cd tools/members-worker && npx wrangler login` (the club's Cloudflare account).
4. Secrets, once: `npx wrangler secret put MEMBERS_PASSWORD` and
   `npx wrangler secret put COOKIE_SECRET` (value from `openssl rand -hex 32`).
5. Check the `[[ratelimits]]` block against the current Workers rate limiting docs, then
   `npx wrangler deploy`. Test on the `*.workers.dev` address first: a member page, the
   password on a phone, a wrong password, `/members/sign-out`.
6. Cutover (separate yes): add the `routes` in `wrangler.toml` for `springlakesgolf.com`
   and `www`, per the Cutover section of `tools/LAUNCH-CHECKLIST.md`.

## Rollback
`npx wrangler rollback` returns to the previous Worker version. To take the site off the
Worker entirely, remove the routes (the domain then needs to point somewhere else, so
plan this with the cutover).

## Not covered
- Per member accounts: everyone shares one password. Change it each season.
- The CSP only blocks framing, plugins and base tag tricks. A full script and style
  policy needs a report only trial against the live site first.
