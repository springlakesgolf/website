"""Every website inquiry form posts to the one club Apps Script (go-live audit 2026-12-07, website blocker 2).
Builds the site both ways (soft and full launch) in temporary folders and checks that each inquiry form
(membership, events, renewal, contact) carries the hidden "form" field naming it, the hidden "website"
honeypot and the INQUIRY_EXEC endpoint, that the forms found are exactly the ones MEMBER_PIECES and the
launch form say should be there, and that no form on the site posts anywhere else. The checkout is not touched.
Run: python3 -m unittest tools/test_forms_wire.py
"""
import ast, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = Path.home()/"Downloads/Marketing & Promotions/springlakes-site"
BUILD_PY = (REPO/"tools/build.py").read_text()
INQUIRY_EXEC = re.search(r'^INQUIRY_EXEC = "([^"]+)"', BUILD_PY, re.M).group(1)
FAIL = "That did not go through. Please call the clubhouse at 905-640-3633."
PAGE = {"membership": "memberships", "events": "members", "renewal": "members", "contact": "contact-us"}


def member_pieces():
    tree = ast.parse(BUILD_PY)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "MEMBER_PIECES" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("MEMBER_PIECES not found in tools/build.py")


def expected(form):
    """The inquiry forms this launch form should build."""
    # HIDE_MEMBER_EVENTS = SOFT: the soft form has no member events section, so no event form
    assert re.search(r"^HIDE_MEMBER_EVENTS = SOFT\b", BUILD_PY, re.M), "HIDE_MEMBER_EVENTS changed: update this test"
    mp = member_pieces()
    want = {"membership", "contact"}
    if mp["renewal_form"]: want.add("renewal")
    if mp["event_inquiry"] and form != "soft": want.add("events")
    return want


def build(form):
    out = Path(tempfile.mkdtemp(prefix=f"slg-forms-{form}-"))
    shutil.copytree(REPO/"tools", out/"tools", ignore=shutil.ignore_patterns("design-options", "__pycache__", "node_modules"))
    env = dict(os.environ, SLG_LAUNCH=form)
    for k in ("SLG_EDIT_EXEC", "SLG_DINING_EXEC", "SLG_SHOP", "SLG_ACADEMY_EXEC", "SLG_ACADEMY_OPEN"): env.pop(k, None)
    r = subprocess.run([sys.executable, str(out/"tools/build.py")], env=env, capture_output=True, text=True, timeout=300)
    if r.returncode: raise AssertionError(f"{form} build failed:\n{r.stdout}\n{r.stderr}")
    return out


def pages(out):
    for p in sorted(out.rglob("*.html")):
        rel = p.relative_to(out)
        if rel.parts[0] == "tools": continue
        yield rel, p.read_text(encoding="utf-8")


def forms(text):
    """(opening tag, whole form) for every <form> on a page."""
    return [(m.group(1), m.group(0)) for m in re.finditer(r"(<form\b[^>]*>).*?</form>", text, re.S)]


def attr(tag, name):
    m = re.search(rf'\s{name}="([^"]*)"', tag)
    return m.group(1) if m else None


@unittest.skipUnless(SRC.exists(), "needs the June source folder (Mac only)")
class FormsWire(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = {f: build(f) for f in ("soft", "full")}

    @classmethod
    def tearDownClass(cls):
        for d in cls.out.values(): shutil.rmtree(d, ignore_errors=True)

    def test_each_inquiry_form_is_wired(self):
        for form, out in self.out.items():
            found = {}
            for rel, text in pages(out):
                for tag, whole in forms(text):
                    kind = re.search(r'<input type="hidden" name="form" value="([a-z]+)">', whole)
                    if not kind: continue
                    kind = kind.group(1)
                    with self.subTest(form=form, page=str(rel), kind=kind):
                        self.assertNotIn(kind, found, f"two {kind} forms")
                        found[kind] = rel
                        self.assertEqual(attr(tag, "data-exec"), INQUIRY_EXEC)
                        self.assertIsNotNone(re.search(r"\sdata-live[\s>]", tag), "data-live keeps the preview stub off it")
                        self.assertRegex(whole, r'<div class="hp" aria-hidden="true"><label for="[\w-]+">Website</label>'
                                                r'<input name="website" id="[\w-]+" type="text" tabindex="-1" autocomplete="off"></div>')
                        self.assertEqual(rel.parts[0], PAGE[kind])
                        self.assertIn('<script src="../assets/js/inquiry.js" defer></script>', text)
            self.assertEqual(set(found), expected(form), form)

    def test_no_form_posts_anywhere_else(self):
        for form, out in self.out.items():
            for rel, text in pages(out):
                for tag, whole in forms(text):
                    with self.subTest(form=form, page=str(rel), tag=tag[:80]):
                        self.assertIsNone(attr(tag, "action"), "no form posts by action=")
                        self.assertNotRegex(whole, r'formaction=|<input type="hidden" name="(?:_next|_to|_replyto)"')
                        exec_url = attr(tag, "data-exec")
                        if attr(tag, "id") == "academy-form":
                            # the Junior Academy application has its own script (tools/forms/academy.gs)
                            self.assertNotEqual(exec_url, INQUIRY_EXEC)
                            continue
                        self.assertEqual(exec_url, INQUIRY_EXEC, "every other form goes to the inquiry script")
                        self.assertIn('name="form"', whole)
                # no other script.google.com address in any form tag
                for url in re.findall(r'data-exec="(https://script\.google\.com/[^"]*)"', text):
                    if url != INQUIRY_EXEC:
                        self.assertIn('id="academy-form"', text, (form, str(rel), url))

    def test_page_script(self):
        for form, out in self.out.items():
            js = (out/"assets/js/inquiry.js").read_text()
            self.assertEqual(js, (REPO/"tools/forms/inquiry.js").read_text(), "build copies tools/forms/inquiry.js")
            self.assertIn(FAIL, js)
            self.assertNotIn("script.google.com", js, "the endpoint comes from the form, not the script")
            for bad in ("—", "–"):
                self.assertNotIn(bad, js)
            # the preview stub skips wired forms
            self.assertIn(".inquiry-form:not([data-live])", (out/"assets/js/site.js").read_text())


    def test_membership_club_and_index(self):
        # Laura 2026-12-11: optional Current club and Handicap index, sent as club and index (the staff app's INQUIRY_FIELDS keys)
        for form, out in self.out.items():
            text = (out/"memberships/index.html").read_text()
            with self.subTest(form=form):
                self.assertIn('<label for="if-c">Current club (optional)</label><input name="club" id="if-c" type="text" maxlength="120">', text)
                self.assertRegex(text, r'<label for="if-h">Handicap index \(optional\)</label><input name="index" id="if-h" type="text" maxlength="10" placeholder="[^"]*\+1\.3[^"]*">')
                self.assertNotRegex(text, r'id="if-[ch]"[^>]*required')
        js = (REPO/"tools/forms/inquiry.js").read_text()
        self.assertIn("club: val('club'), index: val('index')", js)
        gs = (REPO/"tools/forms/build_forms.gs").read_text()
        self.assertIn("['Current club', 'club'], ['Handicap index', 'index']", gs)


class Script(unittest.TestCase):
    """build_forms.gs holds the inquiry script's doPost, with one tab per form (no Google needed)."""
    gs = (REPO/"tools/forms/build_forms.gs").read_text()

    def test_router(self):
        self.assertIn("function doPost(e)", self.gs)
        for kind, tab in (("membership", "Membership"), ("events", "Events"), ("renewal", "Renewal"), ("contact", "Contact")):
            self.assertRegex(self.gs, rf"\b{kind}: \{{tab: '{tab}'")
        self.assertIn(f"var INQUIRY_FAIL = '{FAIL}';", self.gs)
        self.assertIn("b.form || 'membership'", self.gs, "a post with no form field stays a membership inquiry")
        self.assertIn("b.website", self.gs, "honeypot")

    def test_router_runs(self):
        node = shutil.which("node")
        if not node: self.skipTest("node not installed")
        harness = r"""
const fs = require('fs'); const sheets = {}; const chain = {setFontWeight: () => chain, setBackground: () => chain, setFontColor: () => chain};
function mk() { const rows = []; return {rows, getLastColumn: () => rows[0] ? rows[0].length : 0, setFrozenRows() {}, appendRow: r => rows.push(r),
  getRange: (r, c, nr, nc) => ({getDisplayValues: () => [Array.from({length: nc}, (_, i) => (rows[0] || [])[i] || '')],
    setValues: v => { rows[0] = v[0].slice(); return chain; }, setValue: v => { rows[0] = rows[0] || []; rows[0][c - 1] = v; return chain; }})}; }
const ss = {getSheetByName: n => sheets[n], insertSheet: n => (sheets[n] = mk()), getUrl: () => 'u'};
global.PropertiesService = {getScriptProperties: () => ({getProperty: () => null})};
global.SpreadsheetApp = {getActiveSpreadsheet: () => ss, openById: () => ss};
global.Utilities = {formatDate: () => 'now'}; global.LockService = {getScriptLock: () => ({waitLock() {}, releaseLock() {}})};
global.ContentService = {createTextOutput: t => ({setMimeType: () => JSON.parse(t)}), MimeType: {JSON: 1}};
global.MailApp = {sendEmail() {}};
eval(fs.readFileSync(process.argv[1], 'utf8') + ';global.doPost = doPost;');
const post = o => doPost({postData: {contents: JSON.stringify(o)}});
const res = [post({name: 'A', email: 'a@b.co', membership: 'x', year: 'y', website: ''}),
  post({form: 'events', name: '=1+1', email: 'a@b.co', message: 'm', website: ''}),
  post({form: 'renewal', 'rn-name': 'R', 'rn-email': 'r@b.co', website: ''}),
  post({form: 'contact', name: 'C', email: 'c@b.co', website: 'bot'}),
  post({form: 'other', email: 'c@b.co'}), post({form: 'contact', name: 'C', email: 'bad', website: ''})];
const tabs = {}; for (const k in sheets) tabs[k] = sheets[k].rows;
console.log(JSON.stringify({res, tabs}));
"""
        r = subprocess.run([node, "-e", harness, str(REPO/"tools/forms/build_forms.gs")], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        import json
        o = json.loads(r.stdout)
        self.assertEqual([x.get("form") for x in o["res"][:4]], ["membership", "events", "renewal", "contact"])
        self.assertTrue(all(x["ok"] for x in o["res"][:4]))
        self.assertEqual(o["res"][4], {"ok": False, "message": FAIL})
        self.assertEqual(o["res"][5], {"ok": False, "message": FAIL}, "every server refusal gives the clubhouse phone")
        self.assertEqual(set(o["tabs"]), {"Membership", "Events", "Renewal"}, "honeypot entry is dropped, each form has its tab")
        self.assertEqual(o["tabs"]["Events"][1][1], "'=1+1", "formula kept as text")
        self.assertEqual(o["tabs"]["Renewal"][0][:2], ["Received", "Full name"])


if __name__ == "__main__":
    unittest.main()
