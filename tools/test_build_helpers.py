"""Unit tests for two small build.py helpers: esc (escapes text put into built pages)
and cut (swaps a marked span of a page). Fast, no build, no June source folder needed.
Run: python3 -m unittest tools/test_build_helpers.py
"""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as b


class EscTest(unittest.TestCase):
    def test_ampersand(self):
        self.assertEqual(b.esc("Fish & Chips"), "Fish &amp; Chips")

    def test_angle_brackets(self):
        self.assertEqual(b.esc("<script>x</script>"), "&lt;script&gt;x&lt;/script&gt;")

    def test_double_quote(self):
        self.assertEqual(b.esc('say "hi"'), "say &quot;hi&quot;")

    def test_ampersand_escaped_first_so_no_double_escape(self):
        # & goes first, so the entities made for < > " are not escaped again
        self.assertEqual(b.esc('<a href="x">&</a>'), "&lt;a href=&quot;x&quot;&gt;&amp;&lt;/a&gt;")
        self.assertEqual(b.esc("&lt;"), "&amp;lt;")

    def test_single_quote_left_alone(self):
        self.assertEqual(b.esc("Cullen's"), "Cullen's")

    def test_plain_text_unchanged(self):
        self.assertEqual(b.esc("North Course, White Tees"), "North Course, White Tees")

    def test_none_is_empty_text(self):
        self.assertEqual(b.esc(None), "")

    def test_empty_string(self):
        self.assertEqual(b.esc(""), "")

    def test_numbers_become_text(self):
        self.assertEqual(b.esc(18), "18")
        self.assertEqual(b.esc(-1.3), "-1.3")
        self.assertEqual(b.esc(4962), "4962")

    def test_zero_is_kept(self):
        # a zero count must not vanish from a built page (was "" under `v or ""` until 2026-12-03)
        self.assertEqual(b.esc(0), "0")
        self.assertEqual(b.esc(0.0), "0.0")

    def test_none_and_false_stay_empty(self):
        self.assertEqual(b.esc(None), "")
        self.assertEqual(b.esc(False), "")

    def test_other_inputs_escape_as_before(self):
        old = lambda v: str(v or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
        for v in ("", "x", "Fish & Chips", '<a href="x">&</a>', "Cullen's", 18, -1.3, 4962, 2.5, True, "0", " ",
                  [], {}, (), 0j, ["<b>"]):
            self.assertEqual(b.esc(v), old(v), v)

    def test_returns_str(self):
        for v in (None, False, 0, 7, 2.5, "x"):
            self.assertIsInstance(b.esc(v), str)


class EventsPageUnchangedTest(unittest.TestCase):
    """esc only feeds the Club Events list; with the real events data the rebuilt list must be
    byte for byte what the old esc gave, so keeping zeros changes nothing else on the page."""

    def test_club_events_list_matches_old_esc(self):
        old = lambda v: str(v or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
        new_html = b.club_events()
        keep = b.esc
        try:
            b.esc = old
            old_html = b.club_events()
        finally:
            b.esc = keep
        self.assertIn("evh-list", new_html)
        self.assertEqual(new_html, old_html)


class CutTest(unittest.TestCase):
    PAGE = "head<!--S-->old body<!--E-->tail"

    def test_replaces_from_start_marker_up_to_end_marker(self):
        # the start marker goes with the old span; the end marker stays
        self.assertEqual(b.cut(self.PAGE, "<!--S-->", "<!--E-->", "NEW", "page.html"),
                         "headNEW<!--E-->tail")

    def test_new_can_restore_start_marker(self):
        self.assertEqual(b.cut(self.PAGE, "<!--S-->", "<!--E-->", "<!--S-->NEW", "page.html"),
                         "head<!--S-->NEW<!--E-->tail")

    def test_empty_new_removes_span(self):
        self.assertEqual(b.cut(self.PAGE, "<!--S-->", "<!--E-->", "", "p"), "head<!--E-->tail")

    def test_uses_first_start_and_first_end_after_it(self):
        s = "<E>a<S>b<E>c<S>d<E>"
        self.assertEqual(b.cut(s, "<S>", "<E>", "X", "p"), "<E>aX<E>c<S>d<E>")

    def test_markers_at_edges(self):
        self.assertEqual(b.cut("<S>mid<E>", "<S>", "<E>", "X", "p"), "X<E>")

    def test_missing_start_fails_loudly(self):
        with self.assertRaises(AssertionError) as cm:
            b.cut("head old<!--E-->tail", "<!--S-->", "<!--E-->", "NEW", "page.html")
        self.assertIn("page.html", str(cm.exception))

    def test_missing_end_fails_loudly(self):
        with self.assertRaises(AssertionError) as cm:
            b.cut("head<!--S-->old tail", "<!--S-->", "<!--E-->", "NEW", "page.html")
        self.assertIn("page.html", str(cm.exception))

    def test_end_before_start_fails_loudly(self):
        with self.assertRaises(AssertionError):
            b.cut("head<!--E-->old<!--S-->tail", "<!--S-->", "<!--E-->", "NEW", "page.html")

    def test_both_missing_fails_loudly(self):
        with self.assertRaises(AssertionError):
            b.cut("nothing here", "<!--S-->", "<!--E-->", "NEW", "p")

    def test_error_names_file_and_start_marker(self):
        start = "<section id=\"renew\">" + "x" * 80
        with self.assertRaises(AssertionError) as cm:
            b.cut("no markers", start, "</section>", "", "memberships/index.html")
        self.assertEqual(cm.exception.args[0], ("memberships/index.html", start[:50]))

    def test_same_text_for_both_markers_always_fails(self):
        # the end is searched from the start index, so it finds the start marker itself (j == i)
        with self.assertRaises(AssertionError):
            b.cut("a<M>b", "<M>", "<M>", "X", "p")
        with self.assertRaises(AssertionError):
            b.cut("a<M>b<M>c", "<M>", "<M>", "X", "p")


if __name__ == "__main__":
    unittest.main()
