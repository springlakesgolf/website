# Direction: shop-page

Kind: web. Written 2026-12-11, before any build. Checked by `python3 ~/CullenAI/.brain/chief/design.py contract <this file>`.
Standards: `~/CullenAI/Knowledge/Design-Standards.md`. If a block reads like a mood, the direction is not decided yet.

## PIECE
A new /shop/ page on the club's rebuilt website (the lite, soft launch form, also the SLG_PUBLIC=1 launch build), plus a "Shop" item in the top menu and phone menu and a "Pro Shop Online" footer link, all pointing at /shop/. The page is the front door to Braeden's Shopify store (qwxqmg-5i.myshopify.com, password locked today), so it holds no products, prices or cart: it says what the store is and sends people there with one button. Seen by members and the public at 1440 desktop and 390 phone, including a 75 year old member on a phone who taps Shop and must reach the store without getting lost.

## THESIS
The online store is the pro shop people already walk into, so the page is the pro shop building itself: the real photo of the pro shop porch and gardens leads, and one plain sentence and one big button do the rest. It refuses the e-commerce template: no product grid of stock packshots, no "shop the collection" tiles, no sale banner, no fake product cards that pretend to be live while the store is locked.

## OWN-WORLD
Existing site system only: navy #323C60 and navy deep #262e4c, gold #B89A2D and soft gold #cdb155, cream #f7f5ef, white; Cormorant for the headings, Montserrat for body and the gold uppercase eyebrows, thin #e3ded1 rules, square buttons. Images: hero `sl26-proshop-path` (two golfers walking up to the pro shop porch, hanging baskets and gardens); figure `sl26-proshop-gardens` (the pro shop from the cart path, clouds over the roof). No new colours, fonts, icons or illustrations. Gold button carries navy text.

## FIRST VIEW
1. The page hero: the pro shop path photo under the h1 "Shop" with the eyebrow "Pro Shop Online" and the breadcrumb.
2. Below it, an editorial split (the same .split the home page uses): left column with the eyebrow "Order online", Cormorant h2 "The pro shop, online", one lead sentence, three short facts on gold hairlines (what is in the store, pick up at the pro shop or have it shipped, call the pro shop with questions), then the gold "Visit the online store" button. Right column: the pro shop gardens photo in the figure frame.
3. The action is that one button. It opens the store in the same tab so a phone's back button returns to the site (a deliberate change from the site's new tab habit, for older members on phones). Phone: words and button first, photo after.

## OPTIONS
Exception: unattended side session with nobody to pick (planner brief, 2026-12-11), and the placement was already chosen: "Shop stays a link" (Braeden meeting 2026-11-20) with SHOP_PLACEMENT "menu" in tools/build.py. Strongest option built: the editorial split page above. Considered and set aside: B, the menu item linking straight out to the store with no page (no place to say what it is, and a new tab strands phone users); C, a Shopify Buy Button product embed (needs Braeden to add the Buy Button channel and a Storefront token, and the store is password locked, so products cannot be read).

## CHECKS
Design-Standards: Every designed piece; Websites and golf sites (phone first at 390 and 1440, text wrap with no stranded words, tap targets 44 px, body contrast 4.5 to 1, large text 3 to 1, "our team" wording, no prices, no dashes, no restaurant, no member data). Automatic: `python3 tools/run_tests.py`, `webcheck.py` at 390, 768 and 1440, a browser pane look at 1440, 1100 (where the seven item menu folds) and 390, and the build's own forbidden string asserts (no em or en dashes).

## FINISH
The `design-review` agent, which did not design it, reviews the render before he sees it. Logged with design.py log. Then one `member-test` pass: a 75 year old on a phone, home page to the store's front door.
