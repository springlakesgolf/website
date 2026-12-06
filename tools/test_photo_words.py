"""Photo words: the building with the veranda is the pro shop, never the clubhouse.

The clubhouse is the long low building by the pond and fountain. Any photo whose alt text
names the veranda shows the pro shop, so that alt text must say pro shop and must not say
clubhouse. Checked in manifest.py, library.py and the alt attributes of the built pages.

Run: python3 -m unittest tools/test_photo_words.py
"""
import re, sys, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools" / "photos"))
import library, photos
from manifest import PHOTOS


def wrong_words(alt):
    """Why this alt text is wrong, or None when it is fine."""
    low = alt.lower()
    if "veranda" not in low:
        return None
    if "clubhouse" in low:
        return "names the veranda and says clubhouse"
    if "pro shop" not in low:
        return "names the veranda without saying pro shop"
    return None


def entries():
    for name, table in (("manifest.py", PHOTOS), ("library.py", library.LIBRARY)):
        for pid, v in table.items():
            yield name, pid, v[2]


def built_pages():
    return ["index.html"] + [f"{s}/index.html" for s in photos.PAGES if s]


class VerandaIsTheProShop(unittest.TestCase):
    def test_the_rule_catches_a_wrong_entry(self):
        self.assertTrue(wrong_words("The clubhouse veranda and gardens"))
        self.assertTrue(wrong_words("A path to the veranda"))
        self.assertIsNone(wrong_words("The pro shop veranda and gardens"))
        self.assertIsNone(wrong_words("The clubhouse across the pond and fountain"))

    def test_veranda_entries_say_pro_shop_not_clubhouse(self):
        found = 0
        for name, pid, alt in entries():
            if "veranda" in alt.lower():
                found += 1
            why = wrong_words(alt)
            self.assertIsNone(why, f"{name} {pid}: {why}: {alt}")
        self.assertGreater(found, 0, "no veranda entries found, the check is not looking at anything")

    def test_clubhouse_by_the_pond_and_fountain_keeps_its_words(self):
        for pid in ("clubhouse-fountain", "clubhouse-green"):
            self.assertIn("clubhouse", PHOTOS[pid][2].lower(), pid)
        for pid in ("clubhouse-pond-reeds", "clubhouse-fountain-far", "fountain-pond"):
            self.assertIn("clubhouse", library.LIBRARY[pid][2].lower(), pid)

    def test_built_pages_veranda_alt_says_pro_shop_not_clubhouse(self):
        found = 0
        for page in built_pages():
            html = (REPO / page).read_text(encoding="utf-8")
            for alt in re.findall(r'<img\b[^>]*\balt="([^"]*)"', html):
                if "veranda" in alt.lower():
                    found += 1
                why = wrong_words(alt)
                self.assertIsNone(why, f"{page}: {why}: {alt}")
        self.assertGreater(found, 0, "no veranda photo on any built page, rebuild and check the gallery")


if __name__ == "__main__":
    unittest.main()
