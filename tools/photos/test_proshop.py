"""The pro shop (grey veranda building) is never shown or described as the clubhouse.

Run: python3 -m unittest tools/photos/test_proshop.py
"""
import re, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import candidates, library, photos
from manifest import PHOTOS

REPO = HERE.parents[1]
# originals checked by eye 2026-12-06: every one shows the pro shop veranda building
PRO_SHOP_SOURCES = {"_RSN5979", "_RSN9819", "RSN06409", "_RSN5973", "_RSN5972", "_RSN9820", "_RSN9245",
                    "_RSN8944", "_RSN9612", "_RSN6028", "RSN06431", "RSN06417", "_RSN5992"}


def every_photo():
    for pid, v in PHOTOS.items():
        yield pid, v[0], v[2]
    for pid, v in library.LIBRARY.items():
        yield pid, v[0], v[2]


class ProShopIsNotTheClubhouse(unittest.TestCase):
    def test_pro_shop_alt_text_never_says_clubhouse(self):
        seen = set()
        for pid, source, alt in every_photo():
            if source.split("|")[-1] in PRO_SHOP_SOURCES:
                seen.add(source.split("|")[-1])
                self.assertNotIn("clubhouse", alt.lower(), pid)
                self.assertNotIn("clubhouse", pid, pid)
        self.assertEqual(seen, PRO_SHOP_SOURCES)

    def test_proshop_ids_say_pro_shop(self):
        for pid, _, alt in every_photo():
            if "proshop" in pid:
                self.assertIn("pro shop", alt.lower(), pid)

    def test_clubhouse_and_dining_slots_use_the_real_clubhouse(self):
        now = candidates.current()
        for slot in candidates.CLUBHOUSE_SLOTS:
            self.assertFalse(now[slot][0].startswith("proshop-"), slot)
            self.assertIn("clubhouse", PHOTOS[now[slot][0]][2].lower(), slot)

    def test_picker_never_offers_the_pro_shop_for_a_clubhouse_slot(self):
        data = candidates.candidates()
        for slot in candidates.CLUBHOUSE_SLOTS:
            ids = [o["id"] for o in data[slot]["options"]]
            self.assertTrue(ids, slot)
            self.assertFalse([i for i in ids if i.startswith("proshop-")], slot)
        # still offered where the words do not say clubhouse
        self.assertIn("proshop-gardens", [o["id"] for o in data["memberships:g15"]["options"]])

    def test_gallery_section_with_pro_shop_photos_names_the_pro_shop(self):
        for title, line, feat, rest in photos.SECTIONS:
            if any(p.startswith("proshop-") for p in [feat] + rest):
                self.assertIn("Pro Shop", title)
            self.assertFalse(feat.startswith("proshop-") and "Clubhouse" in title.split(" and ")[0] and "Pro Shop" not in title)

    def test_built_pages_never_call_a_pro_shop_photo_clubhouse(self):
        for page in ["index.html"] + [f"{s}/index.html" for s in photos.PAGES if s]:
            html = (REPO / page).read_text(encoding="utf-8")
            self.assertNotIn("sl26-clubhouse-path", html, page)
            self.assertNotIn("sl26-clubhouse-gardens", html, page)
            self.assertNotIn("sl26-teams-clubhouse", html, page)
            for tag in re.findall(r"<img\b[^>]*sl26-(?:proshop-[\w-]+|teams-proshop)[^>]*>", html):
                alt = re.search(r'alt="([^"]*)"', tag).group(1)
                self.assertNotIn("clubhouse", alt.lower(), (page, tag))


if __name__ == "__main__":
    unittest.main()
