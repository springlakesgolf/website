"""Privacy and Accessibility pages (go-live audit 2026-12-07, website blocker 3 and should 6).
Builds the site both ways (soft and full launch) in temporary folders and checks, on every built page:
the footer links both pages and each link opens the real page at that depth; every form carries the
privacy notice with a working Privacy link. Also checks the two pages' words follow the house rules.
Needs the June source folder, so the build checks run on the Mac.
Run: python3 -m unittest tools/test_build_legal.py
"""
import re, shutil, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as b
from test_build import build, SRC

NOTICE = "We use your details only to answer this inquiry."
STAFF = ("Piccione", "Pacas", "Braeden", "Cullen", "Laura", "Rhys", "Luke", "Ashley", "Steve Woo", "Roth")


def pages(out):
    for f in sorted(out.glob("**/index.html")):
        rel = f.relative_to(out)
        if rel.parts[0] in {"tools", "_site"} or rel.parts[0].startswith("."): continue
        yield rel.as_posix(), f, f.read_text()


def opens(page, href):
    """The built file a relative folder link on this page opens."""
    return (page.parent/href).resolve()/"index.html"


@unittest.skipUnless(SRC.exists(), "needs the June source folder (Mac only)")
class LegalPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.soft, cls.full = build("soft"), build("full")

    @classmethod
    def tearDownClass(cls):
        for d in (cls.soft, cls.full): shutil.rmtree(d, ignore_errors=True)

    def forms(self):
        for out in (self.soft, self.full):
            with self.subTest(form=out.name):
                yield out

    def test_both_pages_are_built(self):
        for out in self.forms():
            for slug in ("privacy", "accessibility"):
                self.assertTrue((out/slug/"index.html").is_file(), slug)

    def test_every_footer_links_both_pages(self):
        for out in self.forms():
            seen = 0
            for name, f, s in pages(out):
                if name in b.NO_FOOTER:
                    self.assertNotIn("<footer", s, name)
                    continue
                seen += 1
                bottom = re.search(r'<div class="footer-bottom">.*?</div>', s, re.S)
                self.assertTrue(bottom, f"{name}: no footer")
                for slug, label in (("privacy", "Privacy"), ("accessibility", "Accessibility")):
                    m = re.search(rf'<a href="((?:\.\./)*{slug}/)">{label}</a>', bottom.group(0))
                    self.assertTrue(m, f"{name}: footer has no {label} link")
                    self.assertEqual(opens(f, m.group(1)), (out/slug/"index.html").resolve(), f"{name}: {label} link depth")
            self.assertGreaterEqual(seen, 12)

    def test_every_form_has_the_notice(self):
        for out in self.forms():
            count = 0
            for name, f, s in pages(out):
                for form in re.findall(r"<form\b.*?</form>", s, re.S):
                    count += 1
                    note = re.search(r'<p class="[^"]*\bform-privacy\b[^"]*">([^<]*)<a href="([^"]+)">Privacy</a></p>', form)
                    self.assertTrue(note, f"{name}: a form has no privacy notice: {form[:90]}")
                    self.assertEqual(opens(f, note.group(2)), (out/"privacy/index.html").resolve(), f"{name}: notice link")
                    if 'name="form"' in form:  # the inquiry forms on INQUIRY_EXEC get the exact line
                        self.assertEqual(note.group(1).strip(), NOTICE, name)
            # soft: membership, contact, renewal, academy; full adds the member event inquiry
            self.assertGreaterEqual(count, 4)

    def test_full_form_event_inquiry_has_the_notice(self):
        s = (self.full/"members/index.html").read_text()
        form = re.search(r'<form[^>]*id="event-form".*?</form>', s, re.S)
        self.assertTrue(form, "full form has the event inquiry")
        self.assertIn(NOTICE, form.group(0))

    def test_page_words_follow_house_rules(self):
        for out in self.forms():
            for slug in ("privacy", "accessibility"):
                s = (out/slug/"index.html").read_text()
                main = re.search(r'<main id="main">(.*?)</main>', s, re.S).group(1)
                for bad in ("—", "–", "$", "enquir", *STAFF):
                    self.assertNotIn(bad, main, (slug, bad))
                self.assertIn(b.CLUB_EMAIL, main, slug)
                self.assertNotIn('aria-current="page"', s, slug)
                self.assertNotIn("Looking for Private Lessons", s, slug)

    def test_privacy_says_where_inquiries_go(self):
        main = (self.soft/"privacy/index.html").read_text()
        self.assertIn("Google Apps Script", main)
        self.assertIn("Google Sheet", main)
        self.assertIn("mailto:info@springlakesgolf.com", main)

    def test_accessibility_states_the_aim_and_another_format(self):
        main = (self.soft/"accessibility/index.html").read_text()
        self.assertIn("WCAG) 2.0 at Level AA", main)
        self.assertIn("another format", main)
        self.assertIn("mailto:info@springlakesgolf.com", main)


if __name__ == "__main__":
    unittest.main()
