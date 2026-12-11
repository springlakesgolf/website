# Direction: academy-visual

Kind: web. Written 2026-12-10 (rebuilt after a build wiped `.design/`). Checked by `python3 ~/CullenAI/.brain/chief/design.py contract <this file>`.
Standards: `~/CullenAI/Knowledge/Design-Standards.md`. If a block reads like a mood, the direction is not decided yet.

## PIECE
Two slots on the lite staff preview of springlakesgolf.com (springlakesgolf.github.io/website): the Golf Academy page hero (1440x484 desktop, 375x436 phone, under the navy page-hero scrim, H1 "Meet the Golf Professionals" bottom left) and the home Academy card (553x220 desktop, 343x220 phone). Plus one photo swap: the home Junior Golf card takes `coach-watching` at 50% 15%. Seen first by Braeden and Laura at sign-off, then members and the public. Layout, copy, scrim and type stay exactly as built.

## THESIS
The Academy reads as the club's own teaching brand: a calm navy field with widely spaced contour lines a few shades lighter than the navy, like Damascus steel or a green's slope map, so the headline and the professionals' names carry the page. It refuses stock coaching photos, drawn launch monitor screens and any AI image, and refuses a busy pattern that competes with the H1.

## OWN-WORLD
Navy #323C60 field deepening to #1F2740 at the edges, lines in a lighter navy (104,116,156) at low opacity, no gold in the art, no people, no logos. The PGA of Canada and TPI marks are held back: the only PGA of Canada file on hand is a 275 px emblem we reversed to white ourselves (their branding rules set a 1 inch minimum, clear space, and no graphic portion alone, and reversed use is not confirmed), and the TPI badge comes from Cullen's personal Level 1 certificate. They can be added as an HTML overlay once Braeden or the associations clear official files (assets kept in `tools/design-options/academy/r4/`).

## FIRST VIEW
Hero: the two whorls sit upper right and mid left, the bottom left stays calm so the gold eyebrow and Cormorant H1 read cleanly over the scrim; on phones the crop sits at 70% 50% to keep a whorl in frame. Card: lines flow diagonally behind the "Golf Academy" label with no focal point competing with it.

## OPTIONS
Round 5, rendered at shipping size in one picker (`golf-academy-round5-option-A..D.jpg`, Downloads/Marketing & Promotions/Website Photo Options 2026-12-10).
- A: Navy Damascus lines panel (chosen by Cullen, "i like the damascus", popup pick "Navy lines").
- B: The same panel with gold lines.
- C: Scenic, pond and pines, no people.
- D: Range, adults warming up (Ryder Cup RSN06191).
Earlier rounds rejected: drawn launch monitor screens (round 1), stock and our own coaching photos (rounds 2 to 4).

## CHECKS
Design-Standards: website section. Automatic: `python3 tools/build.py`, `python3 tools/run_tests.py`; webcheck.py on Home and Golf Academy; a look in the browser pane at 1440 and 375, on the live preview after merge.

## FINISH
The `design-review` agent, which did not design it, reviews the render before he sees it. Logged with design.py log.
