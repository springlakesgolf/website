"""Builds the public (launch) form of the site in a temporary folder and checks every launch switch is flipped:
no noindex, robots.txt allows and names the sitemap, sitemap.xml lists every page, no edit mode or Staff preview
pill, and every og:url is on the final domain. tools/LAUNCH-CHECKLIST.md "In the build" lists these by hand.
The checkout itself is not touched. Needs the June source folder, so it runs on the Mac.
Run: python3 -m unittest tools/test_launch_build.py
"""
import os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = Path.home()/"Downloads/Marketing & Promotions/springlakes-site"
DOMAIN = "https://springlakesgolf.com"


def build(launch, public):
    out = Path(tempfile.mkdtemp(prefix=f"slg-public-{launch}-"))
    shutil.copytree(REPO/"tools", out/"tools", ignore=shutil.ignore_patterns("design-options", "__pycache__", "node_modules"))
    env = dict(os.environ, SLG_LAUNCH=launch)
    for k in ("SLG_EDIT_EXEC", "SLG_DINING_EXEC", "SLG_SHOP", "SLG_PUBLIC", "SLG_SITE_URL"): env.pop(k, None)
    if public: env.update(SLG_PUBLIC="1", SLG_SITE_URL=DOMAIN)
    r = subprocess.run([sys.executable, str(out/"tools/build.py")], env=env, capture_output=True, text=True, timeout=300)
    if r.returncode: raise AssertionError(f"{launch} build failed:\n{r.stdout}\n{r.stderr}")
    return out


def pages(out):
    """Every built index.html outside tools/ and hidden folders, as {address: text}; '' is the home page."""
    found = {}
    for f in sorted(out.glob("**/index.html")):
        rel = f.relative_to(out)
        if rel.parts[0] in {"tools", "_site"} or rel.parts[0].startswith("."): continue
        found[rel.parent.as_posix() if rel.parent.parts else ""] = f.read_text()
    return found


def is_redirect(text):
    return 'http-equiv="refresh"' in text


@unittest.skipUnless(SRC.exists(), "needs the June source folder (Mac only)")
class PublicBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outs = {launch: build(launch, public=True) for launch in ("soft", "full")}
        cls.preview = build("soft", public=False)

    @classmethod
    def tearDownClass(cls):
        for out in (*cls.outs.values(), cls.preview):
            shutil.rmtree(out, ignore_errors=True)

    def each(self):
        for launch, out in self.outs.items():
            with self.subTest(launch=launch):
                yield out, pages(out)

    def test_no_page_is_noindex(self):
        for out, found in self.each():
            self.assertGreater(len(found), 10)
            for addr, s in found.items():
                if is_redirect(s): continue  # old-address redirect stubs stay out of search results on purpose
                self.assertNotRegex(s, r'<meta name="robots" content="[^"]*noindex', addr or "home")

    def test_robots_allows_and_names_sitemap(self):
        for out, _ in self.each():
            robots = (out/"robots.txt").read_text()
            self.assertNotRegex(robots, r"(?m)^Disallow:\s*/\s*$")
            self.assertRegex(robots, r"(?m)^Allow:\s*/\s*$")
            self.assertIn(f"Sitemap: {DOMAIN}/sitemap.xml", robots)

    def test_sitemap_lists_every_page(self):
        for out, found in self.each():
            locs = re.findall(r"<loc>([^<]+)</loc>", (out/"sitemap.xml").read_text())
            want = sorted(f"{DOMAIN}/{a}/" if a else f"{DOMAIN}/" for a, s in found.items() if not is_redirect(s))
            self.assertEqual(sorted(locs), want)
            self.assertEqual(len(locs), len(set(locs)))
            for a in ("", "golf", "members", "memberships", "contact-us", "junior-golf", "privacy", "accessibility"):
                self.assertIn(f"{DOMAIN}/{a}/" if a else f"{DOMAIN}/", locs)

    def test_no_edit_mode_or_preview_pill(self):
        for out, found in self.each():
            for addr, s in found.items():
                self.assertNotIn("edit-mode.js", s, addr or "home")
                self.assertNotIn("Staff preview", s, addr or "home")
                self.assertNotIn('class="preview-pill"', s, addr or "home")

    def test_og_url_on_final_domain(self):
        for out, found in self.each():
            for addr, s in found.items():
                urls = re.findall(r'<meta property="og:url" content="([^"]*)"', s)
                self.assertEqual(len(urls), 1, addr or "home")
                self.assertTrue(urls[0].startswith(DOMAIN + "/"), (addr, urls[0]))
                self.assertNotIn("github.io", s, addr or "home")

    def test_preview_build_keeps_its_switches(self):
        """Without SLG_PUBLIC the staff preview build is unchanged: noindex, pill, Disallow, no sitemap."""
        found = pages(self.preview)
        home = found[""]
        self.assertIn('<meta name="robots" content="noindex,nofollow">', home)
        self.assertIn("Staff preview", home)
        self.assertIn('content="https://springlakesgolf.github.io/website/"', home)
        self.assertEqual((self.preview/"robots.txt").read_text(), "User-agent: *\nDisallow: /\n")
        self.assertFalse((self.preview/"sitemap.xml").exists())


if __name__ == "__main__":
    unittest.main()
