# Direction: photo-refresh-dec10

Kind: web. Written 2026-12-10, before any build. Checked by `python3 ~/CullenAI/.brain/chief/design.py contract <this file>`.
Standards: `~/CullenAI/Knowledge/Design-Standards.md`. If a block reads like a mood, the direction is not decided yet.

## PIECE
Four photo slots on the lite staff preview of springlakesgolf.com (springlakesgolf.github.io/website): the Golf Academy page hero (1440x484 desktop, 375x436 phone, under the navy page-hero scrim), the three course cards on Home (365x220) and Golf (553x369), the Junior Golf hero (shared with Junior Camps and Junior Academy, same hero box), and the Member's Area hero (same hero box). Seen first by Braeden and Laura at sign-off, then by members and the public. Layout, copy, scrim and type stay exactly as built.

## THESIS
Every photo shows what the words above it promise: adults practising on the Academy page, coaches teaching a group on the Junior page, three course cards that read as one set, and a Member's Area that opens on the most striking aerial the club owns. It refuses the stand-in look of a landscape photo sitting under a heading about people, and refuses a card row where one photo is lit differently from the other two.

## OWN-WORLD
Rich Nixx Media 2026 photos only (plus the 2022 autumn drone pair already used for the home hero), real Spring Lakes ground, no stock. Navy #323C60 scrim over heroes, gold eyebrow, Cormorant headline, unchanged. No old flying heron, no 10 Years badge, no signs, no food or bar on these pages. Juniors only from the Summer Camp set where consent was collected at registration.

## FIRST VIEW
Hero: the photo's subject sits in the upper two thirds so the eyebrow and H1 at the bottom left stay readable over the scrim; on phones the crop keeps the people (or the ponds) in the middle third. Cards: the three course photos read as one row at a glance, same altitude, same light, then the course name.

## OPTIONS
One round per slot, 2 to 4 real photos each, rendered at shipping size in one picker page.
- A: Academy hero: adults warming up in a row on the range in low evening light (Ryder Cup RSN06191); or golfers at the range yardage boards (RSN06194); or two adults on a green, one helping the other line up (RSN08101).
- B: Course cards: East goes back to the original drone shot from the same set as North and South; or North and South switch to Rich's evening drone shots from the same flight as the East dusk shot.
- C: Junior hero: a coach demonstrating a swing to a line of campers (Summer Camp _RSN0721 or _RSN0720); the coach setting a junior's grip (coach-grip, _RSN0642, moved from the Academy); or campers hitting on the range with coaches among them (_RSN0782).
- D: Members hero: sunset sun flare over the bunkers (golden-flare); morning light over two ponds and pines (morning-ponds); the 2022 autumn aerial, wide (twin of the home hero); or golden evening fairways (golden-fairways).

## CHECKS
Design-Standards: website and photography sections. Automatic: `python3 tools/build.py`, `tools/test_build.py`, `tools/test_photo_words.py`, `tools/photos/test_proshop.py`, `tools/test_junior.py`; webcheck.py at 390, 768 and 1440 on the four pages; a look in the browser pane at 1440 and 375.

## FINISH
The `design-review` agent, which did not design it, reviews the render before he sees it. Logged with design.py log.
