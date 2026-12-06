"""Unit tests for two build.py helpers, on small made up page strings:
flat_nav (turns the Golf dropdown into one Golf link, drops the Home link and adds the
Golf pages tab row under the page hero) and club_items (orders the members items newest
first with the week at a glance tagged). Fast, no build, no June source folder needed.
Run: python3 -m unittest tools/test_build_nav.py
"""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as b

HOME = '<li><a href="../">Home</a></li>'
GOLF_MENU = ('<li class="has-sub"><a href="../golf/" aria-haspopup="true">Golf <svg width="10"><path d="M0 0"/></svg></a>'
             '<ul class="submenu"><li><a href="../golf/">Courses</a></li>\n'
             '<li><a href="../golf-academy/">Golf Academy</a></li></ul></li>')
DINING = '<li><a href="../food-beverage/">Dining</a></li>'
HERO = '<section class="page-hero"><h1>Title</h1></section>'
BODY = '<section class="intro"><p>Words</p></section>'
SUBNAV = '<nav class="subnav"'


def page(home=HOME, menu=GOLF_MENU, hero=HERO):
    return f'<header><ul class="nav">{home}{menu}{DINING}</ul></header><main>{hero}{BODY}</main>'


class FlatNavMenuTest(unittest.TestCase):
    def test_dropdown_becomes_one_golf_link(self):
        out = b.flat_nav(page(), "food-beverage", "../")
        self.assertIn('<li><a href="../golf/">Golf</a></li>', out)
        self.assertNotIn("has-sub", out)
        self.assertNotIn("submenu", out)
        self.assertNotIn("<svg", out)
        self.assertNotIn("Golf Academy", out)

    def test_golf_link_keeps_the_address_from_the_dropdown(self):
        out = b.flat_nav(page(menu=GOLF_MENU.replace('"../golf/" aria', '"/site/golf/" aria')), "food-beverage", "../")
        self.assertIn('<li><a href="/site/golf/">Golf</a></li>', out)

    def test_golf_link_is_current_on_every_golf_page(self):
        for slug, _ in b.GOLF_PAGES:
            with self.subTest(slug=slug):
                out = b.flat_nav(page(), slug, "../")
                self.assertIn('<li><a href="../golf/" aria-current="page">Golf</a></li>', out)

    def test_golf_link_is_not_current_off_the_golf_pages(self):
        for slug in ("food-beverage", "memberships", "junior-golf", ""):
            with self.subTest(slug=slug):
                out = b.flat_nav(page(), slug, "../")
                self.assertIn('<li><a href="../golf/">Golf</a></li>', out)
                self.assertNotIn('aria-current="page"', out)

    def test_home_link_is_removed(self):
        out = b.flat_nav(page(), "food-beverage", "../")
        self.assertNotIn(">Home<", out)
        self.assertIn(DINING, out)

    def test_home_link_marked_current_is_removed_too(self):
        out = b.flat_nav(page(home='<li><a href="./" aria-current="page">Home</a></li>'), "", "")
        self.assertNotIn(">Home<", out)

    def test_rest_of_the_page_is_left_alone(self):
        out = b.flat_nav(page(), "food-beverage", "../")
        self.assertEqual(out, f'<header><ul class="nav"><li><a href="../golf/">Golf</a></li>{DINING}</ul></header>'
                              f'<main>{HERO}{BODY}</main>')


class FlatNavSubnavTest(unittest.TestCase):
    def test_four_tabs_in_golf_pages_order(self):
        out = b.flat_nav(page(), "golf", "../")
        self.assertEqual(len(b.GOLF_PAGES), 4)
        self.assertIn('<nav class="subnav" aria-label="Golf pages"><div class="container">'
                      '<a href="../golf/" aria-current="page">Courses</a>'
                      '<a href="../golf-academy/">Golf Academy</a>'
                      '<a href="../golf-camps/">Golf Camps</a>'
                      '<a href="../course-gallery/">Course Gallery</a>'
                      '</div></nav>', out)

    def test_subnav_sits_right_after_the_page_hero(self):
        out = b.flat_nav(page(), "golf", "../")
        self.assertEqual(out.count(SUBNAV), 1)
        self.assertIn(HERO + SUBNAV, out)
        self.assertIn("</nav>" + BODY, out)

    def test_current_tab_is_the_page_itself(self):
        for slug, label in b.GOLF_PAGES:
            with self.subTest(slug=slug):
                out = b.flat_nav(page(), slug, "../")
                sub = out[out.index(SUBNAV):out.index("</nav>", out.index(SUBNAV))]
                self.assertEqual(sub.count('aria-current="page"'), 1)
                self.assertIn(f'<a href="../{slug}/" aria-current="page">{label}</a>', sub)

    def test_prefix_goes_on_each_tab_address(self):
        out = b.flat_nav(page(), "golf-camps", "/preview/")
        sub = out[out.index(SUBNAV):]
        for slug, _ in b.GOLF_PAGES:
            self.assertIn(f'href="/preview/{slug}/"', sub)
        self.assertEqual(sub.count('href="/preview/'), 4)

    def test_empty_prefix(self):
        out = b.flat_nav(page(), "golf", "")
        self.assertIn('<a href="golf-academy/">Golf Academy</a>', out)

    def test_no_subnav_outside_the_golf_pages(self):
        for slug in ("food-beverage", "memberships", "golf-shop"):
            with self.subTest(slug=slug):
                self.assertNotIn("subnav", b.flat_nav(page(), slug, "../"))


class FlatNavMissingPartsTest(unittest.TestCase):
    def fails(self, src, slug, what):
        with self.assertRaises(AssertionError) as c:
            b.flat_nav(src, slug, "../")
        self.assertIn(slug, str(c.exception))
        self.assertIn(what, str(c.exception))

    def test_missing_golf_menu_names_the_slug(self):
        self.fails(page(menu=""), "memberships", "golf menu")

    def test_missing_home_link_names_the_slug(self):
        self.fails(page(home=""), "memberships", "home link")

    def test_missing_page_hero_names_the_slug(self):
        self.fails(page(hero=""), "golf-academy", "page hero")

    def test_page_hero_never_closed_names_the_slug(self):
        src = '<header><ul>' + HOME + GOLF_MENU + '</ul></header><main><div class="page-hero"><h1>Title</h1></div></main>'
        self.fails(src, "golf", "page hero")

    def test_missing_page_hero_is_fine_outside_the_golf_pages(self):
        out = b.flat_nav(page(hero=""), "memberships", "../")
        self.assertNotIn("subnav", out)


def mail(date, title="Club news"):
    return {"date": date, "label": date, "title": title, "link": f"https://example.test/{date}"}


class ClubItemsTest(unittest.TestCase):
    MAILS = [mail("2026-11-02", "Frost delay"), mail("2026-11-20", "Closing day"), mail("2026-11-10", "Shop sale")]
    WEEK = mail("2026-11-15", "This week")

    def test_every_mail_item_is_week_false(self):
        items = b.club_items(self.MAILS, None)
        self.assertEqual(len(items), 3)
        self.assertTrue(all(m["week"] is False for m in items))

    def test_week_item_is_week_true_and_the_only_one(self):
        items = b.club_items(self.MAILS, self.WEEK)
        self.assertEqual([m["title"] for m in items if m["week"] is True], ["This week"])
        self.assertEqual(sum(1 for m in items if m["week"] is False), 3)

    def test_newest_date_first(self):
        items = b.club_items(self.MAILS, None)
        self.assertEqual([m["date"] for m in items], ["2026-11-20", "2026-11-10", "2026-11-02"])

    def test_week_item_falls_where_its_date_puts_it(self):
        items = b.club_items(self.MAILS, self.WEEK)
        self.assertEqual([m["title"] for m in items], ["Closing day", "This week", "Shop sale", "Frost delay"])

    def test_week_item_newest_of_all_goes_first(self):
        items = b.club_items(self.MAILS, mail("2026-12-01", "This week"))
        self.assertEqual(items[0]["title"], "This week")
        self.assertIs(items[0]["week"], True)

    def test_no_week_item_when_there_is_no_week(self):
        for week in (None, {}):
            with self.subTest(week=week):
                items = b.club_items(self.MAILS, week)
                self.assertEqual(len(items), 3)
                self.assertFalse(any(m["week"] for m in items))

    def test_other_fields_are_kept(self):
        items = b.club_items([mail("2026-11-02", "Frost delay")], None)
        self.assertEqual(items, [{"date": "2026-11-02", "label": "2026-11-02", "title": "Frost delay",
                                  "link": "https://example.test/2026-11-02", "week": False}])

    def test_inputs_are_not_changed(self):
        mails = [mail("2026-11-02"), mail("2026-11-20")]
        week = mail("2026-11-15")
        b.club_items(mails, week)
        self.assertEqual([m["date"] for m in mails], ["2026-11-02", "2026-11-20"])
        self.assertTrue(all("week" not in m for m in mails))
        self.assertNotIn("week", week)

    def test_no_mails_and_no_week_is_an_empty_list(self):
        self.assertEqual(b.club_items([], None), [])

    def test_week_alone(self):
        items = b.club_items([], self.WEEK)
        self.assertEqual(len(items), 1)
        self.assertIs(items[0]["week"], True)


if __name__ == "__main__":
    unittest.main()
