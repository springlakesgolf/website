# Direction: academy-home

Kind: web. Written 2026-12-10, before any build. Checked by `python3 ~/CullenAI/.brain/chief/design.py contract <this file>`.
Standards: `~/CullenAI/Knowledge/Design-Standards.md`. If a block reads like a mood, the direction is not decided yet.

## PIECE
The last section of the club home page (index.html, "Academy & Juniors", just above the footer) on the GitHub Pages staff preview that replaces springlakesgolf.com. Seen by members, prospects and parents at 1440 desktop and 375 phone. Today it is two photo cards; the Golf Academy card holds a navy line panel because no usable Academy photo exists. Cullen (2026-12-10): remove that card and bring the Academy in another way, with no photo.

## THESIS
Golf Academy is presented in words, set as carefully as the photo cards, so the section reads as planned around one real photograph (the coach watching a junior on the range) instead of a grid with a missing picture. It refuses the default fix of a lone photo card stranded in a two column grid, a decorative stand-in image, or an icon tile.

## OWN-WORLD
Existing site system only: navy #323C60, navy deep #262e4c, gold #B89A2D and soft gold #cdb155, cream #f7f5ef, white; Cormorant for the headings, Montserrat for body and the gold uppercase eyebrows, thin #e3ded1 rules, 4 px radius cards. The one image is `sl26-coach-watching` (coach and junior on the range). No new colours, fonts, icons or illustrations. On navy, text is white or soft gold; gold grounds carry navy text.

## FIRST VIEW
1. The section heading "More Than a Round of Golf" with its eyebrow.
2. The coach-watching photo, the only image in the section.
3. Golf Academy and Junior Golf as two named offers, each with one line and its own link (Meet the pros, Junior golf), level in weight so neither looks like an afterthought. The actions are the two text links.

## OPTIONS
- A: Paired tile. Two column grid kept: a navy text tile (eyebrow Golf Academy, Cormorant line, three offers on gold hairlines, Meet the pros link) beside the Junior Golf photo card, same height. Phone: tile stacks under the card.
- B: Wide card plus band. Junior Golf becomes one full width horizontal card (photo left, words right); under it a slim white band with a gold left rule: Golf Academy, one line, Meet the pros link. Phone: card then band.
- C: Editorial split. The cards go: text column left (eyebrow, heading, intro, then Golf Academy and Junior Golf as two short entries split by a rule, each with its link), the coach-watching photo right, mirroring the clubhouse section above. Phone: words, then photo.

## CHECKS
Design-Standards: Every designed piece; Websites and golf sites (phone first at 390 and 1440, text wrap with no stranded words, contrast 4.5 to 1 body and 3 to 1 large text, our team wording, inquiry first, no prices, no dashes). Automatic: `python3 tools/run_tests.py`, `webcheck.py` at 390, 768 and 1440, a browser pane look at 1440 and 375, the house copy rules (no em or en dashes, "our team", no prices).

## FINISH
The `design-review` agent, which did not design it, reviews the render before he sees it. Logged with design.py log.
