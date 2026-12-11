# Photo refresh (2026-11-18)

The site now runs on the Rich Nixx Media 2026 photos. Picks and the do-not-use list: `tools/photos/PICKS.md`.

## How it works
- `tools/photos/manifest.py` lists every photo: an id, the original on the photo drive, an optional crop, and its alt text.
- `tools/photos/export.py` turns the originals into web files in `tools/photos/img/` (WebP: 2000 px under 400 KB, 1200 px `-m`, 800 px `-t`). It needs Spring Lakes Media Drive 1 (`E:\Spring Lakes Photos`). The exported files are committed, so nothing else needs the drive.
- `tools/photos/photos.py` puts them on the pages: one photo per image slot (with its alt text and crop position for desktop and phone), the course gallery, and the photo viewer (`tools/photos/gallery.js`).
- `tools/build.py` calls it, so a rebuild on the Mac keeps the new photos even though the June source folder still has the old ones. On the PC, where the June source folder does not exist, `python tools/photos/photos.py` applies the same thing to the built pages.
- Two settings at the top of `photos.py`: `HERO` (home hero: O the original, or A to E) and `GALLERY` (layout A to C).

## Cullen's picks (2026-11-18)
- Home hero: he asked for a bigger property shot like the original, and to keep the original if no new photo beat it. None did (the two widest new shots have a road and ploughed field, or the parking lot, in frame), so `HERO = "O"` keeps the original autumn aerial (`tools/photos/img/hero-aerial.jpg`). The closest new shot is exported as `property-sky` (option E) if he wants to switch.
- Gallery: layout C, three sections.
- Courses: Canada Day Men's Night and the Club Championship were both played on the East. The Canada Day set also has photos from all three courses, so no photo is confirmed as North or South.

## To change a photo
1. New photo: add a line to `manifest.py`, then `python tools/photos/export.py`.
2. Point the slot (or the gallery list) at its id in `photos.py`. `--pos` is the crop position on desktop, `--pos-m` on phones.
3. `python tools/photos/photos.py` (PC) or `python3 tools/build.py` (Mac), check the page, commit.

## Slot map
| Page | Slot | Photo id | What it shows |
|---|---|---|---|
| Home | hero | `hero-aerial.jpg` (option O, the original) | Autumn aerial with the island green, ponds and fairways |
| Home | about figure | `island-green` | Island green beside the clubhouse, from the air |
| Home, Golf | North course card | `golden-fairways` | Club Championship evening drone shot (2026-12-10, Cullen's pick; was the old June photo) |
| Home, Golf | South course card | `south-sunset` | Club Championship evening drone shot, bunkers, pond and fairways (2026-12-10; Mac copy made from the 800 px thumb, see below) |
| Home, Golf | East course card | `dusk-fairway` | Drone shot of the East Course at dusk (Club Championship flight, 2026-12-08; was `green-big-sky`) |
| Home | clubhouse and dining teaser | `clubhouse-fountain` | The clubhouse across the pond and fountain (2026-12-06; was a pro shop photo) |
| Home | Academy card | none (removed 2026-12-10) | The Academy card is gone; Golf Academy is a text band under the Junior Golf card (Cullen's pick, option B; was `academy-panel-card.webp`) |
| Home | Junior Golf card | `coach-watching` | One wide card (photo left, words right): a young golfer finishing a swing while a coach watches, position 50% 15% (2026-12-10, Cullen's pick; was `bunker-blue-sky`) |
| Golf | hero | `property-wide` | Wide over the property, island green and clubhouse |
| Golf Academy | hero | `academy-panel.webp` | Navy panel with sparse contour lines, no photo, positions 50% 35% desktop and 70% 50% phone (2026-12-10, Cullen's pick; was `coach-grip`) |
| Junior Golf, Junior Camps, Junior Academy | hero | `camp-range` | Campers hitting on the range with coaches among them, Summer Camp `_RSN0782` (2026-12-10, Cullen's pick; was `bunker-blue-sky`) |
| Memberships | hero | `clubhouse-green` | Clubhouse across a green, Canada flag pin |
| Contact | hero | `clubhouse-aerial` | Clubhouse and island green from the air |
| Dining | hero | `clubhouse-fountain` | Clubhouse across the pond and fountain |
| Dining | figure | `plated-dish` | A plated braised short rib dish, Member Guest dinner `_RSN5069`, cropped to remove a place card (2026-12-08, Cullen's pick; dining page only; was `clubhouse-green`) |
| Members | hero | `golden-flare` | The sun setting over fairways and bunkers, from the air (2026-12-10, Cullen's pick; was `members-putting`) |
| Members | events card, corporate and golf days | `teams-proshop` | Both Ryder Cup teams in front of the pro shop |
| Members | events card, social celebrations | `banquet-room` | Members in the banquet room (members area only) |
| Members | leagues figure | `handshake-green` | Four players shaking hands on a green |
| Course Gallery | hero | `ponds-wide` | Wide aerial with ponds |
| Course Gallery | 33 photos | see `LAND`, `CLUB`, `PLAY` in `photos.py` | Land first, then the clubhouse and pro shop, then members at play |

## Dec 10 2026 refresh (Cullen's picks)
- Course cards: North `golden-fairways`, South `south-sunset`, East `dusk-fairway`, all from the Club Championship evening drone flight (same light). Course identity is not logged by Rich; Cullen accepted that.
- South card source: `DJI_20260712202527_0109_D` is on the PC SSD only. The Mac has the 800 px picker thumb, so `sl26-south-sunset*.webp` here are cropped from that thumb and upscaled (soft on retina). On the PC run `python tools/photos/export.py south-sunset` (manifest has the real source and crop) for the crisp copy, then rebuild.
- Junior Golf hero: `camp-range` (Summer Camp `_RSN0782`, 1600 px web copy in Web Picks). Consent at camp registration (Cullen, 2026-12-04). The home Junior Golf card is unchanged.
- Member's Area hero: `golden-flare`, positions 50% 72% desktop (keeps the parking lot out of the 3:1 crop; 50% 30% shows the sun glow but also the lot), 45% 50% phone (the lot is small under the scrim).
- Golf Academy hero stays `coach-grip`. Searched for an adult lesson, TrackMan or fitting photo in Canada Day (796), Member Guest (1392), the 10 Year Shoot (29), Summer Camp (543), the Ryder Cup gallery and iPhone Unsorted: none exist. Ask Rich for lesson or fitting shots at the next shoot.

## Golf Academy panel and Junior card (2026-12-10, round 5)
- Golf Academy hero and the home Academy card now use a navy panel with sparse contour lines (Damascus style, lines a few shades lighter than the navy), not a photo. Cullen rejected every coaching photo option (ours and stock) and the drawn launch monitor screens, then picked option A, navy lines. Files: `tools/photos/img/academy-panel.webp` (2000x1333) and `academy-panel-card.webp` (1200x478), made by `gen.py` in the gitignored `tools/design-options/academy/r4/`. Alt is empty because the panel is decorative.
- The PGA of Canada and TPI marks are not on it. The only PGA of Canada file on hand is a 275 px emblem we reversed to white ourselves, and their branding rules (1 inch minimum, clear space, no graphic portion alone) do not confirm reversed use; the TPI badge comes from a personal Level 1 certificate. Add them as an HTML overlay once official files are cleared (white versions and overlay CSS in `r4/`).
- Home Junior Golf card is `coach-watching` at 50% 15% (desktop and phone), moved from the Academy card. `coach-grip` and `bunker-blue-sky` are no longer on any page.
- `build.py` now keeps `.design/` (it used to wipe it on every build, which lost the direction contracts). `candidates.py` gained the North and South course card slots; `library.py` dropped `aerial-sunset-bunkers`, now `south-sunset` in the manifest.

## Home Academy card removed (2026-12-10, round 7)
- Cullen: no Academy photo, so the home Academy card goes. He picked option B of three (A navy text tile, B wide card plus band, C text beside one photo): the Junior Golf card is now one full width card (photo left, words right) and Golf Academy is a white band under it with a gold left rule, one line ("Private lessons, custom club fitting and clinics with our PGA of Canada professionals.") and the Meet the Pros link. Phone: card, then band.
- Where: `build.py` `HOME_ACADEMY_BAND` and `HOME_ACADEMY_CSS` (the June `g05` card is cut in `edit()`); the `g05` row left `photos.py` home slots and `home:g05` left `candidates.py`. `academy-panel-card.webp` is no longer shipped (source kept in `tools/photos/img/`). The Golf Academy page hero is unchanged (`academy-panel.webp`). Option renders: `~/Downloads/Marketing & Promotions/Website Photo Options 2026-12-10/home-academy-section-option-A..C.jpg`.

## Photo matches the words (checked 2026-11-18, at Cullen's request)
Every slot was checked against the heading and copy beside it and against its own alt text, at desktop and phone crops.
- Changed: the home clubhouse and dining teaser showed fairways from the air; it now shows the clubhouse (`clubhouse-path`). In the gallery, the team photo moved from The Clubhouse to Members at Play, and `clubhouse-path` joined The Clubhouse (the bunker shot left the gallery to keep the rows even; it is still the Golf Academy hero).
- Closest available, not a true match: the Golf Academy card and hero show members playing short game shots, because the library has no lesson, range or fitting photos. The Junior Golf card and hero show a bunker with no people, because new junior photos wait on consent.

## Kept the old photo, and why
- Home hero (`hero-aerial.jpg`): Cullen's pick, see above.
- North and South course cards (`course-north.webp`, `course-south.webp`): both events were on the East, so no new photo is confirmed as North or South. Swap when a photo is known to show that course.
- Pro portraits on the Golf Academy page: staff headshots are not in the new library.
- Junior Golf page (`camp-2027-flyer.jpg`, `member-junior.webp`, `junior-lesson.jpg`): no new junior photos until photo consent is confirmed. The page hero and the home card use a course photo with no people.

## Photo picker (staff edit mode, 2026-11-21)
In "Suggest an edit" mode, tapping a photo (or the background of a page's top banner) opens a panel of other photos that fit that spot. Picking one and pressing "Use this photo" adds a row to the Edits tab: Section `Photo pick: <slot>`, Current text `Photo: <file there now>`, Requested change `Use photo: sl26-<id>.webp (photo id <id>)` plus any note. The staff-edits Action never sends these to Claude; it marks them Needs Cullen with the slot and photo id.
- To apply a pick: in `tools/photos/photos.py` point that slot at the photo id (slot ids are `<page or home>:<old file stem>`, the `data-photo` value on the page), rebuild, check the crop at desktop and phone, adjust `--pos` and `--pos-m`, commit, mark the row Done.
- Where the choices come from: `tools/photos/candidates.py`, run by `tools/build.py`, copies the 800 px file (`sl26-<id>-t.webp`) of every candidate into `photo-candidates/` and writes `photo-candidates/candidates.json`. Each slot draws from one or more of the headings in `manifest.py` (drone, the land, the clubhouse and grounds, members at play); the map is `SLOTS` in `candidates.py`. The photo already in a slot is not offered, top photos skip portrait and near square files, and the banquet room is offered only in the Member's Area.
- Left out on purpose: every junior spot (the home page Junior Golf card, the Junior Golf page) until photo consent is confirmed.
- To add more photos from the PC (the full Rich Nixx library is on the PC drives):
  1. On the PC, add a line for each photo to `tools/photos/manifest.py` under the heading it fits (drone, the land, the clubhouse and grounds, members at play), with alt text that follows the rules below.
  2. With Spring Lakes Media Drive 1 plugged in, run `python tools/photos/export.py`. It writes the three web sizes into `tools/photos/img/`.
  3. Commit `manifest.py` and the new files in `tools/photos/img/`, and push.
  4. On the Mac, pull and run `python3 tools/build.py`. The new photos show up in the picker for every spot that uses their heading.

## Rules that still apply
- The standing heron is the only logo. Nothing showing the old flying heron (pin flags, tee markers, signs, cart roofs, the entrance stone emblem) or the 10 Years badge.
- No junior photos on public pages until consent is confirmed. No food, bar or patio dining photos on public pages.
- At most three Canada flag pins in the gallery.
- Alt text: one plain sentence, no dashes, no staff or member names.
- Never commit the photographer's gallery links.

## Still to come
- Member Guest photos are not downloaded yet.
- Drive 2 (F:) has not been mirrored since the Club Championship set was sorted.

## Photo fixes (2026-12-04)
- The grey building with the veranda and gardens is the PRO SHOP, not the clubhouse. The clubhouse is the long low building by the pond and fountain, with the dining room windows. The photo ids and alt text that called the veranda building "clubhouse" (`clubhouse-gardens`, `clubhouse-path`, and the veranda and walkway entries in `library.py`) were renamed on 2026-12-06 and now say pro shop, see the next section. Still do not use a pro shop photo where the words say clubhouse or dining.
- Dining figure: `clubhouse-gardens` (pro shop) out, `clubhouse-green` in. It is also the Memberships hero, so swap to `clubhouse-pond-reeds` once it has full size files.
- Golf Academy hero: `coach-grip` (Junior Summer Camp `_RSN0642`). Cullen confirmed 2026-12-04 that photo consent was collected at camp registration. The file came from a 2000 px copy sent from the PC (`~/CullenAI/Inbox/pc-photos-2026-12-04/teaching-1-rsn0642.jpg`), exported with the same sizes and limits as `export.py`.
- Fixed 2026-12-06, see the next section: the home page clubhouse and dining teaser and the course gallery's Clubhouse section also showed the pro shop building.

## Pro shop is not the clubhouse (2026-12-06)
- Every photo of the grey veranda building now has a `proshop` id and alt text that says pro shop. Renamed: `clubhouse-gardens` to `proshop-gardens`, `clubhouse-path` to `proshop-path`, `teams-clubhouse` to `teams-proshop`, and in `library.py` the veranda chairs, veranda clouds, front path, walkway, flower walk, front tree and entry photos (`clubhouse-*` to `proshop-*`). The web files in `tools/photos/img` were renamed to match, so `export.py` on the PC writes the same names. `heron-sculpture`, `team-maroon` and `team-navy` kept their ids; their alt text now says pro shop.
- Home page clubhouse and dining teaser: `clubhouse-fountain`, the real clubhouse across the pond and fountain (crop position 0% 40% so the building stays in frame). It is also the Dining top photo; swap to `clubhouse-pond-reeds` once the PC exports it at full size, the same swap the Dining figure is waiting on.
- Course gallery: the section is now "Clubhouse and Pro Shop" with the line "The clubhouse by the fountain, the pro shop veranda and the gardens." The two clubhouse photos come first, then the pro shop photos.
- Photo picker: `proshop-*` photos are never offered for the home clubhouse and dining teaser or either Dining page photo (`CLUBHOUSE_SLOTS` in `candidates.py`).
- `tools/photos/test_proshop.py` keeps it that way: it fails if a pro shop original gets a clubhouse id or alt text, or lands in a clubhouse slot.
- `tools/test_photo_words.py` checks the words on their own: it fails if any alt text in `manifest.py`, `library.py` or a built page names the veranda and says clubhouse, or names the veranda without saying pro shop. Photos of the real clubhouse by the pond and fountain keep the word clubhouse.
- Still open: nothing in the photo words. The two swaps to `clubhouse-pond-reeds` wait on the PC exporting it at full size.
- Staff preview only. Nothing on the live public site changed.

## East drone and dining plate (2026-12-08)
- Cullen asked for a drone shot for the East card and a plate of food for Dining. East: `dusk-fairway` (Club Championship drone flight, East). Dining figure: `plated-dish`, original `_RSN5069` from Rich's Member Guest gallery (High-Res download, saved in `~/Downloads/Photos/Rich Nixx 2026 Web Picks/`). This overrides the 'no food photos on public pages' rule for the Dining page only; every other public page stays food free.

## Camp games photo and lite club app label (2026-12-08)
- Junior Golf card (home) and the Junior Camps, Junior Golf and Junior Academy heroes now use `camp-volleyball`: `_RSN1186` from Rich's Summer Camp 2026 gallery (coaches and campers playing volleyball on the sand court by the barn), option A on the contact sheet, zoomed in a little (crop .06,.08,.92,.88). Cullen confirmed 2026-12-04 that photo consent was collected at camp registration. The Mac copy is the 1600 px web size saved in `~/Downloads/Photos/Rich Nixx 2026 Web Picks/_RSN1186.jpg` (High-Res needs Cullen's gallery login), so the 2000 px hero tops out at 1376 px. `export.py` now also reads that folder when the drive is absent.
- Lite (soft) form only: the members page League hub has no link into the club app. The button reads "Club app coming soon" as a muted non-link label and the league names are plain text. Full form unchanged. Tested in `tools/test_build.py`.
- 2026-12-11: design review logged (design.py log, FIX). Junior hero phone crop moved to 75% 50% so the crouching camper is out of the headline. East card left as Cullen's Dec 10 pick; the reviewer flagged it as lit and angled unlike North and South. South card read fine at 1440.
