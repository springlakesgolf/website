"""Unit tests for three small build.py helpers: https (keeps only a clean https:// address),
rel (turns a page link into the folder address for the page's depth) and sub (replaces text
and stops when it is missing). Fast, no build, no June source folder needed.
Run: python3 -m unittest tools/test_build_links.py
"""
import re, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as b

# the same pattern build.py uses to find page links before it hands each one to rel
PAGE_LINK = r'href="([a-z-]+\.html)(#[^"]*)?"'


def link(href):
    m = re.fullmatch(PAGE_LINK, href)
    assert m, href
    return m


class HttpsTest(unittest.TestCase):
    def test_none_is_empty(self):
        self.assertEqual(b.https(None), "")

    def test_blank_is_empty(self):
        self.assertEqual(b.https(""), "")
        self.assertEqual(b.https("   "), "")

    def test_http_address_is_empty(self):
        self.assertEqual(b.https("http://example.com/signup"), "")

    def test_other_schemes_are_empty(self):
        self.assertEqual(b.https("javascript:alert(1)"), "")
        self.assertEqual(b.https("example.com/signup"), "")
        self.assertEqual(b.https("https://"), "")

    def test_space_inside_is_empty(self):
        self.assertEqual(b.https("https://example.com/sign up"), "")

    def test_quote_inside_is_empty(self):
        self.assertEqual(b.https('https://example.com/a"onclick="x'), "")
        self.assertEqual(b.https("https://example.com/a'b"), "")

    def test_angle_bracket_inside_is_empty(self):
        self.assertEqual(b.https("https://example.com/<script>"), "")
        self.assertEqual(b.https("https://example.com/a>b"), "")

    def test_clean_address_is_kept(self):
        self.assertEqual(b.https("https://example.com/signup?id=6WMZRV&x=1#top"),
                         "https://example.com/signup?id=6WMZRV&x=1#top")

    def test_clean_address_is_trimmed(self):
        self.assertEqual(b.https("  https://example.com/signup \n"), "https://example.com/signup")


class RelTest(unittest.TestCase):
    def test_unknown_page_left_alone(self):
        self.assertNotIn("pricing.html", b.SLUG)
        self.assertEqual(b.rel("../", link('href="pricing.html"')), 'href="pricing.html"')
        self.assertEqual(b.rel("", link('href="pricing.html#fees"')), 'href="pricing.html#fees"')

    def test_known_page_gives_folder(self):
        self.assertEqual(b.rel("", link('href="golf.html"')), 'href="golf/"')
        self.assertEqual(b.rel("../", link('href="contact.html"')), 'href="../contact-us/"')

    def test_known_page_gives_folder_plus_fragment(self):
        self.assertEqual(b.rel("", link('href="events.html#weddings"')), 'href="events-spring-lakes/#weddings"')
        self.assertEqual(b.rel("../", link('href="dining.html#menus"')), 'href="../food-beverage/#menus"')

    def test_every_known_page_maps_to_its_folder(self):
        for page, slug in b.SLUG.items():
            if slug:
                self.assertEqual(b.rel("../", link(f'href="{page}"')), f'href="../{slug}/"', page)

    def test_home_page_no_fragment_from_home(self):
        self.assertEqual(b.rel("", link('href="index.html"')), 'href="./"')

    def test_home_page_no_fragment_from_a_folder(self):
        self.assertEqual(b.rel("../", link('href="index.html"')), 'href="../"')

    def test_home_page_with_fragment(self):
        self.assertEqual(b.rel("", link('href="index.html#visit"')), 'href="#visit"')
        self.assertEqual(b.rel("../", link('href="index.html#visit"')), 'href="../#visit"')


class SubTest(unittest.TestCase):
    def test_replaces_the_match(self):
        self.assertEqual(b.sub("<p>Front BBQ</p>", "Front BBQ", "Back patio", "dining.html"), "<p>Back patio</p>")

    def test_replaces_every_match(self):
        self.assertEqual(b.sub("a-b-a-b-a", "a", "x", "index.html"), "x-b-x-b-x")

    def test_new_text_can_be_empty(self):
        self.assertEqual(b.sub("keep<b>cut</b>keep", "<b>cut</b>", "", "index.html"), "keepkeep")

    def test_old_text_is_plain_text_not_a_pattern(self):
        self.assertEqual(b.sub("cost (est.) and cost xestx", "(est.)", "[est]", "golf.html"), "cost [est] and cost xestx")

    def test_missing_old_text_raises_and_names_the_file(self):
        with self.assertRaises(AssertionError) as e:
            b.sub("<p>nothing here</p>", "Front BBQ", "Back patio", "dining.html")
        self.assertIn("dining.html", str(e.exception))
        self.assertIn("Front BBQ", str(e.exception))

    def test_missing_old_text_error_shows_only_its_start(self):
        old = "x" * 200
        with self.assertRaises(AssertionError) as e:
            b.sub("page", old, "new", "members.html")
        self.assertIn("members.html", str(e.exception))
        self.assertIn("x" * 60, str(e.exception))
        self.assertNotIn("x" * 61, str(e.exception))


if __name__ == "__main__":
    unittest.main()
