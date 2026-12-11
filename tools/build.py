"""Turn the June 2026 redesign into a review build with the live site's URLs."""
import html, json, os, re, shutil, struct, sys
from pathlib import Path

SRC = Path.home()/"Downloads/Marketing & Promotions/springlakes-site"
OUT = Path(__file__).resolve().parents[1]  # the checkout this script sits in (worktree-safe)

# ---- Launch form (Braeden, 2026-11-20). THE ONE SETTING: "soft" or "full".
# soft: what goes live first. No Shop links (top menu, footer, home band), the flying heron in place of the
#       standing heron (the new logo is not released yet), and only the member pieces switched on below.
# full: the Shop link and the standing heron. Flip LAUNCH to "full" on the logo release date and rebuild.
# SLG_LAUNCH=full python3 tools/build.py builds the other form once without changing this line.
LAUNCH = os.environ.get("SLG_LAUNCH", "soft")
assert LAUNCH in ("soft", "full"), ("SLG_LAUNCH", LAUNCH)
SOFT = LAUNCH == "soft"
HIDE_MEMBER_EVENTS = SOFT  # Cullen 2026-12-08: the lite (soft) form keeps member events private: no events section on /members/, no #events links
# Unfinished members area pieces, one line each: True shows it, False hides it. They apply in both forms,
# so each piece goes live when it is ready, not with the logo.
MEMBER_PIECES = {
    "reservations": False,   # Reserve a table on Dining, plus /food-beverage/cancel/ and the /dining-staff/ iPad page.
                             # Off until Laura's settings are real (tools/dining/README.md).
    "event_inquiry": True,   # "Plan your event with us" form in Member events (posts to INQUIRY_EXEC as form "events").
                             # Off shows a call-the-clubhouse line instead.
    "renewal_form": True,    # the renewal form under "Renew your membership" (posts to INQUIRY_EXEC as form "renewal"). Off keeps the dates and
                             # a call-the-clubhouse line.
}
# Online pro shop (Braeden on Slack, 2026-12-11: "shopify is updated ... just on the website"). This replaces the
# 2026-11-20 soft launch call (no Shop until the logo release): True puts Shop in the top menu, phone menu and footer,
# all leading to the /shop/ page, whose button opens the Shopify store (SHOP_URL below). Applies in both forms.
# Set it to False if the store is still behind its Shopify password when the site goes live.
SHOP_LIVE = True

# Link preview card (og: tags) on every built page, so a shared link shows the page's title, description and
# a photo. Facebook, iMessage and the rest need absolute https addresses, so SITE_URL is where this build is
# served: the GitHub Pages staff preview now. At launch change this one line to "https://springlakesgolf.com".
SITE_URL = "https://springlakesgolf.github.io/website"
# Public (launch) build, for the domain: SLG_PUBLIC=1 python3 tools/build.py. It drops the noindex meta, the
# Staff preview pill and edit-mode.js, writes a robots.txt that allows and names the sitemap plus a sitemap.xml,
# and points og:url at the final domain (SLG_SITE_URL overrides it). Unset, the staff preview build is unchanged.
# tools/test_launch_build.py checks a public build.
PUBLIC = os.environ.get("SLG_PUBLIC") == "1"
if PUBLIC: SITE_URL = os.environ.get("SLG_SITE_URL", "https://springlakesgolf.com")
OG_IMAGE = "assets/img/hero-aerial.jpg"
# Link cards travel further than the page, so a page whose own description reads like an advert gets a neutral
# card line here (dining is for members and their guests, not advertised to the public).
OG_DESCRIPTION = {"food-beverage": "The Spring Lakes clubhouse is for members and their guests. Social membership is by inquiry."}  # the home page aerial, 2000 x 1126 JPG (every app reads JPG; not all read WebP)

# League hub on the members page goes straight into the club app, not Golf Genius (Cullen, 2026-11-21).
# APP_URL is the app's address: change this one line when the app moves to its club address.
# Each league opens its own page in the app (next round, sign up, who is playing, results) by its event code,
# shown on the event's Event Portal page in the app. Every season is a new event with a new code, so update the
# codes here each spring. A league with no code yet (None) opens the app's "Enter your event code" page.
APP_URL = "https://springlakes-demo.vercel.app"
LEAGUES = [  # 2027 season
    ("Ladies League", "WCZ7ZX"),          # Ladies League 2027
    ("Saturday Men’s League", None),      # not set up in the app yet
    ("Keenagers", "6WMZRV"),              # Keenagers 2027
]

SLUG = {  # June file -> live URL folder ('' = home)
    "index.html": "", "golf.html": "golf", "golf-academy.html": "golf-academy",
    "golf-camps.html": "golf-camps", "memberships.html": "memberships",
    "members.html": "members", "events.html": "events-spring-lakes",
    "dining.html": "food-beverage", "course-gallery.html": "course-gallery",
    "contact.html": "contact-us",
}
# member-only or pricing documents never go on a public preview
PRIVATE_DOCS = {"2026-JI-Renewal.pdf", "2026-Junior-Renewal.pdf",
                "2026-Member-Calendar.pdf", "2026-Renewal-Form.pdf",
                # review 2026-10-16 item 4: menu prices advertise the restaurant; they go to /members/ behind the password at launch
                "Restaurant-Menu.pdf", "Wine-List.pdf"}
# winter lessons are no longer offered (Braeden, 2026-10-16, E4/E5)
RETIRED_DOCS = {"Winter-Lessons-Rhys.pdf", "Winter-Programming-Braeden.pdf"}

PREVIEW_HEAD = ('<meta name="robots" content="noindex,nofollow">'
  '<style>.preview-pill{position:fixed;left:12px;bottom:12px;z-index:9999;background:#B89A2D;color:#323C60;'
  'font:600 11px/1 Montserrat,sans-serif;letter-spacing:.12em;text-transform:uppercase;padding:9px 12px;'
  'border-radius:4px;box-shadow:0 2px 10px rgba(0,0,0,.25)}.preview-note{background:#f6f1e3;border-left:3px solid #B89A2D;'
  'padding:12px 16px;margin:0 0 24px;font-size:.92rem;color:#323C60}</style>')
PREVIEW_PILL = '<div class="preview-pill" aria-hidden="true">Staff preview</div>'
if PUBLIC: PREVIEW_HEAD, PREVIEW_PILL = PREVIEW_HEAD.replace('<meta name="robots" content="noindex,nofollow">', ""), ""
# "Suggest an edit" mode: Apps Script URL from tools/edit-mode/config.json,
# or SLG_EDIT_EXEC to point a test build at a mock
EDIT_DIR = OUT/"tools/edit-mode"

# text edits opened as PRs by the staff-edits Action (W2), one file per sheet row; replayed after
# the fixes below so a rebuild keeps them. Delete a file once the June source has the change.
STAFF_EDITS = EDIT_DIR/"staff-edits"

def staff_edits(page, s):
    for p in sorted(STAFF_EDITS.glob("E*.json"), key=lambda p: int(p.stem[1:])):
        e = json.loads(p.read_text())
        if e["file"] != page: continue
        for c in e["changes"]:
            if s.count(c["find"]) == 1: s = s.replace(c["find"], c["replace"])
            elif c["replace"] not in s:
                raise SystemExit(f"{p.name}: its old text is no longer on {page}; redo the edit or delete the file")
    return s

def edit_exec():
    if os.environ.get("SLG_EDIT_EXEC"): return os.environ["SLG_EDIT_EXEC"]
    cfg = EDIT_DIR/"config.json"
    return json.loads(cfg.read_text()).get("exec") if cfg.exists() else None

# "Reserve a table" panel on the Dining page: Apps Script URL from
# tools/dining/config.json, or SLG_DINING_EXEC to point a test build at a mock.
# With neither set, the panel is not built or injected.
DINING_DIR = OUT/"tools/dining"

def dining_exec():
    # A mock build passes SLG_DINING_EXEC. config.json is what ships, so it can never
    # point at a local or plain http address. MEMBER_PIECES["reservations"] False builds no panel at all.
    if not MEMBER_PIECES["reservations"]: return None
    if os.environ.get("SLG_DINING_EXEC"): return os.environ["SLG_DINING_EXEC"]
    cfg = DINING_DIR/"config.json"
    url = json.loads(cfg.read_text()).get("exec") if cfg.exists() else None
    if url and (url.lower().startswith("http:") or "localhost" in url.lower()):
        raise SystemExit("tools/dining/config.json exec must be the live https address, not http or localhost "
                         "(use SLG_DINING_EXEC for a mock build)")
    return url

def nodash(name):
    t = (DINING_DIR/name).read_text()
    for bad in ("—", "–"):
        assert bad not in t, (name, bad)
    return t

# Google Forms the site links to (staff edits E6 and E8), built by tools/forms/build_forms.gs.
# Until a link is in tools/forms/config.json the page keeps its phone or inquiry fallback.
FORMS = OUT/"tools/forms/config.json"

def forms():
    return json.loads(FORMS.read_text()) if FORMS.exists() else {}

# Every website inquiry form (membership, events, renewal, contact) posts to this one Apps Script, the
# same endpoint as springlakesgolf.github.io/membership (staff edit E7). Its code is doPost in
# tools/forms/build_forms.gs: the hidden "form" field names the form and each one gets its own sheet tab.
# Go-live audit 2026-12-07, website blocker 2. tools/test_forms_wire.py checks no form points anywhere else.
INQUIRY_EXEC = "https://script.google.com/macros/s/AKfycbztt-0KQKXHHbw0jHFwxzUqiNxbCPboNhR5qOKorbzOHpJEfpjUCQMus26GyOLJExzv/exec"

def wired_form(kind, hp_id):
    """Attributes and hidden fields that put a form on INQUIRY_EXEC: data-live (so the site.js preview stub
    leaves it alone), the endpoint, the "form" field naming it, and the "website" honeypot."""
    return (f' data-live data-exec="{INQUIRY_EXEC}"><input type="hidden" name="form" value="{kind}">'
            f'<div class="hp" aria-hidden="true"><label for="{hp_id}">Website</label>'
            f'<input name="website" id="{hp_id}" type="text" tabindex="-1" autocomplete="off"></div>')

# members page "This Week" band: 7-day ECCC forecast and the latest club
# Mailchimp campaigns, both rendered by tools/members/weather.js; the emails come
# from assets/data/club-emails.json, refreshed hourly by a GitHub Action
sys.path.insert(0, str(OUT/"tools/members"))
import club_emails

# 2026 photos (Rich Nixx Media): the web files live in tools/photos/img and are laid over the June
# images on every build, so a rebuild keeps them. Picks, crops and alt text: tools/photos/photos.py
sys.path.insert(0, str(OUT/"tools/photos"))
import photos
import candidates  # photo picker: the photos that fit each image slot (staff edit mode)

# Motion clips (Cullen, 2026-11-30): a short muted loop laid over a photo slot. The photo stays underneath, so
# it is still the alt text, the poster while the clip loads, and all a visitor sees with reduced motion on.
# Each line: photo slot (its data-photo name) -> clip file in tools/motion. Delete a line to go back to the still.
# Same in both launch forms. No boomerang (Cullen, 2026-11-30): each clip plays forward once, no sound, and holds its
# last frame; never loop a reversed copy. Hero: the full 5 s render. Island green: its first 3 s (the camera turns after that).
# Encoded at 1080p (Lanczos plus light sharpening, CRF 22) from the 16 Mbps Higgsfield originals; the renders are 720p.
# Each clip also gets a small per-channel colour lift fitted to its poster photo, so the hand-off from photo to clip
# does not darken (2026-11-30). A Real-ESRGAN upscale was tried and not used: crisper edges, painted grass.
MOTION = {
    "home:hero-aerial": "hero-aerial.mp4",
    "home:g18": "island-green.mp4",
}
MOTION_CSS = (".figure-frame.has-motion{position:relative}video.motion{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;"
              "object-position:var(--pos,50% 50%);pointer-events:none}"
              "@media(max-width:700px){video.motion{object-position:var(--pos-m,var(--pos,50% 50%))}}"
              "@media(prefers-reduced-motion:reduce){video.motion{display:none}}\n"
              ".about-video::before,.about-video::after{content:none}\n")  # no navy scrims over the island green (design review 2026-12-03)
# Clips below the fold start when half of them scrolls into view, not at page load, so a visitor sees the move
# instead of a clip that already finished (2026-11-30). Still forward only, once, holding the last frame; nothing plays
# with reduced motion on. Without IntersectionObserver the clip just plays.
MOTION_ON_VIEW = {"home:g18"}
MOTION_JS = ("\n(function(){var vs=document.querySelectorAll('video.motion[data-play=\"visible\"]');if(!vs.length)return;"
             "if(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches)return;"
             "var go=function(v){var p=v.play();if(p&&p.catch)p.catch(function(){})};"
             "if(!('IntersectionObserver' in window)){vs.forEach(go);return}"
             "var o=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){o.unobserve(e.target);go(e.target)}})},{threshold:.5});"
             "vs.forEach(function(v){o.observe(v)})})();\n")

def motion(slug, s, prefix):
    """Put each MOTION clip for this page right after its photo, inside the same frame."""
    page = slug or "home"
    for slot, clip in MOTION.items():
        if not slot.startswith(page + ":"): continue
        assert (OUT/"tools/motion"/clip).exists(), ("motion clip missing", clip)
        m = re.search(r'<img [^>]*data-photo="' + re.escape(slot) + r'"[^>]*>', s)
        assert m, ("motion slot", slot)
        img = m.group(0)
        poster = re.search(r'src="([^"]*)"', img).group(1)
        style = re.search(r'style="([^"]*)"', img)
        start = ('data-play="visible" preload="auto"' if slot in MOTION_ON_VIEW else 'autoplay preload="metadata"')
        video = (f'<video class="motion" src="{prefix}assets/video/{clip}" poster="{poster}" muted {start} playsinline '
                 f'aria-hidden="true" tabindex="-1"' + (f' style="{style.group(1)}"' if style else "") + '></video>')
        s = s[:m.end()] + video + s[m.end():]
        # the frame that holds the photo becomes the positioning box for the clip
        i = s.rfind("<div ", 0, m.start())
        j = s.find(">", i)
        tag = s[i:j]
        tag = tag.replace('class="', 'class="has-motion ', 1) if 'class="' in tag else tag + ' class="has-motion"'
        s = s[:i] + tag + s[j:]
    return s

def install_motion():
    clips = sorted(set(MOTION.values()))
    if not clips: return
    (OUT/"assets/video").mkdir(parents=True, exist_ok=True)
    for c in clips:
        shutil.copy(OUT/"tools/motion"/c, OUT/"assets/video"/c)

def club_items(mails, week):
    # newest first, with the week at a glance tagged where it falls by date
    items = [dict(m, week=False) for m in mails]
    if week: items.append(dict(week, week=True))
    return sorted(items, key=lambda m: m["date"], reverse=True)

def this_week(mails, week):
    # option A (Cullen, 2026-11-01, E11): the latest club email shown right in the page, the recent ones beside it to
    # switch between and club hours under them; weather.js swaps in the hourly-refreshed list.
    # The 7-day forecast runs as a strip along the bottom of the band, days side by side, and the email
    # stretches to the sidebar's height, so there is no empty space under it (Cullen, 2026-11-21)
    items = club_items(mails, week)
    TAG = '<span class="mc-tag">Week at a glance</span>'
    li = "".join(f'<li><button type="button" data-link="{html.escape(m["link"])}" aria-current="{"true" if i == 0 else "false"}">'
                 f'<span class="mc-date">{m["label"]}</span><span class="mc-title">{html.escape(m["title"])}</span>'
                 f'{TAG if m["week"] else ""}</button></li>' for i, m in enumerate(items))
    first = items[0] if items else None
    news = (f'<div id="mc-col"><div class="mc-frame"><iframe id="mc-frame" src="{html.escape(first["link"])}" '
            f'title="Club email: {html.escape(first["title"])}" loading="lazy"></iframe></div>'
            f'<a id="mc-open" class="mc-all" href="{html.escape(first["link"])}" target="_blank" rel="noopener">Open this email in a new tab</a></div>') if first else ""
    pick = (f'<div id="mc-pick"><h3>Recent emails</h3><ul id="mc-list" class="mc-list">{li}</ul>'
            f'<a class="mc-all" href="{club_emails.HOME}" target="_blank" rel="noopener">See all club emails</a></div>') if first else ""
    side = (f'<aside id="side-col" class="news-side">{pick}<div id="hours-wrap" hidden><h3>Club hours</h3>'
            '<div id="hours-box" class="hr-list" data-scope="members" aria-live="polite"></div></div></aside>')
    wx = ('<div id="wx-col" class="wx-strip"><h3>7-day forecast</h3><div id="wx-days" class="wx-days" aria-busy="true" aria-live="polite"></div>'
          '<p class="wx-src">Forecast for the Markham area. Data Source: Environment and Climate Change Canada.</p></div>')
    return ('<section id="this-week" class="news-band"><div class="container">'
      '<span class="eyebrow">From the Club</span><h2>Club news</h2>'
      f'<div class="week-grid{"" if first else " one"}">{news}{side}</div>{wx}</div></section>')

# tee times first on the members page (E13); the header button jumps here
TEE_BAND = ('<section id="book" class="tee-band"><div class="container"><div><span class="eyebrow">Tee Times</span><h2>Book a tee time</h2>'
  '<p>All three courses, the live tee sheet and your member rates, with your Chronogolf member login. Trouble booking? '
  'Call the pro shop at <a href="tel:9056403633">905-640-3633</a>.</p></div><div class="tee-btns">'
  '<a class="btn btn-gold tee-link" href="https://chronogolf.com/club/18694" target="_blank" rel="noopener">Book a tee time</a>'
  '<a class="btn btn-ghost-navy" href="#leagues">Sign up for leagues</a></div></div></section>')

# events and functions are for members only (Cullen, 2026-10-28, E12): the Events page content moves here
MEMBER_EVENTS = (
  '<section id="events" class="bg-cream"><div class="container"><div class="section-head center"><span class="eyebrow reveal">Events and Functions</span>'
  '<h2 class="reveal d1">Host your event at the club</h2><p class="reveal d2">Corporate days, golf tournaments and celebrations of every size, '
  'with versatile spaces and a team that handles the details. Every event inquiry is handled personally, from the first idea to the day itself.</p></div>'
  '<div class="card-grid two"><article class="course-card reveal"><div class="course-art"><img src="../assets/img/g12.webp" alt=""></div>'
  '<div class="course-body"><h3 style="font-size:1.6rem">Corporate and golf days</h3><p>Adaptable spaces and three championship courses make for a seamless corporate outing or tournament.</p></div></article>'
  '<article class="course-card reveal d2"><div class="course-art"><img src="../assets/img/g28.webp" alt=""></div>'
  '<div class="course-body"><h3 style="font-size:1.6rem">Social celebrations</h3><p>Birthdays, anniversaries and gatherings of every size, with food and service handled by our team.</p></div></article></div>'
  '<!--event-inquiry--><div class="ev-form"><h3 id="event-inquiry">Plan your event with us</h3><p>Tell us what you have in mind and we will put together the right space, menu and quote for your occasion.</p>'
  '<form class="inquiry-form" id="event-form" data-subject="Spring Lakes member event inquiry"' + wired_form("events", "ev-w") +
  '<div class="field"><label for="ev-n">Name</label><input name="name" id="ev-n" type="text" autocomplete="name" required></div>'
  '<div class="field"><label for="ev-e">Email</label><input name="email" id="ev-e" type="email" autocomplete="email" required></div>'
  '<div class="field"><label for="ev-p">Phone</label><input name="phone" id="ev-p" type="tel" autocomplete="tel"></div>'
  '<div class="field"><label for="ev-m">Message</label><textarea name="message" id="ev-m"></textarea></div>'
  '<button class="btn btn-gold" type="submit">Send inquiry</button><p class="form-note note" style="display:none"></p></form></div><!--/event-inquiry--></div></section>')
# MEMBER_PIECES["event_inquiry"] False: the form gives way to this line
EVENT_CALL = ('<div class="ev-form"><h3 id="event-inquiry">Plan your event with us</h3><p>Tell us what you have in mind. '
  'Call the clubhouse at <a href="tel:9056403633">905-640-3633</a> and our team will put together the right space, menu and quote for your occasion.</p></div>')

def member_events():
    if MEMBER_PIECES["event_inquiry"]: return MEMBER_EVENTS.replace("<!--event-inquiry-->", "").replace("<!--/event-inquiry-->", "")
    return re.sub(r"<!--event-inquiry-->.*?<!--/event-inquiry-->", lambda m: EVENT_CALL, MEMBER_EVENTS, flags=re.S)

# Club Events (Braeden, 2026-11-20): every 2027 event in one list at the top of the events section.
# Baked from tools/members/events.json so the list shows with no script; content.js swaps in the
# Events tab of the "Spring Lakes Website" sheet once the Apps Script sends it. Same markup as
# eventsHTML in tools/members/content.js (test_events.py checks they match). No fees: a row says
# "Details to come" until Braeden's Event Book confirms it.
EVENTS_SEED = OUT/"tools/members/events.json"
EVENT_PILL = {"Sign-up open": "evh-open", "Opens soon": "evh-soon", "Details to come": "evh-later"}

def esc(v):
    # a numeric zero (0, 0.0) is a real value and stays "0"; None, False and other empties stay ""
    keep_zero = isinstance(v, (int, float)) and not isinstance(v, bool) and v == 0
    return (str(v) if keep_zero else str(v or "")).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

def https(v):
    v = str(v or "").strip()
    return v if re.fullmatch(r"https://[^\s\"'<>]+", v) else ""

def events_html(rows):
    if not rows: return '<li class="evh-empty">The 2027 calendar is on its way.</li>'
    out = []
    for x in rows:
        status = x.get("status") if x.get("status") in EVENT_PILL else "Details to come"
        link, photo = https(x.get("link")), https(x.get("photo"))
        out.append(f'<li class="evh-item{" has-photo" if photo else ""}">'
          + (f'<img class="evh-photo" src="{esc(photo)}" width="{EVH_PHOTO[0]}" height="{EVH_PHOTO[1]}" alt="" loading="lazy">' if photo else "")
          + f'<div class="evh-when">{esc(x.get("date") or "Date to come")}</div>'
          + f'<div class="evh-main"><h3 class="evh-name">{esc(x.get("name"))}</h3>'
          + f'<div class="evh-course">{esc(x.get("course") or "Course to come")}</div></div>'
          + f'<div class="evh-act"><span class="evh-pill {EVENT_PILL[status]}">{esc(status)}</span>'
          + (f'<a class="btn btn-navy evh-btn" href="{esc(link)}" target="_blank" rel="noopener">Sign up</a>' if status == "Sign-up open" and link else "")
          + "</div></li>")
    return "".join(out)

def club_events():
    rows = [r for r in json.loads(EVENTS_SEED.read_text()) if str(r.get("name") or "").strip() and r.get("show", "Yes") != "No"]
    return ('<div class="evh"><div class="section-head center"><span class="eyebrow reveal">2027 Season</span>'
      '<h2 class="reveal d1">Club Events</h2><p class="reveal d2">Every club event in one place. Dates and details are confirmed '
      'as each event opens, and sign-up links appear here when registration opens.</p></div>'
      f'<ul id="events-box" class="evh-list" aria-live="polite">{events_html(rows)}</ul></div>')

def lost_found():
    # members report what they lost; reception sees the reports, and no items are listed here (staff edit E8)
    url = forms().get("lost")
    btn = (f'<div class="reveal d3" style="margin-top:1.4rem"><a class="btn btn-gold" href="{html.escape(url)}" target="_blank" rel="noopener">'
           'Report a lost item</a></div>') if url else ""
    how = "Tell us what you lost and where you last had it" if url else "Call the pro shop at 905-640-3633 and tell us what you lost and where"
    return ('<section id="lost-found" class="bg-cream"><div class="container narrow"><div class="section-head center" style="margin-bottom:0">'
      '<span class="eyebrow reveal">Lost &amp; Found</span><h2 class="reveal d1">Lost something at the club?</h2>'
      f'<p class="reveal d2">{how}. Our team checks every report against items turned in to the pro shop and clubhouse, and will call you if it turns up.</p>'
      f'{btn}</div></div></section>')

NAV_CSS = """
/* golf camps: sign-up card beside the 2027 flyer */
.camp-card{background:#fff;border:1px solid var(--line);padding:30px;max-width:560px}
.camp-card h2{font-size:2rem;margin-bottom:6px}.camp-card p{color:var(--muted)}
.camp-btns{display:flex;gap:12px;flex-wrap:wrap;margin-top:18px}
.camp-pdf{display:inline-block;margin-top:14px;color:var(--navy);font-weight:600;border-bottom:1px solid var(--gold);padding-bottom:2px;font-size:.92rem}

/* button style A: square, sentence case, no lift on hover */
.btn{font-size:.95rem;letter-spacing:0;text-transform:none;border-radius:0;border-width:1px;transition:background .2s,color .2s,border-color .2s}
.btn:hover{transform:none}
.btn-gold:hover{background:#a3881f;transform:none}
.btn-navy:hover{transform:none}
.btn-ghost{background:transparent;color:#fff;border-color:#fff}
.btn-ghost:hover{background:#fff;color:var(--navy);border-color:#fff}
.btn-ghost-navy{border-color:var(--navy)}
.nav-cta .btn{font-size:.9rem;padding:11px 20px}
/* top menu in normal capitals, and the white dropdown panel */
.nav-links>li>a{font-size:.9rem;letter-spacing:0;text-transform:none}
.submenu{left:-22px;margin:0;min-width:250px;padding:10px 0;background:#fff;border:0;border-radius:0;box-shadow:0 14px 34px rgba(20,26,48,.18),0 2px 6px rgba(20,26,48,.08);transform:none;transition:opacity .15s,visibility .15s}
.has-sub:hover .submenu,.has-sub:focus-within .submenu{transform:none}
.submenu li a{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:11px 22px;color:var(--navy);font-size:.92rem;font-weight:500;letter-spacing:0;text-transform:none}
.submenu li a:hover,.submenu li a:focus-visible,.submenu li a[aria-current]{background:var(--cream);color:var(--navy)}
.submenu .sub-arrow{color:var(--gold);opacity:0;transform:translateX(-4px);transition:opacity .15s,transform .15s}
.submenu li a:hover .sub-arrow,.submenu li a:focus-visible .sub-arrow{opacity:1;transform:none}
.submenu li a:focus-visible{outline:2px solid var(--gold);outline-offset:-2px}
/* text no longer fades in on scroll; photos and the home page opening keep a quiet entrance */
.reveal{opacity:1;transform:none;transition:none}
@media(prefers-reduced-motion:no-preference){
.figure-wrap.reveal,.course-card.reveal,.pro-card.reveal,.gallery.reveal{opacity:0;transform:translateY(14px);transition:opacity .9s var(--ease),transform .9s var(--ease)}
.hero-mark.reveal,.hero-title.reveal,.hero-place.reveal,.hero-cta.reveal{opacity:0;transform:translateY(18px);transition:opacity .8s var(--ease),transform .8s var(--ease)}
.figure-wrap.reveal.in,.course-card.reveal.in,.pro-card.reveal.in,.gallery.reveal.in,.hero-mark.reveal.in,.hero-title.reveal.in,.hero-place.reveal.in,.hero-cta.reveal.in{opacity:1;transform:none}
.reveal.d1{transition-delay:.08s}.reveal.d2{transition-delay:.16s}.reveal.d3{transition-delay:.24s}}
"""

WEEK_CSS = """
.news-band{background:#fff;padding:56px 0 48px}
.news-band h2{font-size:clamp(2rem,4vw,2.8rem);margin:0 0 1.4rem}
.news-band h3{font-size:1.35rem;margin:0 0 .8rem;color:var(--navy)}
.week-grid{display:grid;grid-template-columns:1.6fr 1fr;gap:44px;align-items:stretch}.week-grid.one{grid-template-columns:1fr}.week-grid>*{min-width:0}
.mc-list{list-style:none;margin:0;padding:0;border-top:1px solid var(--line)}
.mc-list li{border-bottom:1px solid var(--line)}
.mc-list a{display:flex;gap:16px;padding:12px 0;align-items:baseline;color:var(--ink)}
.mc-list a:hover .mc-title{color:var(--gold)}
.mc-date{flex:0 0 52px;font-size:.72rem;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--gold)}
.mc-title{font-size:.95rem;line-height:1.45;transition:color .2s}
.mc-all{display:inline-block;margin-top:14px;font-size:.78rem;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--navy);border-bottom:1px solid var(--gold)}
.news-side{background:var(--cream);padding:24px}
.news-side:not(:has(>:not([hidden]))){display:none}
#hours-wrap{margin-bottom:28px}.news-side>:last-child{margin-bottom:0}.news-side h3{border-bottom:1px solid rgba(50,60,96,.12);padding-bottom:10px;margin-bottom:0}
/* 7-day forecast strip along the bottom of the news band (2026-11-21); scrolls sideways inside itself on narrow screens */
.wx-strip{margin-top:44px;background:var(--cream);padding:24px 24px 18px;min-width:0}
.wx-strip h3{border-bottom:1px solid rgba(50,60,96,.12);padding-bottom:10px;margin-bottom:0}
.wx-days{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));min-height:148px}
.wx-day{display:flex;flex-direction:column;align-items:center;gap:6px;padding:16px 10px 14px;text-align:center;border-left:1px solid rgba(50,60,96,.12)}
.wx-day:first-child{border-left:0}
.wx-name{font-size:.72rem;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--gold)}
.wx-ico{width:30px;height:30px;color:var(--navy);display:block}
.wx-temp{font-size:.88rem;color:var(--muted);white-space:nowrap}.wx-temp b{color:var(--navy);font-weight:600;font-size:1.05rem;margin-right:5px}
.wx-text{font-size:.8rem;line-height:1.4;color:var(--muted)}.wx-text em{font-style:normal;color:var(--navy);white-space:nowrap}
.wx-src{font-size:.72rem;color:var(--muted);margin:0;padding-top:10px;border-top:1px solid rgba(50,60,96,.12)}
@media(max-width:900px){.week-grid{grid-template-columns:1fr;gap:30px}
.wx-strip{margin-top:30px;padding:20px 20px 16px}
.wx-days{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;overscroll-behavior-x:contain;margin:0 -20px;padding:0 20px;scroll-padding:0 20px}
.wx-day{flex:1 0 104px;scroll-snap-align:start}}
.hr-row{display:flex;justify-content:space-between;gap:16px;padding:12px 0;border-bottom:1px solid rgba(50,60,96,.12);align-items:baseline}
.hr-what{font-size:.95rem;font-weight:600;color:var(--navy)}.hr-note{font-size:.78rem;color:var(--muted);margin-top:2px}
.hr-time{font-size:.9rem;font-weight:600;color:var(--gold);text-align:right;white-space:nowrap}
.hours-public{margin-top:30px}.hours-public .hr-list{border-top:1px solid var(--line)}
.hours-public .hr-row{border-color:var(--line)}.hours-public .hr-what{color:var(--navy);font-weight:600}
.hours-public .hr-note{color:var(--muted)}.hours-public .hr-time{color:var(--gold)}
.lf-list{list-style:none;margin:0 auto;padding:0;max-width:720px;background:#fff;border:1px solid var(--line);border-radius:var(--radius)}
.lf-item,.lf-empty{display:flex;gap:18px;align-items:baseline;padding:16px 20px;border-bottom:1px solid var(--line)}
.lf-list li:last-child{border-bottom:0}
.lf-empty{justify-content:center;color:var(--muted);font-size:.95rem}
.lf-date{flex:0 0 60px;font-size:.72rem;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--gold)}
.lf-what{flex:1;color:var(--navy);font-weight:600}.lf-where{display:block;font-weight:400;color:var(--muted);font-size:.88rem}
.lf-photo{font-size:.74rem;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--gold);border-bottom:1px solid currentColor}
/* members page option A (E11, E13) */
.tee-band{background:var(--cream);padding:36px 0;scroll-margin-top:90px}#events{scroll-margin-top:90px}
.tee-band .container{display:flex;gap:28px;align-items:center;justify-content:space-between;flex-wrap:wrap}
.tee-band h2{font-size:clamp(1.9rem,3.4vw,2.5rem);margin:.25rem 0 .35rem}.tee-band p{margin:0;color:var(--muted);max-width:640px}
.tee-band p a{color:var(--navy);font-weight:600}.tee-btns{display:flex;gap:12px;flex-wrap:wrap}
#mc-col{display:flex;flex-direction:column}#mc-col .mc-all{align-self:flex-start}
.mc-frame{border:1px solid var(--line);height:640px;background:#fff;position:relative;flex:1 0 auto}.mc-frame iframe{position:absolute;inset:0;width:100%;height:100%;border:0;display:block}
#mc-pick{margin-bottom:28px}#mc-pick .mc-list{border-top:0}
.mc-list button{all:unset;box-sizing:border-box;cursor:pointer;display:flex;flex-wrap:wrap;gap:2px 16px;width:100%;padding:12px 8px;align-items:baseline}
.mc-list button:hover .mc-title{color:var(--gold)}.mc-list button:focus-visible{outline:2px solid var(--gold);outline-offset:-2px}
.mc-list button[aria-current=true]{background:#fff;box-shadow:inset 3px 0 0 var(--gold)}
.mc-tag{flex-basis:100%;padding-left:68px;font-size:.66rem;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--gold)}
.ev-form{max-width:640px;margin:48px auto 0;text-align:center}.ev-form h3{font-size:1.8rem;margin-bottom:.4rem}.ev-form>p{color:var(--muted)}
.ev-form form{text-align:left;margin-top:20px}
/* Club Events list at the top of the members events section (2026-11-20) */
.evh{margin-bottom:84px}.evh .section-head{margin-bottom:34px}
.evh-list{list-style:none;margin:0 auto;padding:0;max-width:960px;background:#fff;border:1px solid var(--line);border-radius:var(--radius)}
.evh-item{display:grid;grid-template-columns:210px 1fr auto;gap:8px 24px;align-items:center;padding:18px 24px;border-bottom:1px solid var(--line)}
.evh-item.has-photo{grid-template-columns:210px 1fr 96px auto}
.evh-item.has-photo .evh-photo{grid-column:3;grid-row:1}
.evh-list li:last-child{border-bottom:0}
.evh-photo{width:96px;height:64px;object-fit:cover;border-radius:2px;display:block}
.evh-when{font-size:.72rem;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--gold);line-height:1.55}
.evh-name{font-size:1.45rem;line-height:1.15;margin:0}
.evh-course{font-size:.86rem;color:var(--muted);margin-top:3px}
.evh-act{display:flex;gap:12px;align-items:center;justify-content:flex-end;flex-wrap:wrap}
.evh-pill{display:inline-block;font-size:.66rem;font-weight:600;letter-spacing:.12em;text-transform:uppercase;padding:6px 11px;border-radius:999px;white-space:nowrap;border:1px solid transparent}
.evh-open{background:var(--gold);color:var(--navy)}
.evh-soon{border-color:var(--navy);color:var(--navy)}
.evh-later{background:var(--cream);border-color:var(--line);color:var(--muted)}
.evh-btn{font-size:.72rem}
.evh-empty{padding:22px 24px;text-align:center;color:var(--muted)}
@media(max-width:720px){.evh{margin-bottom:64px}.evh-item,.evh-item.has-photo{grid-template-columns:1fr;gap:4px;padding:16px 18px}
.evh-item.has-photo .evh-photo{grid-column:auto;grid-row:auto;width:100%;height:150px;margin-bottom:8px}.evh-act{justify-content:flex-start;margin-top:8px}}
@media(max-width:900px){.mc-frame{height:500px}}
/* week at a glance card (E9 option A), on the white news band */
.wk-feat{display:block;border:1px solid var(--gold);border-left-width:4px;padding:20px 22px;margin-bottom:26px;background:var(--cream)}
.wk-k{display:block;font-size:.72rem;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--gold)}
.wk-t{display:block;font-family:var(--serif);font-size:1.5rem;line-height:1.25;color:var(--navy);margin:6px 0;transition:color .2s}
.wk-d{display:block;font-size:.82rem;color:var(--muted)}
.wk-go{display:inline-block;margin-top:12px;font-size:.9rem;font-weight:600;color:var(--navy);border-bottom:1px solid var(--gold)}
.wk-feat:hover .wk-t{color:var(--gold)}#mc-h:not(:first-child){font-size:1.1rem}
/* restaurant reservations, panel A */
.rv{margin:1.6rem 0}
/* the page grid item must be allowed to shrink, or the day strip widens the whole page on a phone */
.split>:has(>.rv){min-width:0}
.rv-panel{background:var(--cream);padding:28px;margin-top:16px}
.rv-head h3{font-size:1.7rem;margin-bottom:2px}.rv-sub{color:var(--muted);font-size:.92rem;margin:0}
.rv-lbl{display:block;font-size:.8rem;font-weight:600;color:var(--navy);margin:16px 0 8px}
.rv-days{display:flex;gap:8px;overflow-x:auto;padding-bottom:4px}
.rv-day{flex:none;width:68px;border:1px solid var(--line);background:#fff;text-align:center;padding:10px 0;cursor:pointer;font:inherit}
.rv-day small{display:block;font-size:.68rem;font-weight:600;color:var(--muted);letter-spacing:.08em}
.rv-day b{display:block;font-family:var(--serif);font-size:1.6rem;color:var(--navy);line-height:1.1}
.rv-day.on{background:var(--navy);border-color:var(--navy)}.rv-day.on small,.rv-day.on b{color:#fff}
.rv-day.closed{opacity:.5;border-style:dashed}
.rv-party{display:flex;align-items:center;border:1px solid var(--line);width:max-content;background:#fff}
.rv-party button{width:44px;height:44px;border:0;background:#fff;font-size:1.2rem;color:var(--navy);cursor:pointer}
.rv-party span{min-width:110px;text-align:center;font-weight:600;color:var(--navy)}
.rv-times{display:grid;grid-template-columns:repeat(auto-fill,minmax(88px,1fr));gap:8px}
.rv-time{border:1px solid var(--line);background:#fff;color:var(--navy);font:500 .9rem var(--sans);padding:11px 8px;cursor:pointer}
.rv-time.on{background:var(--navy);color:#fff;border-color:var(--navy)}
.rv-time.off{color:#b9bccb;text-decoration:line-through;cursor:default}
.rv-next{margin-top:22px}
.rv-form{display:grid;gap:2px;max-width:520px}
.rv-form input{width:100%;border:1px solid var(--line);padding:12px 14px;font:inherit;color:var(--ink);background:#fff}
.rv-pick{font-family:var(--serif);font-size:1.35rem;font-weight:600;color:var(--navy);margin:12px 0 0}
.rv-row{display:flex;gap:10px;margin-top:20px;flex-wrap:wrap}
.rv-msg{margin:14px 0 0;font-size:.95rem;color:var(--navy)}.rv-msg.bad{color:#a3261d}
.rv-link{color:var(--navy);font-weight:600;border-bottom:1px solid var(--gold)}
.rv-note{color:var(--muted);font-size:.92rem}
.rv-done{font-family:var(--serif);font-size:1.5rem;font-weight:600;color:var(--navy);margin:14px 0 4px}
.rv-loading{color:var(--muted);font-size:.9rem}
.rv-day:focus-visible,.rv-time:focus-visible,.rv-party button:focus-visible{outline:2px solid var(--gold);outline-offset:2px}
@media(max-width:600px){.rv-panel{padding:20px}.rv-times{grid-template-columns:repeat(3,1fr)}}
"""

# unused since 2026-10-16: Cullen kept the Golf dropdown; flat_nav() stays for reference
GOLF_PAGES = [("golf", "Courses"), ("golf-academy", "Golf Academy"), ("golf-camps", "Golf Camps"), ("course-gallery", "Course Gallery")]

def flat_nav(s, slug, prefix):
    golf = slug in dict(GOLF_PAGES)
    cur = ' aria-current="page"'
    s, n = re.subn(r'<li class="has-sub"><a href="([^"]*golf/)"[^>]*>Golf <svg.*?</svg></a><ul class="submenu">.*?</ul></li>',
                   lambda m: f'<li><a href="{m.group(1)}"{cur if golf else ""}>Golf</a></li>', s, count=1, flags=re.S)
    assert n == 1, (slug, "golf menu")
    s, n = re.subn(r'<li><a href="[^"]*"( aria-current="page")?>Home</a></li>', "", s, count=1)
    assert n == 1, (slug, "home link")
    if golf:
        tabs = "".join(f'<a href="{prefix}{g}/"{cur if g == slug else ""}>{label}</a>' for g, label in GOLF_PAGES)
        i = s.find('class="page-hero"'); j = s.find("</section>", i) + len("</section>")
        assert i > 0 and j > i, (slug, "page hero")
        s = s[:j] + f'<nav class="subnav" aria-label="Golf pages"><div class="container">{tabs}</div></nav>' + s[j:]
    return s

# button style A (Cullen, 2026-10-16): sentence case labels, square, no lift
BTN_LABELS = {
    "Book a Tee Time": "Book a tee time", "Send Inquiry": "Send inquiry", "Explore Membership": "Explore membership",
    "Open the League Hub": "Open the league hub", "Membership Inquiry": "Membership inquiry", "Make an Inquiry": "Make an inquiry",
    "Contact the Pro Shop": "Contact the pro shop", "Explore All Three Courses": "Explore all three courses",
    "Send Renewal Request": "Send renewal request", "Send Message": "Send message", "Get on the List": "Get on the list",
    "Renew Membership": "Renew membership", "Explore Dining": "Explore dining", "About Membership": "About membership",
    "Discover the Courses": "Discover the courses",
}
ARROW = ('<svg class="sub-arrow" width="14" height="10" viewBox="0 0 16 10" fill="none" stroke="currentColor" '
         'stroke-width="1.5" aria-hidden="true"><path d="M0 5h14M10 1l4 4-4 4"/></svg>')

def restyle(s):
    s = re.sub(r'(<(?:a|button)[^>]*class="[^"]*\bbtn\b[^"]*"[^>]*>)([^<]+)(<)',
               lambda m: m.group(1) + BTN_LABELS.get(m.group(2), m.group(2)) + m.group(3), s)
    # white dropdown: a small arrow slides in beside the hovered link
    s = re.sub(r'(<ul class="submenu">.*?</ul>)', lambda m: re.sub(r'(<a [^>]*>)([^<]+)(</a>)',
               lambda a: a.group(1) + a.group(2) + ARROW + a.group(3), m.group(1)), s, count=1, flags=re.S)
    return s

# Online pro shop: Braeden's Shopify store ("Re: Logo and Shopify", 2026-11-17). This is the store's own
# address; once shop.springlakesgolf.com points at Shopify (needs the Cloudflare login), change SHOP_URL only.
SHOP_URL = "https://qwxqmg-5i.myshopify.com/"
# Where the link shows: "menu" (top menu), "golf" (Golf dropdown), "footer" (footer only) or "home"
# (a band on the home page). Every option also adds it to the footer. SLG_SHOP overrides this for an options build.
SHOP_PLACEMENT = os.environ.get("SLG_SHOP", "menu")
NEW_TAB = '<span class="sr-only"> (opens in a new tab)</span>'
# home hero title as an h1: .hero h1 would turn it white and smaller, so restate the June .hero-title look
HERO_H1_CSS = (".hero h1.hero-title{font-family:var(--display);color:var(--gold-soft);font-weight:600;font-size:clamp(3rem,9vw,6rem);"
               "letter-spacing:.1em;text-transform:uppercase;line-height:.95;text-shadow:0 3px 30px rgba(0,0,0,.5);margin:0}\n")
SR_CSS = ".sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}\n"
SHOP_CSS = """
.shop-band{padding:clamp(44px,6vw,72px) 0}
.shop-band-in{display:flex;align-items:center;justify-content:space-between;gap:24px 40px;flex-wrap:wrap}
.shop-band h2{font-size:clamp(1.8rem,3.4vw,2.4rem);margin:0}
.shop-band p{color:var(--muted);font-size:1.02rem;margin:.6rem 0 0;max-width:520px}
@media(max-width:520px){.shop-band .btn{width:100%;justify-content:center}}
"""
# /shop/ page (2026-12-11): the words and the one button on the left, the pro shop photo on the right; on a phone
# the words and button come first. The three facts sit on gold hairlines; their labels are navy (gold text on white
# is under 4.5 to 1).
SHOP_PAGE_CSS = """
.shop-intro{padding-top:clamp(24px,2.4vw,32px);padding-bottom:clamp(48px,5vw,72px)}
.shop-intro .split{align-items:start}
.page-hero.shop-hero{min-height:40vh;padding-bottom:36px}
.page-hero.shop-hero::after{background:linear-gradient(180deg,rgba(31,39,64,.5) 0%,rgba(31,39,64,.48) 40%,rgba(31,39,64,.86) 100%)}
.page-hero.shop-hero .eyebrow{color:var(--gold-soft,#cdb155);text-shadow:0 1px 3px rgba(20,26,45,.9),0 0 18px rgba(20,26,45,.75)}
.shop-intro h2{font-size:clamp(2.2rem,4.4vw,3.2rem);margin:0 0 .8rem}
.shop-intro .lead-text{margin:0;color:var(--ink)}
.shop-facts{list-style:none;margin:1.1rem 0 1.4rem;padding:0;border-top:1px solid rgba(184,154,45,.55)}
.shop-facts li{display:grid;grid-template-columns:9.5rem 1fr;gap:2px 20px;padding:8px 0;border-bottom:1px solid rgba(184,154,45,.55)}
.shop-facts b{font-size:.78rem;letter-spacing:.14em;text-transform:uppercase;color:var(--navy);font-weight:700;padding-top:4px}
.shop-facts span{color:var(--ink)}
.shop-facts a{color:var(--navy);font-weight:600;white-space:nowrap}
.shop-note{font-size:1.0625rem;color:var(--navy);margin:.9rem 0 0}
.shop-intro .figure-frame{aspect-ratio:4/3;background:var(--cream,#f7f5ef);box-shadow:none}
.shop-intro .figure-wrap{margin-top:.4rem}
.shop-intro .figure-wrap{order:1}
@media(max-width:600px){.page-hero.shop-hero{min-height:30vh;padding-bottom:28px}.page-hero.shop-hero .container{padding-top:56px}.shop-facts{margin-bottom:1.1rem}.shop-facts li{grid-template-columns:1fr}.shop-intro .btn{width:100%;justify-content:center}}
"""
# Large text (200 percent zoom on a phone, a viewport about 195 px wide): the heron, the wordmark and the menu button
# no longer fit, so the header scrolled sideways and pushed the menu button off screen (member test, 2026-12-11).
# Below 360 px the wordmark stays for screen readers but leaves the row, and the heron and the menu button stay.
# The footer lockup wraps and the home page title shrinks with the screen, so nothing scrolls sideways (member test round 2).
NARROW_CSS = """
@media(max-width:359px){.nav .brand{margin-right:0;gap:0;padding-left:0}.nav .brand .wordmark{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap}.f-lock{flex-wrap:wrap}.f-lock .wordmark,.f-lock .wordmark-sub{white-space:normal;letter-spacing:.1em}.footer a{overflow-wrap:anywhere}.stats .container{grid-template-columns:1fr}.hero h1:is(.hero-title){font-size:12.5vw;letter-spacing:.06em}}
"""
# a seventh top-menu item needs about 1100px on one line, so below that the menu button takes over
SHOP_MENU_CSS = """
.nav-links>li>a{white-space:nowrap}
@media(max-width:1120px){.nav-links,.nav-cta .btn:not(.menu-toggle){display:none}.menu-toggle{display:flex}}
"""

def shop_a(label, cls="", prefix=""):
    """A link to the /shop/ page (same tab). prefix is the page's way back to the site root ("" or "../")."""
    c = f' class="{cls}"' if cls else ""
    return f'<a{c} href="{prefix}shop/">{label}</a>'

def shop_link(f, s, where=None, prefix=""):
    """Add the online pro shop link to one built page (after restyle, so the dropdown arrow is already in place).
    Every link goes to the /shop/ page; only that page's button leaves for the Shopify store."""
    where = where or SHOP_PLACEMENT
    assert where in ("menu", "golf", "footer", "home"), ("SLG_SHOP", where)
    def one(pat, rep, label, flags=0):
        nonlocal s
        s, n = re.subn(pat, rep, s, count=1, flags=flags)
        assert n == 1, (f, "shop link", label)
    one(r'(Member.s Area</a></li>)(</ul></div>)', r"\1<li>" + shop_a("Pro Shop Online", "", prefix) + r"</li>\2", "footer")
    if where == "menu":
        one(r'(<li><a href="[^"]*contact-us/"[^>]*>Contact Us</a></li></ul></nav>)', "<li>" + shop_a("Pro Shop", "", prefix) + r"</li>\1", "top menu")
        one(r'(<a href="[^"]*contact-us/"[^>]*>Contact Us</a><a class="btn btn-gold")', shop_a("Pro Shop", "", prefix) + r"\1", "phone menu")
    elif where == "golf":
        item = f'<li><a href="{prefix}shop/">Pro Shop Online{ARROW}</a></li>'
        one(r'(<ul class="submenu">.*?)(</ul>)', r"\1" + item.replace("\\", "\\\\") + r"\2", "Golf dropdown", re.S)
        one(r'(<a class="sub" href="[^"]*course-gallery/"[^>]*>Course Gallery</a>)', r"\1" + shop_a("Pro Shop Online", "sub", prefix), "phone menu")
    elif where == "home" and f == "index.html":
        band = ('<section class="bg-cream shop-band"><div class="container shop-band-in"><div><span class="eyebrow">Pro Shop</span>'
                '<h2>The Pro Shop, Online</h2><p>The Spring Lakes pro shop has its own online store.</p></div>'
                + shop_a("Visit the shop", "btn btn-navy", prefix) + '</div></section>')
        one(r'(</section>)(</main>)', r"\1" + band + r"\2", "home band")
    return s

def rel(prefix, m):
    page, frag = m.group(1), m.group(2) or ""
    if page not in SLUG: return m.group(0)
    s = SLUG[page]
    return f'href="{prefix}{s + "/" if s else ""}{frag}"' if (s or frag) else f'href="{prefix or "./"}"'

# the standing heron is taller than it is wide, so it needs more height than the old flying heron (full form only)
HERON_CSS = (".brand .heron{height:54px}.footer .f-lock .heron{height:58px}"
             ".hero-mark{height:128px}.cx img{height:84px}\n")
# Logo files by launch form. full: the standing heron in the reeds (tools/brand/). soft: the flying heron the
# June pages already use (heron-gold on navy, heron-navy on white) and icons made from it (tools/brand/flying/).
MARKS = {
    "full": {"reverse": "heron-mark-reverse.png", "light": "heron-mark.png", "icon": "favicon-64.png", "touch": "apple-touch-icon.png"},
    "soft": {"reverse": "heron-gold.png", "light": "heron-navy.png", "icon": "heron-flying-icon-64.png", "touch": "heron-flying-touch.png"},
}
MARK = MARKS[LAUNCH]
# the other form's logo files never appear in this build (tools/test_build.py checks the soft form)
NOT_MARKS = [v for k, v in MARKS["full" if SOFT else "soft"].items()]

def marks(s):
    """Point a page written for the standing heron (tools/dining pages) at this form's logo files."""
    for k, v in MARKS["full"].items():
        s = s.replace(v, MARK[k])
    return s

def build():
    if OUT.joinpath("index.html").exists():
        for p in OUT.iterdir():
            if p.name not in {".git", ".github", ".gitignore", ".impeccable", ".superpowers", "README.md", "PRODUCT.md", "DESIGN.md", "PHOTO-REFRESH.md", "tools", ".claude", ".design"}:
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    old_heron = () if SOFT else ("heron-gold.png", "heron-navy.png")
    shutil.copytree(SRC/"assets", OUT/"assets", ignore=shutil.ignore_patterns(".DS_Store", "video", "camp-2026.webp", *old_heron, *PRIVATE_DOCS, *RETIRED_DOCS))
    # 2027 camp flyer (Braeden, 2026-10-16): image on the camps page plus the printable PDF
    shutil.copy(OUT/"tools/camps/camp-2027-flyer.jpg", OUT/"assets/img/camp-2027-flyer.jpg")
    shutil.copy(OUT/"tools/camps/2027-Camp-Flyer.pdf", OUT/"assets/docs/2027-Camp-Flyer.pdf")
    shutil.copy(OUT/"tools/camps/junior-lesson.jpg", OUT/"assets/img/junior-lesson.jpg")
    shutil.copy(OUT/"tools/photos/img/sl26-camp-volleyball-m.webp", OUT/"assets/img/sl26-camp-volleyball-m.webp")  # Junior Camps card on the Junior Golf hub (Cullen 2026-12-08: the volleyball photo is for this card only)
    # full form: the new club heron (standing heron in the reeds, Fable kit 2026-11-10, approved by Braeden 2026-11-17)
    # replaces the old flying heron everywhere; the June heron-gold/heron-navy files are skipped above.
    # soft form: the June flying heron stays, with icons made from it; prune() drops whichever file goes unused.
    if SOFT:
        for f in (MARK["icon"], MARK["touch"]):
            shutil.copy(OUT/"tools/brand/flying"/f, OUT/"assets/img"/f)
    else:
        for f in ("heron-mark-reverse.png", "heron-mark.png", "apple-touch-icon.png", "favicon-64.png"):
            shutil.copy(OUT/"tools/brand"/f, OUT/"assets/img"/f)
    photos.install(OUT)
    install_motion()
    global MAILS, WEEK
    MAILS, WEEK = club_emails.write()
    exec_url = edit_exec()
    if exec_url and not PUBLIC:
        (OUT/"assets/js/edit-mode.js").write_text((EDIT_DIR/"edit-mode.js").read_text().replace("__EXEC_URL__", exec_url))
    dining = dining_exec()
    if dining:
        (OUT/"assets/js/dining-rules.js").write_text(nodash("rules.js"))
        (OUT/"assets/js/dining-api.js").write_text((DINING_DIR/"api.js").read_text().replace("__DINING_EXEC__", dining))
        (OUT/"assets/js/dining.js").write_text(nodash("panel.js"))
    for f, slug in SLUG.items():
        prefix = "../" if slug else ""
        s = (SRC/f).read_text()
        # the phone menu's open and close buttons are plain buttons, not a form's default button
        for bid in ("menuToggle", "drawerClose"):
            s, n = re.subn(rf'<button (?![^>]*\btype=)([^>]*\bid="{bid}")', r'<button type="button" \1', s)
            assert n == 1, (f, bid, n)
        s = re.sub(r'href="([a-z-]+\.html)(#[^"]*)?"', lambda m: rel(prefix, m), s)
        s = s.replace('src="assets/', f'src="{prefix}assets/').replace('href="assets/', f'href="{prefix}assets/')
        s = s.replace('poster="assets/', f'poster="{prefix}assets/')
        s = s.replace("<head>", "<head>" + PREVIEW_HEAD, 1)
        s = s.replace("assets/img/heron-gold.png", f'assets/img/{MARK["reverse"]}')
        s = s.replace("<head>", f'<head><link rel="icon" type="image/png" href="{prefix}assets/img/{MARK["icon"]}">'
                      f'<link rel="apple-touch-icon" href="{prefix}assets/img/{MARK["touch"]}">', 1)
        tail = PREVIEW_PILL + (f'<script src="{prefix}assets/js/edit-mode.js" defer></script>' if exec_url and not PUBLIC else "")
        s = s.replace("</body>", tail + "</body>", 1)
        s = re.sub(r' data-to="[^"]*"', "", s)
        s = edit(f, s)
        s = photos.apply(slug, s, absent=("g12.webp", "g28.webp") if HIDE_MEMBER_EVENTS and slug == "members" else ())  # their cards were in the events section
        s = motion(slug, s, prefix)
        # Golf Camps is now Junior Golf: camps, Operation 36 and the junior academy (E10 option A, Cullen 2026-10-17)
        s = s.replace(">Golf Camps<", ">Junior Golf<")
        # Junior Golf hub (Braeden, 2026-11-20): the menu, phone menu and footer entry opens /junior-golf/, whose
        # three cards lead to camps (/golf-camps/, unchanged), Operation 36 and the Junior Academy application
        s, n = re.subn(r'href="([^"]*)golf-camps/"([^>]*)>Junior Golf', r'href="\1junior-golf/"\2>Junior Golf', s)
        assert n == 3, (f, "Junior Golf links", n)
        s = restyle(s)
        if SHOP_LIVE: s = shop_link(f, s, prefix=prefix)  # Shop: menu, phone menu and footer to /shop/
        # at 200 percent text the club email breaks before the @, not mid-word (member test, 2026-12-11)
        s = s.replace(f">{CLUB_EMAIL}</a>", f">{CLUB_EMAIL.replace('@', '<wbr>@')}</a>")
        s, n = re.subn(r'<li><a href="[^"]*events-spring-lakes/"[^>]*>Events</a></li>|<a href="[^"]*events-spring-lakes/">Events</a>', "", s)
        assert n == 3, (f, "events links", n)
        s, n = re.subn(r'(<a class="btn btn-gold" href="[^"]*members/)(">Book a tee time</a>)', r"\1#book\2", s)
        assert n == 2, (f, "tee time buttons", n)
        s = staff_edits(f"{slug}/index.html" if slug else "index.html", s)
        for bad in ("—", "–", "SLGC2026", "Renewal-Form.pdf", "Member-Calendar.pdf", "b-num", "Winter-", "Golf Camps",
                    "Restaurant-Menu.pdf", "Wine-List.pdf", *NOT_MARKS,
                    SHOP_URL, *(() if SHOP_LIVE else ("Pro Shop Online", "shop/"))):
            assert bad not in s, (f, bad)
        dest = OUT/slug/"index.html" if slug else OUT/"index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(s)
    if dining:
        # after the page loop: food-beverage/ is created there
        (OUT/"food-beverage/cancel").mkdir(parents=True, exist_ok=True)
        (OUT/"food-beverage/cancel/index.html").write_text(marks(nodash("cancel.html")))
        (OUT/"dining-staff").mkdir(exist_ok=True)
        (OUT/"dining-staff/index.html").write_text(marks(nodash("staff.html")))
        (OUT/"assets/js/dining-staff.js").write_text(nodash("staff.js"))
    junior_pages()
    legal_pages()
    if SHOP_LIVE: shop_page()
    # the live /tournaments/ page is leftover template copy, and events are members only (E12): both old
    # addresses keep working and land on the events section of the Member's Area
    stub_to = "../members/" if HIDE_MEMBER_EVENTS else "../members/#events"  # lite form has no events section to land on
    for old in ("tournaments", "events-spring-lakes"):
        (OUT/old).mkdir(exist_ok=True)
        (OUT/old/"index.html").write_text(
            '<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex">'
            '<title>Member Events | Spring Lakes Golf Club</title>'
            '<meta name="description" content="Club events at Spring Lakes are for members. Find them in the Member’s Area.">'
            '<meta http-equiv="refresh" content="0; url=' + stub_to + '">'
            '<link rel="icon" type="image/png" href="../assets/img/' + MARK["icon"] + '">'
            '<link rel="canonical" href="../members/"><a href="' + stub_to + '">Member events</a>')
    # preview forms send nothing; they get wired to the inquiry sheet at launch
    js = OUT/"assets/js/site.js"; t = js.read_text()
    a = t.find("document.querySelectorAll('.inquiry-form')"); b = t.find("\n", a)
    assert a > 0, "site.js forms"
    t = t[:a] + ("document.querySelectorAll('.inquiry-form:not([data-live])').forEach(function(f){f.addEventListener('submit',function(e){"
        "e.preventDefault();var n=f.querySelector('.form-note');if(n){n.style.display='block';"
        "n.textContent='Preview only. This form is not connected yet, so nothing was sent.';}})});") + t[b:]
    js.write_text(t + MOTION_JS)
    # June CSS: the mobile .btn padding squeezed the menu icon to 4px wide
    css = OUT/"assets/css/style.css"
    shop_css = SHOP_CSS + SHOP_PAGE_CSS + (SHOP_MENU_CSS if SHOP_PLACEMENT == "menu" else "") if SHOP_LIVE else ""
    css.write_text(photos.css(css.read_text() + "\n.btn.menu-toggle{padding:8px;gap:0}.menu-toggle svg{flex-shrink:0}\n.hp{position:absolute;left:-9999px}\n" + WEEK_CSS + NAV_CSS + SR_CSS + HERO_H1_CSS
                              + ("" if SOFT else HERON_CSS) + JUNIOR_CSS + HOME_ACADEMY_CSS + IMG_CSS + MOTION_CSS + LEGAL_CSS + shop_css + NARROW_CSS) + MIN_SIZE_CSS)
    shutil.copy(OUT/"tools/members/weather.js", OUT/"assets/js/weather.js")
    shutil.copy(OUT/"tools/forms/inquiry.js", OUT/"assets/js/inquiry.js")
    if exec_url:
        # photo picker in the staff edit mode: other photos that fit each image slot (junior slots left out)
        candidates.write(OUT, skip=("members:g12", "members:g28") if HIDE_MEMBER_EVENTS else ())
        (OUT/"assets/js/content.js").write_text((OUT/"tools/members/content.js").read_text().replace("__EXEC_URL__", exec_url))
    legal_links()  # footer links and form notices on every page written above
    og_tags()
    (OUT/".nojekyll").write_text("")
    if PUBLIC:
        sitemap()
        (OUT/"robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    else:
        (OUT/"robots.txt").write_text("User-agent: *\nDisallow: /\n")
    # the June images the new photos replaced are not shipped (these are this build's own copies)
    photos.prune(OUT)
    img_dimensions()

def img_size(p):
    """Width and height in pixels of a PNG, JPEG or WebP file, read from its header (no extra library)."""
    b = Path(p).read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        kind = b[12:16]
        if kind == b"VP8X": return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
        if kind == b"VP8L":
            n = int.from_bytes(b[21:25], "little")
            return (n & 0x3FFF) + 1, ((n >> 14) & 0x3FFF) + 1
        if kind == b"VP8 ": return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF: i += 1; continue
            m = b[i + 1]
            if m == 0xFF: i += 1; continue
            if m in (0x01, *range(0xD0, 0xDA)): i += 2; continue
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    raise AssertionError(("image size not readable", str(p)))

def img_dimensions():
    """width and height on every <img> in the built pages, read from the image file itself, so the browser
    holds the photo's space before it loads and the page does not jump. A tag that already has both is left
    alone. IMG_CSS keeps each image the size its style sheet rule gives it."""
    for f in sorted(OUT.glob("**/*.html")):
        rel = f.relative_to(OUT)
        if rel.parts[0] in {"tools", "_site"} or rel.parts[0].startswith("."): continue
        def one(m):
            tag = m.group(0)
            if re.search(r'\swidth="\d+"', tag) and re.search(r'\sheight="\d+"', tag): return tag
            src = re.search(r'\ssrc="([^"]+)"', tag)
            assert src, (str(rel), "img without a src", tag)
            assert not re.search(r"\s(?:width|height)=", tag), (str(rel), "img with only one of width and height", tag)
            if re.match(r"[a-z]+:|//", src.group(1)):
                # an event photo lives on another site, so its file cannot be measured: it gets its .evh-photo box
                # (events_html and tools/members/content.js write the same numbers; this covers any other tag)
                assert 'class="evh-photo"' in tag, (str(rel), "img without a local file", tag)
                return f'{tag[:src.end()]} width="{EVH_PHOTO[0]}" height="{EVH_PHOTO[1]}"{tag[src.end():]}'
            pic = (f.parent/html.unescape(src.group(1)).split("?")[0]).resolve()
            assert pic.is_file(), (str(rel), "img file missing", src.group(1))
            w, h = img_size(pic)
            assert w > 0 and h > 0, (str(rel), src.group(1), w, h)
            return f'{tag[:src.end()]} width="{w}" height="{h}"{tag[src.end():]}'
        s = f.read_text()
        t = re.sub(r"<img\b[^>]*>", one, s)
        if t != s: f.write_text(t)

# With width and height on the tag, an image whose rule sets only one side would take the other from the tag
# and stretch. height:auto is the base; the two logo rules that set only a height get width:auto.
EVH_PHOTO = (96, 64)  # .evh-photo{width:96px;height:64px} in the events hub style rules
IMG_CSS = "img{height:auto}.footer .f-lock .heron,.cx img{width:auto}\n"
# Minimum sizes (go-live audit 2026-12-07, WCAG 2.2 target size): paragraph text at least 16 px, and the
# footer links at least 24 px tall, by padding, with the same row spacing (11 px gap became 3 + 5 + 3).
# Written last, after the photo rules, so these win over the June and the earlier build rules.
MIN_SIZE_CSS = ("/* minimum sizes: paragraphs 16 px, footer links 24 px tall */\n"
    ".course-body p,.perk p,.pro-card p,.tier-card>p,.footer .f-brand p,.note,.wx-src,.ac-privacy,.gal-head p,p.preview-note,.rv-sub,.rv-msg,.rv-note{font-size:1rem}\n"
    ".course-body p,.perk p,.pro-card p,.tier-card>p{text-wrap:pretty}\n"
    ".footer li{margin-bottom:5px}.footer li a,.footer-bottom a{display:inline-block;padding:3px 0}\n"
    # Tap targets (webcheck 2026-12-10): 44 px tall hit areas on the course card links, the logo, the breadcrumb,
    # the social circles and the footer contact and bottom links. Negative margins cancel the extra height so the
    # page keeps its spacing (the .home-jr link-arrow pattern).
    "/* tap targets: 44 px tall, negative margins keep the spacing */\n"
    ".link-arrow{min-height:44px;margin:-12px 0}\n"
    ".brand{min-height:44px}\n"
    ".breadcrumb a{display:inline-flex;align-items:center;min-height:44px;min-width:44px;margin:-15px 0}\n"
    ".socials a{width:44px;height:44px}\n"
    ".footer .contact-line a{display:inline-block;padding:9px 0;margin:-9px 0;min-height:44px;box-sizing:border-box}\n"
    ".footer-bottom a{padding:9px 0;margin:-9px 0;min-height:44px;box-sizing:border-box}\n")

def og_tags():
    """og:title, og:description and an absolute https og:image (plus og:url, og:type, og:site_name and the
    large Twitter card) on every built page, from the page's own <title> and description (OG_DESCRIPTION
    overrides the card line), the old-address redirect pages included."""
    assert re.fullmatch(r"https://[^\s\"'<>]+[^/]", SITE_URL), ("SITE_URL", SITE_URL)
    assert (OUT/OG_IMAGE).exists(), ("OG_IMAGE", OG_IMAGE)
    image = f"{SITE_URL}/{OG_IMAGE}"
    for f in sorted(OUT.glob("**/index.html")):
        rel = f.relative_to(OUT)
        if rel.parts[0] in {"tools", "_site"} or rel.parts[0].startswith("."): continue
        s = f.read_text()
        assert 'property="og:' not in s, (str(rel), "og tags already there")
        title = re.search(r"<title>([^<]*)</title>", s); desc = re.search(r'<meta name="description" content="([^"]*)">', s)
        assert title and desc, (str(rel), "title and description")
        attr = lambda v: html.escape(html.unescape(v).strip(), quote=True)
        url = f"{SITE_URL}/{rel.parent.as_posix()}/" if rel.parent.parts else f"{SITE_URL}/"
        tags = (f'<meta property="og:type" content="website"><meta property="og:site_name" content="Spring Lakes Golf Club">'
                f'<meta property="og:title" content="{attr(title.group(1))}"><meta property="og:description" content="{attr(OG_DESCRIPTION.get(rel.parent.as_posix(), desc.group(1)))}">'
                f'<meta property="og:url" content="{url}"><meta property="og:image" content="{image}">'
                f'<meta property="og:image:alt" content="Spring Lakes from the air in autumn, with the island green, ponds and fairways">'
                f'<meta name="twitter:card" content="summary_large_image">')
        s = s[:desc.end()] + tags + s[desc.end():]
        f.write_text(s)

def site_pages():
    """Every built page a visitor lands on (index.html files outside tools/ and hidden folders), as paths
    relative to OUT. Redirect stubs and pages marked noindex are left out."""
    pages = []
    for f in sorted(OUT.glob("**/index.html")):
        rel = f.relative_to(OUT)
        if rel.parts[0] in {"tools", "_site"} or rel.parts[0].startswith("."): continue
        s = f.read_text()
        if 'http-equiv="refresh"' in s or re.search(r'<meta name="robots" content="[^"]*noindex', s): continue
        pages.append(rel)
    return pages

def sitemap():
    """sitemap.xml at the site root listing every page (public build only)."""
    urls = "".join(f"<url><loc>{SITE_URL}/{rel.parent.as_posix()}/</loc></url>" if rel.parent.parts
                   else f"<url><loc>{SITE_URL}/</loc></url>" for rel in site_pages())
    (OUT/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')

LINK_ARROW = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">'
              '<path d="M5 12h14M13 6l6 6-6 6"/></svg>')

# camps page band that points back to the hub (Braeden, 2026-11-20)
JUNIOR_MORE = (
  '<section class="jg-more"><div class="container narrow center"><span class="eyebrow reveal">More Junior Golf</span>'
  '<h2 class="reveal d1">Operation 36 and the Junior Academy</h2>'
  '<p class="reveal d2">Operation 36 sign-up and Junior Academy applications open in February.</p>'
  '<div class="reveal d3" style="margin-top:1.4rem"><a class="btn btn-navy" href="../junior-golf/">See all junior golf</a></div>'
  '</div></section>')

# Junior Golf hub, /junior-golf/ (Braeden, 2026-11-20): one entry, three programs. No prices here (the flyer
# image shows the camp fee, so it stays on the camps page only). Junior photos: only the two already public.
JUNIOR_HUB = (
  '<section class="jg-intro"><div class="container narrow center"><span class="eyebrow reveal">Three Programs</span>'
  '<h2 class="reveal d1" style="font-size:clamp(2rem,4vw,3rem)">A pathway for young golfers</h2>'
  '<p class="lead-text reveal d2" style="margin:1rem auto 0">Summer camp, Operation 36 and the junior academy, all taught by our PGA of Canada professionals.</p>'
  '</div></section><section class="jg-programs"><div class="container"><div class="card-grid jg-cards">'
  '<article id="junior-camps" class="course-card reveal"><div class="course-art"><img src="../assets/img/sl26-camp-volleyball-m.webp" alt="Coaches and campers playing volleyball on a sand court beside a red barn and silo" style="object-position:50% 55%"></div>'
  '<div class="course-body"><h3 class="script">Junior Camps</h3><p class="jg-when">Ages 6 to 14, July and August</p>'
  '<p>Four weeks of summer camp, each a full week of skills, games and time on the course with our professionals.</p>'
  f'<a class="link-arrow" href="../golf-camps/">Camp details {LINK_ARROW}</a></div></article>'
  '<article id="operation-36" class="course-card reveal d1"><div class="course-art"><img src="../assets/img/member-junior.webp" alt="Two junior golfers walking a fairway at Spring Lakes"></div>'
  '<div class="course-body"><h3 class="script">Operation 36</h3><p class="jg-when">Sign-up opens in February</p><p>Our development program for newer junior golfers. '
  'Weekly coaching with our professionals, plus nine-hole rounds on the East Course that start 25 yards from the green. '
  'Shoot 36 or better and you move back to the next distance.</p>'
  f'<a class="link-arrow" href="../contact-us/">Ask about Operation 36 {LINK_ARROW}</a></div></article>'
  '<article id="junior-academy" class="course-card reveal d2"><div class="course-art"><img src="../assets/img/junior-lesson.jpg" alt="A Spring Lakes professional coaching a junior on the range"></div>'
  '<div class="course-body"><h3 class="script">Junior Academy</h3><p class="jg-when">Applications open in February</p><p>Our performance program for committed juniors ready to compete. '
  'Weekly guided practice, on-course coaching on the East Course, and a path into junior tournaments. '
  'By application, so we can group players by level.</p>'
  f'<a class="link-arrow" href="academy/">Apply to the academy {LINK_ARROW}</a></div></article>'
  '</div></div></section>')

# Junior Academy application settings: tools/forms/academy.json ({"exec": "", "open": false}) is what ships.
# A mock build passes SLG_ACADEMY_EXEC and SLG_ACADEMY_OPEN=1. The form only takes entries with both an exec
# address and open set; the sheet's "Accepting applications" setting can still close it.
ACADEMY_CFG = OUT/"tools/forms/academy.json"

def academy():
    cfg = json.loads(ACADEMY_CFG.read_text()) if ACADEMY_CFG.exists() else {}
    url = os.environ.get("SLG_ACADEMY_EXEC")
    if not url:
        url = cfg.get("exec") or ""
        if url and not url.lower().startswith("https://script.google.com/"):
            raise SystemExit("tools/forms/academy.json exec must be the live Apps Script https address "
                             "(use SLG_ACADEMY_EXEC for a mock build)")
    is_open = os.environ.get("SLG_ACADEMY_OPEN") == "1" if "SLG_ACADEMY_OPEN" in os.environ else bool(cfg.get("open"))
    return url, bool(url and is_open)

def academy_form(url, is_open):
    def field(n, label, kind="text", extra="", req=True):
        inp = (f'<textarea name="{n}" id="ac-{n}"{extra}></textarea>' if kind == "textarea" else
               f'<input name="{n}" id="ac-{n}" type="{kind}"{extra}{" required" if req else ""}>')
        return f'<div class="field"><label for="ac-{n}">{label}</label>{inp}</div>'
    closed = "" if is_open else ('<p class="ac-closed" role="status"><strong>Applications open in February 2027.</strong> '
                                 'The form below shows what we will ask.</p>')
    return (
      '<section class="ac-section"><div class="container narrow"><div class="section-head center">'
      '<span class="eyebrow reveal">Junior Academy</span><h2 class="reveal d1">Apply to the Junior Academy</h2>'
      '<p class="reveal d2">The Junior Academy is our performance program for committed juniors ready to compete. '
      'Players apply so we can group them by level. Tell us about your junior golfer and our team will be in touch.</p></div>'
      + closed +
      f'<form class="inquiry-form ac-form" id="academy-form" data-live data-exec="{html.escape(url)}" data-open="{1 if is_open else 0}" novalidate>'
      '<div class="hp" aria-hidden="true"><label for="ac-w">Website</label><input name="website" id="ac-w" type="text" tabindex="-1" autocomplete="off"></div>'
      f'<fieldset{"" if is_open else " disabled"}><legend>The player</legend>'
      + field("player", "Player name", extra=' autocomplete="off"')
      + '<div class="ac-row">'
      + field("age", "Age", "number", ' min="5" max="18" step="1" inputmode="numeric"')
      + field("years", "Years playing", "number", ' min="0" max="17" step="1" inputmode="numeric"')
      + field("handicap", "Handicap index, if any", extra=' autocomplete="off"', req=False)
      + '</div>'
      + field("tournaments", "Tournaments played, if any", "textarea", ' placeholder="Event names and years, or leave blank"')
      + f'</fieldset><fieldset{"" if is_open else " disabled"}><legend>Parent or guardian</legend>'
      + field("parent", "Parent or guardian name", extra=' autocomplete="name"')
      + '<div class="ac-row two">'
      + field("email", "Parent email", "email", ' autocomplete="email"')
      + field("phone", "Parent phone", "tel", ' autocomplete="tel"')
      + '</div><p class="ac-privacy">We use these details only to review this application and to contact you about the Junior Academy.</p>'
      f'<button class="btn btn-gold" type="submit">{"Send application" if is_open else "Applications open in February"}</button>'
      '</fieldset><p class="form-note note" style="display:none" role="status"></p></form></div></section>')

JUNIOR_CSS = """
/* Junior Golf hub and Junior Academy application (2026-11-20) */
.jg-programs{padding-top:0}
.jg-cards .course-body h3{font-size:1.9rem}
.jg-when{font-size:.72rem!important;letter-spacing:.16em;text-transform:uppercase;color:var(--gold)!important;font-weight:600;margin:0 0 .7rem!important}
.ac-closed{background:#f6f1e3;border-left:3px solid var(--gold);padding:14px 18px;margin:0 auto 28px;color:var(--navy);max-width:640px}
.ac-form{max-width:640px;margin:0 auto}
.ac-form fieldset{border:0;padding:0;margin:0;min-width:0}
.ac-form legend{font-family:var(--serif);font-size:1.5rem;color:var(--navy);margin:0 0 14px;padding:0}
.ac-form fieldset+fieldset{margin-top:14px}
.ac-row{display:grid;grid-template-columns:repeat(3,1fr);gap:0 16px}.ac-row.two{grid-template-columns:repeat(2,1fr)}
.ac-form fieldset[disabled] .field input,.ac-form fieldset[disabled] .field textarea{background:#f4f4f6;cursor:not-allowed}
.ac-form fieldset[disabled] .btn{opacity:.75;cursor:not-allowed}
.ac-privacy{font-size:.85rem;color:var(--muted);margin:0 0 18px}
.ac-form .form-note{margin-top:14px}
@media(max-width:600px){.ac-row,.ac-row.two{grid-template-columns:1fr}}
"""

def camps_based_page(base, title, desc, eyebrow, h1, crumb, main):
    """A new page made from the finished camps page: same header, hero photo and footer, with a new title,
    description, hero eyebrow, h1, breadcrumb and main."""
    s = base
    s = re.sub(r"<title>[^<]*</title>", f"<title>{title} | Spring Lakes Golf Club</title>", s, count=1)
    s = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{desc}">', s, count=1)
    s, n = re.subn(r'(<section class="page-hero".*?<span class="eyebrow"[^>]*>)[^<]*(</span><h1>)[^<]*(</h1><div class="breadcrumb">).*?(</div></div></section>)',
                   lambda m: m.group(1) + eyebrow + m.group(2) + h1 + m.group(3) + crumb + m.group(4), s, count=1, flags=re.S)
    assert n == 1, (h1, "hero")
    i = s.index('<main id="main">') + len('<main id="main">'); j = s.index("</main>")
    return s[:i] + main + s[j:]

def junior_pages():
    """/junior-golf/ (hub) and /junior-golf/academy/ (application), both made from the finished camps page:
    same header, hero photo, footer and private lessons band, with a new title, h1, breadcrumb and main."""
    base = (OUT/"golf-camps/index.html").read_text()
    url, is_open = academy()
    def page(title, desc, eyebrow, h1, crumb, main):
        s = camps_based_page(base, title, desc, eyebrow, h1, crumb, main)
        s = sub(s, 'data-photo="golf-camps:g26"', 'data-photo="junior-golf:g26"', h1)
        return s
    hub = page("Junior Golf", "Junior golf at Spring Lakes: summer camp for ages 6 to 14, Operation 36 and the Junior Academy, taught by our PGA of Canada professionals.",
               "Spring Lakes Juniors", "Junior Golf", '<a href="../">Home</a> &nbsp;/&nbsp; Junior Golf', JUNIOR_HUB)
    # the camps page marks its own menu link as the current page; the hub is the Junior Golf page now
    ac = page("Junior Academy Application", "Apply to the Spring Lakes Junior Academy, our performance program for committed junior golfers.",
              "Junior Golf", "Junior Academy", '<a href="../">Home</a> &nbsp;/&nbsp; <a href="../junior-golf/">Junior Golf</a> &nbsp;/&nbsp; Junior Academy',
              academy_form(url, is_open))
    ac = ac.replace("</body>", '<script src="../assets/js/academy.js" defer></script></body>', 1)
    ac = ac.replace('="../', '="../../')  # two folders deep
    pages = {"junior-golf/index.html": hub, "junior-golf/academy/index.html": ac}
    for f, s in pages.items():
        s = staff_edits(f, s)
        for bad in ("—", "–", "$", "SLGC2026", *NOT_MARKS, "camp-2027-flyer", "Golf Camps",
                    SHOP_URL, *(() if SHOP_LIVE else ("Pro Shop Online", "shop/"))):
            assert bad not in s, (f, bad)
        (OUT/f).parent.mkdir(parents=True, exist_ok=True)
        (OUT/f).write_text(s)
    shutil.copy(OUT/"tools/forms/academy.js", OUT/"assets/js/academy.js")

# Privacy and Accessibility pages (go-live audit 2026-12-07, website blocker 3 and should 6). Both are linked
# from every footer, and every form carries FORM_NOTICE linking the privacy page. Staff preview only: the words
# need Laura's or Cullen's yes before launch. Facts only: what the forms collect, where the entries go
# (INQUIRY_EXEC, a Google Apps Script that writes to a private Google Sheet), the outside services the pages
# load, and info@ for questions. No retention periods or legal promises until the club confirms them.
CLUB_EMAIL = "info@springlakesgolf.com"
CLUB_PHONE = ('<a href="tel:9056403633">905-640-3633</a>')
FORM_NOTICE = "We use your details only to answer this inquiry."
LEGAL_CSS = """
/* Privacy and Accessibility pages (2026-12-11) */
.legal{max-width:760px}
.legal .lead-text{margin:0 0 2.2rem}
.legal h2{font-size:clamp(1.6rem,3vw,2.1rem);margin:2.4rem 0 .7rem}
.legal p,.legal li{font-size:1.02rem;line-height:1.7;color:var(--ink)}
.legal ul{padding-left:1.2rem;margin:0 0 1rem}.legal li{margin-bottom:.45rem}
.legal a{color:var(--navy);font-weight:600;border-bottom:1px solid var(--gold)}
.legal .legal-updated{margin-top:2.6rem;padding-top:1rem;border-top:1px solid var(--line);color:var(--muted);font-size:1rem}
.form-privacy{font-size:1rem;color:var(--muted);margin:14px 0 0}
.form-privacy a{color:var(--navy);font-weight:600;border-bottom:1px solid var(--gold);display:inline-block;padding:10px 0;margin:-10px 0}
"""

def mail():
    return f'<a href="mailto:{CLUB_EMAIL}">{CLUB_EMAIL}</a>'

def privacy_main():
    return (
      '<section><div class="container legal">'
      '<p class="lead-text">Spring Lakes Golf Club only collects the details you choose to send us through this website. '
      'This page explains what we collect, where it goes and how to reach us about it.</p>'
      '<h2>What we collect</h2>'
      '<p>When you send a form on this website, we receive the details you type into it. Depending on the form, that is your name, '
      'email address, phone number, the topic you choose and your message. A Junior Academy application also asks for the player’s '
      'name, age, golf experience and the parent or guardian’s contact details.</p>'
      '<p>This website never asks for payment details.</p>'
      '<h2>Where your details go</h2>'
      '<p>Form entries are sent through Google Apps Script to a private Google Sheet that only our team can open. '
      'We do not sell your details, and we do not share them with anyone outside the club for marketing.</p>'
      '<h2>How we use them</h2>'
      '<p>We use your details only to answer the inquiry you sent and to follow up on it. Junior Academy details are used only to '
      'review the application and to contact the parent or guardian about the program.</p>'
      '<h2>Other services on this website</h2>'
      '<ul><li>Fonts load from Google Fonts.</li>'
      '<li>The Member’s Area shows a weather forecast from Environment and Climate Change Canada and recent club emails sent through Mailchimp.</li>'
      '<li>Links to Facebook, Instagram, X, Google Maps, Chronogolf and CoachNow open those services, which have their own privacy policies.</li></ul>'
      '<p>This website does not use advertising or analytics tracking. Your browser may keep a copy of the club hours so the page loads faster.</p>'
      '<h2>Your choices</h2>'
      f'<p>To ask what details we hold about you, to correct them or to ask us to remove them, email {mail()} or call the clubhouse at {CLUB_PHONE}.</p>'
      '<h2>Questions</h2>'
      f'<p>Questions about this page or about your privacy go to {mail()}.</p>'
      '<p class="legal-updated">Last updated December 2026.</p>'
      '</div></section>')

def accessibility_main():
    return (
      '<section><div class="container legal">'
      '<p class="lead-text">Spring Lakes Golf Club wants everyone to be able to use this website, including people who use a screen reader, '
      'a keyboard, larger text or other assistive technology.</p>'
      '<h2>Our standard</h2>'
      '<p>We aim to meet the Web Content Accessibility Guidelines (WCAG) 2.0 at Level AA, the standard set for websites under Ontario’s '
      'Accessibility for Ontarians with Disabilities Act (AODA).</p>'
      '<h2>What we have done</h2>'
      '<ul><li>Text is at least 16 pixels, and links and buttons are large enough to tap on a phone.</li>'
      '<li>Every form field has a label, and photos have text descriptions.</li>'
      '<li>Pages can be used with a keyboard, and the menu, headings and links are marked up for screen readers.</li>'
      '<li>Moving video stops when your device asks for reduced motion.</li></ul>'
      '<h2>Ask for another format</h2>'
      f'<p>If any part of this website is hard to use, or you would like its information in another format, such as large print, '
      f'a plain text email or a phone call, email {mail()} or call the clubhouse at {CLUB_PHONE}. Our team will help.</p>'
      '<h2>Tell us what got in the way</h2>'
      '<p>If something on this website does not work for you, tell us the page and what happened. We read every message and use it to fix the site.</p>'
      '<p class="legal-updated">Last updated December 2026.</p>'
      '</div></section>')

def legal_pages():
    """/privacy/ and /accessibility/, made from the finished camps page like the Junior Golf hub, without the
    camps page's private lessons band, its current-page marks or its photo picker slot."""
    base = (OUT/"golf-camps/index.html").read_text()
    base, n = re.subn(r'</main><section class="cta-band[^"]*">.*?</section>(?=<footer)', "</main>", base, count=1, flags=re.S)
    assert n == 1, ("legal pages", "camps lessons band")
    base = base.replace(' aria-current="page"', "")
    # the course from the air, not the junior camp photo, and no photo picker slot
    base, n = re.subn(r'(<div class="ph-bg">)<img [^>]*data-photo="golf-camps:[^"]*"[^>]*>',
                      lambda m: m.group(1) + f'<img src="../{OG_IMAGE}" alt="Spring Lakes from the air, with the island green, ponds and fairways" fetchpriority="high">',
                      base, count=1)
    assert n == 1, ("legal pages", "hero photo", n)
    pages = {
        "privacy": ("Privacy", "How Spring Lakes Golf Club handles the details you send through this website, and how to reach us about them.",
                    privacy_main()),
        "accessibility": ("Accessibility", "Spring Lakes Golf Club aims to meet WCAG 2.0 Level AA. How to ask for information in another format.",
                          accessibility_main()),
    }
    for slug, (h1, desc, main) in pages.items():
        s = camps_based_page(base, h1, desc, "Spring Lakes Golf Club", h1, f'<a href="../">Home</a> &nbsp;/&nbsp; {h1}', main)
        s = re.sub(r'<link rel="canonical"[^>]*>', "", s)
        for bad in ("—", "–", "$", "enquiry", "SLGC2026", *NOT_MARKS, "Piccione", "Pacas", "Golf Camps",
                    SHOP_URL, *(() if SHOP_LIVE else ("Pro Shop Online", "shop/"))):
            assert bad not in s, (slug, bad)
        (OUT/slug).mkdir(exist_ok=True)
        (OUT/slug/"index.html").write_text(s)

def shop_main():
    """The /shop/ page's main: what the online store is and one button to it (same tab, so a phone's back button
    returns here). No products or prices: the store holds those."""
    facts = (("In the store", "Golf apparel, shoes and accessories from the pro shop."),
             ("Pick up or ship", "Pick up your order at the pro shop, or have it shipped to you."),
             ("Questions", 'Call the pro shop at <a href="tel:9056403633">905-640-3633</a> and our team will help.'))
    items = "".join(f"<li><b>{k}</b><span>{v}</span></li>" for k, v in facts)
    return ('<section class="shop-intro"><div class="container split">'
            '<div class="reveal"><span class="eyebrow">Order online</span><h2>The pro shop, online</h2>'
            '<p class="lead-text">Shop the Spring Lakes pro shop from home, any time.</p>'
            f'<ul class="shop-facts">{items}</ul>'
            f'<a class="btn btn-gold" href="{SHOP_URL}">Visit the online store</a>'
            '<p class="shop-note">This opens our online store.</p></div>'
            '<div class="figure-wrap reveal d1"><div class="figure-frame">'
            '<img src="../assets/img/sl26-proshop-gardens.webp" width="2000" height="1334" '
            'alt="The Spring Lakes pro shop, its porch hung with flower baskets above the gardens" decoding="async">'
            '</div></div></div></section>')

def shop_page():
    """/shop/, made from the finished camps page like the legal pages: same header and footer, the pro shop path
    photo in the hero, no lessons band, no photo picker slot. Its own Shop menu link is marked as the current page."""
    base = (OUT/"golf-camps/index.html").read_text()
    base, n = re.subn(r'</main><section class="cta-band[^"]*">.*?</section>(?=<footer)', "</main>", base, count=1, flags=re.S)
    assert n == 1, ("shop page", "camps lessons band")
    base = base.replace(' aria-current="page"', "")
    base, n = re.subn(r'(<div class="ph-bg">)<img [^>]*data-photo="golf-camps:[^"]*"[^>]*>',
                      lambda m: m.group(1) + '<img src="../assets/img/sl26-proshop-path.webp" width="2000" height="1333" '
                      'alt="Two golfers walking up the path to the Spring Lakes pro shop" fetchpriority="high" style="object-position:46% 58%">',
                      base, count=1)
    assert n == 1, ("shop page", "hero photo", n)
    s = camps_based_page(base, "Pro Shop", "The Spring Lakes pro shop online: golf apparel, shoes and accessories, with pick up at the pro shop or shipping.",
                         "Pro Shop Online", "Pro Shop", '<a href="../">Home</a> &nbsp;/&nbsp; Pro Shop', shop_main())
    s = re.sub(r'<link rel="canonical"[^>]*>', "", s)
    s, n = re.subn(r'<section class="page-hero"', '<section class="page-hero shop-hero"', s, count=1)
    assert n == 1, ("shop page", "hero class", n)  # a deeper shade: the garden photo is brighter than the others
    s, n = re.subn(r'<a href="\.\./shop/">Pro Shop</a>', '<a href="../shop/" aria-current="page">Pro Shop</a>', s)
    assert n == (2 if SHOP_PLACEMENT == "menu" else 0), ("shop page", "current page marks", n)
    s = staff_edits("shop/index.html", s)
    assert s.count(SHOP_URL) == 1, ("shop page", "one store link")
    for bad in ("—", "–", "$", "enquiry", "SLGC2026", *NOT_MARKS, "Piccione", "Pacas", "Golf Camps", "target=\"_blank\" rel=\"noopener\">Visit"):
        assert bad not in s, ("shop", bad)
    (OUT/"shop").mkdir(exist_ok=True)
    (OUT/"shop/index.html").write_text(s)

# pages built without the site footer: the old-address redirect stubs
NO_FOOTER = {"tournaments/index.html", "events-spring-lakes/index.html"}

def legal_links():
    """Privacy and Accessibility in every footer, and FORM_NOTICE under every form, on every built page.
    Runs after all pages are written, so each link gets the right ../ for its page's depth."""
    for f in sorted(OUT.glob("**/index.html")):
        rel_path = f.relative_to(OUT)
        if rel_path.parts[0] in {"tools", "_site"} or rel_path.parts[0].startswith("."): continue
        name = rel_path.as_posix()
        prefix = "../" * (len(rel_path.parts) - 1)
        s = f.read_text()
        if name in NO_FOOTER:
            assert "<footer" not in s and "<form" not in s, (name, "redirect stub")
            continue
        links = (f'<a href="{prefix}privacy/">Privacy</a> &nbsp;·&nbsp; <a href="{prefix}accessibility/">Accessibility</a> &nbsp;·&nbsp; ')
        s, n = re.subn(r'(<div class="footer-bottom"><span>[^<]*</span><span>)', lambda m: m.group(1) + links, s)
        assert n == 1, (name, "footer links", n)
        privacy = f'<a href="{prefix}privacy/">Privacy</a>'
        def notice(m):
            form = m.group(0)
            if 'class="ac-privacy"' in form:
                # the Junior Academy form already says how its details are used: the link joins that line
                form, k = re.subn(r'<p class="ac-privacy">([^<]*)</p>',
                                  lambda a: f'<p class="ac-privacy form-privacy">{a.group(1)} {privacy}</p>', form, count=1)
            else:
                form, k = re.subn(r'(<p class="form-note)', f'<p class="form-privacy">{FORM_NOTICE} {privacy}</p>' + r"\1", form, count=1)
            assert k == 1, (name, "form notice", form[:80])
            return form
        s = re.sub(r"<form\b.*?</form>", notice, s, flags=re.S)
        f.write_text(s)

def camp_button():
    # E6: waitlist form now; in December set "registration_open": true in tools/forms/config.json
    c = forms()
    if c.get("registration_open") and c.get("registration"):
        return f'<a class="btn btn-gold" href="{html.escape(c["registration"])}" target="_blank" rel="noopener">Register for camp</a>'
    if c.get("waitlist"):
        return f'<a class="btn btn-gold" href="{html.escape(c["waitlist"])}" target="_blank" rel="noopener">Join the 2027 waitlist</a>'
    return '<a class="btn btn-gold" href="../contact-us/">Inquire about camp</a>'

def league_href(code):
    return f"{APP_URL}/e/{code}" if code else f"{APP_URL}/e"

def league_hub(s, f):
    # the June list sent every league and the hub button to one Golf Genius club page; each one now opens the app
    assert APP_URL.startswith("https://") and not APP_URL.endswith("/"), ("APP_URL", APP_URL)
    for name, code in LEAGUES:
        assert code is None or re.fullmatch(r"[A-Z0-9]{6}", code), ("LEAGUES", name, code)
    # the whole row is the tap target on a phone (padding inside the link, same look as the June list)
    link = ('<li><a href="{}" target="_blank" rel="noopener" style="color:var(--navy);font-weight:600;'
            'display:block;padding:8px 0;margin:-8px 0">{}</a></li>')
    items = "".join(link.format(league_href(code), html.escape(name, quote=False)) for name, code in LEAGUES)
    items += link.format(f"{APP_URL}/app/events", "Events")  # My Events in the app, after the member signs in
    if SOFT:  # Cullen 2026-12-08: the club app is not open yet, so the lite form has no link into it
        items = "".join(f'<li style="color:var(--navy);font-weight:600">{html.escape(name, quote=False)}</li>' for name, _ in LEAGUES)
        items += '<li style="color:var(--navy);font-weight:600">Events</li>'
    s, n = re.subn(r'<p style="color:var\(--muted\);font-size:1\.04rem">Sign up for weekly leagues and member events through Golf Genius:</p>'
                   r'<ul class="reg-list">(?:(?!</ul>).)*?golfhub\.golfgenius\.com.*?</ul>',
                   lambda m: '<p style="color:var(--muted);font-size:1.04rem">Sign up for weekly leagues, see who is playing '
                             f'and check results in the club app:</p><ul class="reg-list">{items}</ul>', s, count=1, flags=re.S)
    s = s.replace("<p style=\"color:var(--muted);font-size:1.04rem\">Sign up for weekly leagues, see who is playing and check results in the club app:</p>",
                  "<p style=\"color:var(--muted);font-size:1.04rem\">Weekly league sign up, who is playing and results will live in the club app:</p>", 1) if SOFT else s
    assert n == 1, (f, "league list", n)
    def hub_button(m):
        if SOFT:  # a muted label, not a link: no href, no tap target, not focusable
            return ('<p role="note" style="margin-top:1.4rem;color:#323C60;font-style:italic;'
                    'font-weight:600;font-size:1.04rem">Club app coming soon</p>')
        return f'<a class="btn btn-navy"{m.group(1)} href="{APP_URL}/app"{m.group(2)}>Open the club app</a>'
    s, n = re.subn(r'<a class="btn btn-navy"([^>]*) href="https://golfhub\.golfgenius\.com/[^"]*"([^>]*)>Open the League Hub</a>',
                   hub_button, s, count=1)
    assert n == 1, (f, "league hub button", n)
    assert "golfgenius" not in s, (f, "Golf Genius link left")
    return s

def sub(s, old, new, f):
    assert old in s, (f, old[:60])
    return s.replace(old, new)

def cut(s, start, end, new, f):
    i = s.find(start); j = s.find(end, i)
    assert i >= 0 and j > i, (f, start[:50])
    return s[:i] + new + s[j:]

# Home page Golf Academy band (Cullen 2026-12-10, option B), under the wide Junior Golf card
HOME_ACADEMY_BAND = ('<div class="home-academy"><h3 class="script">Golf Academy</h3>'
                     '<div class="home-academy-body"><p>Private lessons, custom club fitting and clinics with our PGA of Canada professionals.</p>'
                     '<a class="link-arrow" href="golf-academy/">Meet the Pros <svg width="16" height="16" viewBox="0 0 24 24" fill="none" '
                     'stroke="currentColor" stroke-width="2"><path d="M5 12h14M13 6l6 6-6 6"/></svg></a></div></div>')
HOME_ACADEMY_CSS = """
/* home page: wide Junior Golf card plus Golf Academy band (2026-12-10) */
.home-jr{display:grid;grid-template-columns:1.2fr 1fr}
.home-jr .course-art{height:auto;min-height:320px}
.home-jr .course-body{padding:40px 44px;display:flex;flex-direction:column;justify-content:center;align-items:flex-start}
.home-academy{margin-top:22px;background:#fff;border:1px solid var(--line);border-left:3px solid var(--gold);border-radius:0 var(--radius) var(--radius) 0;display:grid;grid-template-columns:1.2fr 1fr;align-items:center}
.home-academy h3{font-size:1.9rem;margin:0;padding:30px 32px}
.home-academy-body{padding:30px 44px 30px 42px}
.home-academy p{margin:0 0 .8rem;color:var(--muted)}
.home-jr .course-body p,.home-academy p{font-size:1rem}
.home-jr .link-arrow,.home-academy .link-arrow{min-height:44px;margin:-12px 0}
.section-head:has(+.home-jr) h2,.section-head:has(+.home-jr) p{text-wrap:balance}
@media(max-width:900px){.home-jr{grid-template-columns:1fr}.home-jr .course-art{min-height:220px}.home-jr .course-body{padding:24px 26px 30px}
.home-academy{grid-template-columns:1fr}.home-academy h3{padding:24px 26px 6px 23px}.home-academy-body{padding:0 26px 24px 23px}}
"""

def edit(f, s):
    if f == "index.html":
        s = sub(s, '<div class="badge"><div class="b-num">10</div><div class="b-txt">Years of Spring Lakes</div></div>', "", f)
        s = re.sub(r'<video src="assets/video/[^"]*"[^>]*poster="([^"]*)"[^>]*></video>',
                   r'<img src="\1" alt="Aerial view over Spring Lakes">', s)
        assert "<video" not in s, f
        s = cut(s, '<section class="cta-band">', "<footer", "", f)
        # the hero title is the page heading: an h1 that looks the same as the June div (HERO_H1_CSS)
        s = sub(s, '<div class="hero-title reveal in d1">Spring Lakes</div>', '<h1 class="hero-title reveal in d1">Spring Lakes</h1>', f)
        # E10: the camps card becomes Junior Golf
        s = sub(s, "<p>Junior camps each season, a real pathway for young golfers. 2026 weeks are now sold out.</p>",
                "<p>Summer camp, Operation 36 and the junior academy, a real pathway for young golfers.</p>", f)
        s = sub(s, 'href="golf-camps/">Camp Info <svg', 'href="junior-golf/">Junior golf <svg', f)
        # E1: weddings are no longer offered
        s = sub(s, "From junior pathways to weddings on the moraine,", "From junior pathways to golf days on the moraine,", f)
        s = sub(s, ">Weddings &amp; Events</h3><p>Weddings, corporate days and celebrations, framed by 45 lakes and open sky.</p>",
                ">Events &amp; Golf Days</h3><p>Corporate days, golf tournaments and celebrations, framed by 45 lakes and open sky.</p>", f)
        assert "edding" not in s, f
        s, n = re.subn(r'<article class="course-card reveal d2"><div class="course-art"><img src="assets/img/g15\.webp" alt=""></div><div class="course-body">'
                       r'<h3 class="script"[^>]*>Events &amp; Golf Days</h3>.*?</article>', "", s, count=1, flags=re.S)
        assert n == 1, (f, "events card")
        s = sub(s, '<span class="eyebrow reveal">Events &amp; Academy</span>', '<span class="eyebrow reveal">Academy &amp; Juniors</span>', f)
        s = sub(s, "From junior pathways to golf days on the moraine, Spring Lakes hosts the moments that matter.</p></div><div class=\"card-grid\">",
                "From first lessons to a real junior pathway, our PGA&nbsp;of&nbsp;Canada professionals teach golfers of every age.</p></div><div class=\"card-grid two\">", f)
        # 2027 forms: categories differ by tier, so no blanket "unlimited golf" claim
        s = sub(s, "Unlimited golf across three courses, a clubhouse built for the whole family, and a calendar that fills the season, with no hidden minimums.",
                "Three championship courses, a clubhouse built for the whole family, and a calendar that fills the season, with no clubhouse minimums.", f)
        # review item 16 + perks note (2026-10-16): dining is for members and their guests; no feature list in public copy
        s = sub(s, '<span class="eyebrow reveal">Clubhouse &amp; Dining</span>', '<span class="eyebrow reveal">The Clubhouse</span>', f)
        s = sub(s, '>Patios, Plates &amp; Long Summer Evenings</h2>', '>Long Summer Evenings on the Back Patio</h2>', f)
        s = sub(s, 'A relaxed clubhouse for members and their guests, with classic flavours and a few creative twists from the kitchen. Wind down after a round or settle in on the patio for the evening.',
                'A relaxed clubhouse for members and their guests. Wind down after a round or settle in on the back patio for the evening.', f)
        s = sub(s, '<a class="btn btn-ghost-navy" href="food-beverage/">Explore Dining</a>',
                '<a class="btn btn-ghost-navy" href="memberships/?interest=social#inquire">Make a membership inquiry</a>', f)
        s, n = re.subn(r'<div class="perks">.*?</p></div></div>(?=<div style="display:flex)', "", s, count=1, flags=re.S)
        assert n == 1 and "Zero Clubhouse Minimums" not in s, (f, "perks")
        # Academy & Juniors (Cullen 2026-12-10, option B): no usable Academy photo, so the Academy card goes and the
        # Academy becomes a text band under one wide Junior Golf card (photo left, words right)
        s, n = re.subn(r'<div class="card-grid two"><article class="course-card reveal"><div class="course-art"><img src="assets/img/g05\.webp" alt=""></div>'
                       r'.*?</article><article class="course-card reveal d1">(<div class="course-art"><img src="assets/img/g26\.webp" alt=""></div>.*?</article>)</div>',
                       lambda m: '<article class="course-card reveal home-jr">' + m.group(1) + HOME_ACADEMY_BAND, s, count=1, flags=re.S)
        assert n == 1 and "g05.webp" not in s, (f, "academy card")
    if f == "memberships.html":
        i = s.find('<main id="main">') + len('<main id="main">')
        j = s.find('<section><div class="container narrow"><div class="section-head center"><span class="eyebrow reveal">Inquire')
        assert i > 20 and j > i, f
        s = s[:i] + ('<section><div class="container narrow center"><span class="eyebrow reveal">Membership</span>'
          '<h2 class="reveal d1" style="font-size:clamp(2rem,4vw,3rem)">Membership by inquiry</h2>'
          '<p class="lead-text reveal d2" style="margin:1rem auto 0">Spring Lakes is a private club. Tell us a little about how you '
          'like to play and our team will be in touch with current availability and the details for the membership that suits you.</p>'
          '<div class="reveal d3" style="margin-top:1.6rem"><a class="btn btn-gold" href="#inquire">Make an Inquiry</a></div>'
          '</div></section>') + s[j:]
        s = sub(s, '<div class="field"><label for="if-m">Message</label>',
          '<div class="field"><label for="if-t">What are you interested in?</label><select name="interest" id="if-t">'
          '<option value="">Choose one</option><option>Playing membership</option><option>Junior golf</option>'
          '<option>Social membership (clubhouse)</option><option>Not sure yet</option></select></div>'
          '<div class="field"><label for="if-y">When would you like to join?</label><select name="year" id="if-y">'
          '<option value="">Choose one</option><option>2027 season</option><option>2028 or later</option></select></div>'
          '<div class="field"><label for="if-r">Referred by a member? (optional)</label><input name="referral" id="if-r" type="text"></div>'
          # Laura 2026-12-11: two optional answers; the index is kept as typed, so a plus index stays +1.3
          '<div class="field"><label for="if-c">Current club (optional)</label><input name="club" id="if-c" type="text" maxlength="120"></div>'
          '<div class="field"><label for="if-h">Handicap index (optional)</label><input name="index" id="if-h" type="text" maxlength="10" '
          'placeholder="For example 12.4, or +1.3 for a plus index"></div>'
          '<div class="field"><label for="if-m">Message</label>', f)
        # E7: the form posts to the Membership Inquiries sheet, which keeps name, email, interest, year, referral, club and index,
        # so phone and message come off rather than being dropped silently
        s, n = re.subn(r'<div class="field"><label for="if-p">Phone</label>.*?</div>', "", s, count=1, flags=re.S)
        assert n == 1, (f, "phone field")
        s, n = re.subn(r'<div class="field"><label for="if-m">Message</label><textarea[^>]*></textarea></div>', "", s, count=1)
        assert n == 1, (f, "message field")
        s = sub(s, '<form class="inquiry-form" data-subject="Spring Lakes membership inquiry">',
                '<form class="inquiry-form" id="mem-inquiry"' + wired_form("membership", "if-w"), f)
        s = s.replace("</body>", '<script src="../assets/js/inquiry.js" defer></script></body>', 1)
    if f == "dining.html":
        # E14 (Cullen, 2026-10-28): social membership goes through the membership inquiry form, not its own form here
        s = sub(s, "Get in touch and we will share the details.",
                '<a href="../memberships/?interest=social#inquire" style="color:var(--gold)">Make a membership inquiry</a> and our team will share the details.', f)
        s, n = re.subn(r'<div class="perk reveal d2"><div class="ic">(.*?)</div><h3>Social Membership</h3><p>.*?</p></div>',
                       r'<div class="perk reveal d2"><div class="ic">\1</div><h3>On the Course</h3><p>The beverage cart runs daily, so a cold drink is never far from the next tee.</p></div>',
                       s, count=1, flags=re.S)
        assert n == 1, (f, "social perk")
        s = cut(s, '<section><div class="container narrow"><div class="section-head center"><span class="eyebrow reveal">Inquire', "</main>", "", f)
        assert "Ask about social membership" not in s, f
        # review 2026-10-16 item 4: no restaurant hours or menu PDFs on a public page (dining is for members and guests)
        reserve = ('<div id="reserve" class="rv"><p class="rv-note">To reserve a table, call the clubhouse at 905-640-3633.</p></div>'
                   if dining_exec() else "")
        s = cut(s, '<div class="hours">', '</div></div></section>', reserve, f)
        assert "Restaurant-Menu" not in s and "Wine-List" not in s and "11am" not in s, f
    if f == "dining.html" and dining_exec():
        s = s.replace("</body>", '<script src="../assets/js/dining-rules.js" defer></script>'
                      '<script src="../assets/js/dining-api.js" defer></script>'
                      '<script src="../assets/js/dining.js" defer></script></body>', 1)
    if f == "dining.html":
        # hours, menu and wine list come off above (review 2026-10-16 item 4)
        # review item 17: dining is for members and their guests
        s = sub(s, "Dining is reserved for members.", "Dining is for members and their guests.", f)
    if f == "golf-camps.html":
        s = sub(s, "All 2026 camp weeks are sold out", "2027 camp dates are coming soon", f)
        s = re.sub(r"Thank you\. Every week of our 2026 junior camps has been filled\. To join the waitlist or to hear first when 2027 dates open,",
                   "Our 2026 camps were a full house. To hear first when 2027 dates and registration open,", s)
        s = s.replace("Join the Waitlist", "Get on the List")
        # E10 option A (Cullen, 2026-10-17): this page is Junior Golf, with camp, Operation 36 and the junior academy
        s = sub(s, "<h1>Spring Lakes Camps 2026</h1>", "<h1>Junior Camps</h1>", f)
        s = sub(s, "<title>Golf Camps | Spring Lakes Golf Club</title>", "<title>Junior Camps | Spring Lakes Golf Club</title>", f)
        s = sub(s, "&nbsp;/&nbsp; Golf Camps</div>", '&nbsp;/&nbsp; <a href="../junior-golf/">Junior Golf</a> &nbsp;/&nbsp; Junior Camps</div>', f)
        s = re.sub(r'<meta name="description" content="[^"]*">',
                   '<meta name="description" content="Spring Lakes summer camp 2027 for golfers aged 6 to 14, taught by our PGA of Canada professionals.">', s, count=1)
        # option A (Cullen, 2026-10-16): the 2027 flyer in place of the old poster, with a sign-up card
        s = sub(s, '<div class="figure-frame" style="aspect-ratio:3/4;max-width:430px"><img src="../assets/img/camp-2026.webp" alt="Spring Lakes Camp 2026 poster">',
                '<div class="figure-frame" style="aspect-ratio:4/5;max-width:460px"><img src="../assets/img/camp-2027-flyer.jpg" alt="Spring Lakes Summer Camp 2027 flyer: ages 6 to 14, 9 am to 4 pm, four weeks in July and August">', f)
        s, n = re.subn(r'<div class="gate reveal".*?Call 905-640-3633</a></div></div>',
                       '<div class="camp-card reveal"><h2>Summer camp 2027</h2><p>Four weeks for golfers aged 6 to 14, taught by our PGA of Canada professionals. '
                       f'Spots are first come, first served.</p><div class="camp-btns">{camp_button()}'
                       '<a class="btn btn-ghost-navy" href="tel:9056403633">Call 905-640-3633</a></div>'
                       '<a class="camp-pdf" href="../assets/docs/2027-Camp-Flyer.pdf" target="_blank" rel="noopener">Download the flyer (PDF)</a></div>', s, count=1, flags=re.S)
        assert n == 1, (f, "camp gate")
        s = sub(s, '<main id="main"><section><div class="container split"', '<main id="main"><section id="camp"><div class="container split"', f)
        s = sub(s, "</div></div></section></main>", "</div></div></section>" + JUNIOR_MORE + "</main>", f)
        s = sub(s, "<h2>Looking for Year-Round Junior Golf?</h2><p>Beyond summer camps, our academy runs junior development programs and a performance pathway all season long.</p>",
                "<h2>Looking for Private Lessons?</h2><p>Our professionals also teach juniors one on one, booked online through CoachNow.</p>", f)
    if f == "events.html":
        # weddings are no longer offered (Laura, 2026-10-16, E1)
        s = sub(s, "Weddings, corporate functions and celebrations at Spring Lakes", "Corporate functions, golf days and celebrations at Spring Lakes", f)
        s = s.replace(">Weddings and Functions<", ">Events and Functions<")
        s = sub(s, "Spring Lakes hosts weddings, corporate days and celebrations", "Spring Lakes hosts corporate days, golf tournaments and celebrations", f)
        s, n = re.subn(r'<article class="course-card reveal"><div class="course-art"><img src="(?:\.\./)?assets/img/g05\.webp" alt=""></div>'
                       r'<div class="course-body"><h3 class="script"[^>]*>Weddings</h3>.*?</article>', "", s, count=1, flags=re.S)
        assert n == 1, (f, "weddings card")
        s = sub(s, '<div class="card-grid"><article class="course-card reveal d1">', '<div class="card-grid two"><article class="course-card reveal">', f)
        assert "edding" not in s, f
    if f == "golf-academy.html":
        s = s.replace(" Winter lesson programs available.", "")
        s, n = re.subn(r'<a class="link-arrow pro-extra" href="(?:\.\./)?assets/docs/Winter-[^"]*\.pdf".*?</a>', "", s, flags=re.S)
        assert n == 2, (f, "winter links", n)
        s = sub(s, "Yardage clinics, winter lesson programs and junior pathways", "Yardage clinics and junior pathways", f)
        assert "winter" not in s.lower(), f
        s = sub(s, "Dialed-in fittings with Head Fitter Luke Roth using", "Dialed-in fittings with our head fitter using", f)
    if f == "contact.html":
        s = sub(s, '<h3 style="font-size:1.5rem;margin:34px 0 6px">Staff Directory</h3>',
                '<div id="hours-wrap" class="hours-public" hidden><h3 style="font-size:1.5rem;margin:0 0 6px">Hours</h3>'
                '<div id="hours-box" class="hr-list" data-scope="public" aria-live="polite"></div></div>'
                '<h3 style="font-size:1.5rem;margin:34px 0 6px">Staff Directory</h3>', f)
        s = s.replace("</body>", '<script src="../assets/js/content.js" defer></script><script src="../assets/js/inquiry.js" defer></script></body>', 1)
        # go-live audit 2026-12-07, blocker 2: the contact form posts to the inquiry script as form "contact"
        s, n = re.subn(r'<form class="inquiry-form"(?: data-to="[^"]*")? data-subject="Spring Lakes website inquiry">',
                       lambda m: '<form class="inquiry-form" id="contact-form" data-subject="Spring Lakes website inquiry"'
                       + wired_form("contact", "ct-w"), s, count=1)
        assert n == 1, (f, "contact form tag")
        s = re.sub(r' ·\s*<a href="mailto:[a-z]+@springlakesgolf\.com"[^>]*>[a-z]+@springlakesgolf\.com</a>', "", s)
        assert not re.search(r'(braeden|luke|cullen|rhys|laura|ashley|kelly|chris)@', s), f
        # review item 16 / E14: no separate dining topic; social membership goes through the membership inquiry
        s = sub(s, '<option>Golf lessons</option><option>Dining</option>', '<option>Golf lessons</option>', f)
        # house rule: public copy says "our team", not staff names; same extensions, by department
        s, n = re.subn(r'<h3 style="font-size:1.5rem;margin:34px 0 6px">Staff Directory</h3>(?:<div class="staff-row">.*?<div class="s-ext">[^<]*</div></div>)+',
                       '<h3 style="font-size:1.5rem;margin:34px 0 6px">Departments</h3>' + "".join(
                           f'<div class="staff-row"><div><div class="s-name">{d}</div><div class="s-role">{r}</div></div><div class="s-ext">Ext. {x}</div></div>'
                           for d, r, x in (("Pro Shop", "Tee times, lessons and club fitting", 234),
                                           ("Clubhouse and Events", "Membership inquiries and events", 236),
                                           ("Food and Beverage", "For members and their guests", 225),
                                           ("Course Maintenance", "Course conditions", 243))), s, count=1, flags=re.S)
        assert n == 1 and not re.search(r"Piccione|Yake|McNeill|Contois", s), (f, "staff directory")
    if f == "golf.html":
        s = re.sub(r'<a [^>]*href="assets/docs/[A-Za-z]+-Scorecard\.pdf"[^>]*>.*?</a>', "", s)
        s = re.sub(r'<a [^>]*href="\.\./assets/docs/[A-Za-z]+-Scorecard\.pdf"[^>]*>.*?</a>', "", s)
        assert "Scorecard.pdf" not in s, f
    if f == "members.html":
        s = re.sub(r'<script>\(function\(\)\{var fm=document\.getElementById\("memform"\).*?</script>', "", s, flags=re.S)
        s = cut(s, '<div id="memgate"', '<div id="memarea"', '<p class="preview-note">Preview: at launch this page sits behind the '
                'member password, checked on the server. Member documents (calendar, renewal forms) are added then.</p>', "members")
        s = sub(s, '<div id="memarea" hidden>', '<div id="memarea">' + TEE_BAND + this_week(MAILS, WEEK)
                + ("" if HIDE_MEMBER_EVENTS else member_events().replace('<div class="container">', '<div class="container">' + club_events(), 1)), f)
        s, n = re.subn(r'<section id="book" class="bg-cream">.*?</section>', "", s, count=1, flags=re.S)
        assert n == 1, (f, "old tee time section")
        s = sub(s, '</section><section><div class="container split"><div class="figure-wrap reveal"><div class="figure-frame ratio-54"><img src="../assets/img/member-leagues.webp"',
                '</section>' + lost_found() + '<section id="leagues"><div class="container split"><div class="figure-wrap reveal"><div class="figure-frame ratio-54"><img src="../assets/img/member-leagues.webp"', f)
        s = league_hub(s, f)
        s = s.replace("</body>", '<script src="../assets/js/weather.js" defer></script><script src="../assets/js/content.js" defer></script>'
                      '<script src="../assets/js/inquiry.js" defer></script></body>', 1)
        k = s.find("Member Documents"); i = s.rfind("<section", 0, k); j = s.find("</section>", k) + len("</section>")
        assert k > 0 and i > 0, f
        s = s[:i] + s[j:]
        s = re.sub(r'<p class="note"[^>]*>Prefer a paper form\?.*?</p>', "", s, flags=re.S)
        s = re.sub(r'<select([^>]*id="[^"]*")[^>]*>(?:(?!</select>).)*?Junior Intermediate.*?</select>',
                   lambda m: '<input type="text"' + m.group(1) + ' name="rn-cat">', s, count=1, flags=re.S)
        # the old category list is gone (the Club Events list names a Junior Intermediate championship)
        assert not re.search(r"<option[^>]*>[^<]*Junior Intermediate", s), f
        # match the final 2027 membership forms
        s = sub(s, "<li>Juniors are 17 and under and may only play accompanied by an adult member.</li>",
                "<li>Junior memberships are for golfers 18 and under and must be linked to an adult membership. Junior tee times start from 11 am and juniors may not use carts, unless approved by management.</li>"
                "<li>Junior and junior intermediate members may bring up to two guests per visit, unless approved by management.</li>", f)
        s = sub(s, "One form for every category. Send it through and the office will confirm your renewal and arrange payment by e-transfer, cheque or another method.",
                "One form for every category. Renewals are due by January 15, 2027, and payment by January 31, 2027. Send it through and the office will confirm your renewal and arrange payment.", f)
        s = sub(s, "<option>E-transfer</option><option>Cheque</option><option>Call me to arrange</option><option>Other</option>",
                "<option>E-transfer</option><option>One cheque (by January 31)</option><option>Two cheques (January 31 and March 31)</option>"
                "<option>Credit card (service fee applies)</option><option>Call me to arrange</option>", f)
        if MEMBER_PIECES["renewal_form"]:
            # go-live audit 2026-12-07, blocker 2: the renewal form posts to the inquiry script as form "renewal"
            # (the June tag also has a data-to address list, which the build drops; match with or without it)
            s, n = re.subn(r'<form class="inquiry-form reveal d2"(?: data-to="[^"]*")? data-subject="Spring Lakes membership renewal">',
                           lambda m: '<form class="inquiry-form reveal d2" id="renewal-form" data-subject="Spring Lakes membership renewal"'
                           + wired_form("renewal", "rn-w"), s, count=1)
            assert n == 1, (f, "renewal form tag")
        else:
            s, n = re.subn(r'(<section id="renew">.*?)<form class="inquiry-form[^"]*"[^>]*data-subject="Spring Lakes membership renewal">.*?</form>',
                           lambda m: m.group(1) + '<p class="center">To renew, call the clubhouse at <a href="tel:9056403633">905-640-3633</a>.</p>',
                           s, count=1, flags=re.S)
            assert n == 1, (f, "renewal form")
            s = s.replace("Send it through and the office will confirm your renewal and arrange payment.",
                          "Our team will confirm your renewal and arrange payment.")
    return s

if __name__ == "__main__":
    build()
    # say which form was built, and when the shell's SLG_LAUNCH overrode the LAUNCH line in this file
    print("built", OUT, "| launch form:", LAUNCH + (" (from SLG_LAUNCH; unset it to use the file)" if os.environ.get("SLG_LAUNCH") else ""))
