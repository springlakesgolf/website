// Tests for the members area Worker. Run: node --test tools/members-worker/
// (python3 tools/run_tests.py picks this file up too.)
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import worker, {
  COOKIE_NAME,
  COPY,
  MAX_AGE,
  MAX_BODY,
  SECURITY_HEADERS,
  canonicalPath,
  cookieValid,
  isProtected,
  makeCookieValue,
  safeEqual,
} from "./worker.js";

const SITE = "https://springlakesgolf.com";
const PASSWORD = "heron-test-only";
const SECRET = "0123456789abcdef0123456789abcdef";

/** A stand in for the Workers static assets binding that records what it served. */
function assets() {
  const seen = [];
  return {
    seen,
    async fetch(req) {
      const u = new URL(req.url);
      seen.push({ path: u.pathname, search: u.search, cookie: req.headers.get("Cookie"), method: req.method });
      return new Response(`<html>page ${u.pathname}</html>`, {
        status: 200,
        headers: { "Content-Type": "text/html", "Cache-Control": "public, max-age=600" },
      });
    },
  };
}

const openLimiter = { async limit() { return { success: true }; } };

function env(extra = {}) {
  return { MEMBERS_PASSWORD: PASSWORD, COOKIE_SECRET: SECRET, ASSETS: assets(), LOGIN_LIMITER: openLimiter, ...extra };
}

const get = (path, headers = {}) => new Request(SITE + path, { headers });
const post = (path, body, headers = {}) =>
  new Request(SITE + path, {
    method: "POST",
    body,
    headers: { "Content-Type": "application/x-www-form-urlencoded", ...headers },
  });

async function signedInCookie(e) {
  const res = await worker.fetch(post("/members/", "password=" + encodeURIComponent(PASSWORD)), e);
  assert.equal(res.status, 303);
  const set = res.headers.get("Set-Cookie");
  return set.split(";")[0];
}

test("paths are checked in one canonical spelling", () => {
  const cases = {
    "/members/": "/members/",
    "/members": "/members",
    "/Members/": "/Members/",
    "/%6dembers/": "/members/",
    "//members/": "/members/",
    "/assets/../members/": "/members/",
    "/members%2findex.html": "/members/index.html",
    "/members%2Findex.html": "/members/index.html",
    "/./members/./": "/members/",
    "/a/b/../../members/x/..": "/members/",
    "\\members\\": "/members/",
    "/": "/",
    "/memberships/": "/memberships/",
  };
  for (const [raw, want] of Object.entries(cases)) {
    assert.equal(canonicalPath(raw).path, want, raw);
  }
  assert.equal(canonicalPath("/%E0%A4%A/"), null, "malformed percent code");
  assert.equal(canonicalPath("/members%00/"), null, "nul byte");
});

test("double encoding is forwarded still encoded, so the site cannot decode it into /members/", () => {
  const c = canonicalPath("/%256dembers/");
  assert.equal(c.path, "/%6dembers/");
  assert.equal(c.encoded, "/%256dembers/");
  assert.equal(isProtected(c.path), false);
});

test("the members area and everything in it is protected, nothing else is", () => {
  for (const p of ["/members", "/members/", "/MEMBERS/", "/members/docs/forms.pdf", "/members.html"]) {
    assert.equal(isProtected(p), true, p);
  }
  for (const p of ["/", "/memberships/", "/membersonly", "/assets/members.css", "/contact-us/"]) {
    assert.equal(isProtected(p), false, p);
  }
});

test("every bypass spelling gets the password form and never reaches the members files", async () => {
  for (const p of ["/members/", "/members", "/Members/", "/%6dembers/", "//members/", "/assets/../members/", "/members%2findex.html"]) {
    const e = env();
    const res = await worker.fetch(get(p), e);
    assert.equal(res.status, 401, p);
    assert.match(await res.text(), /name="password"/, p);
    assert.equal(e.ASSETS.seen.length, 0, `${p} reached the site files`);
  }
});

test("a malformed path is refused", async () => {
  const res = await worker.fetch(get("/%E0%A4%A/"), env());
  assert.equal(res.status, 400);
});

test("public pages pass straight through with the security headers", async () => {
  const e = env();
  const res = await worker.fetch(get("/memberships/?x=1"), e);
  assert.equal(res.status, 200);
  assert.equal(e.ASSETS.seen[0].path, "/memberships/");
  assert.equal(e.ASSETS.seen[0].search, "?x=1");
  for (const [k, v] of Object.entries(SECURITY_HEADERS)) assert.equal(res.headers.get(k), v, k);
  assert.equal(res.headers.get("Cache-Control"), "public, max-age=600", "public caching untouched");
});

test("the headers suit a public site on the club domain", () => {
  assert.equal(SECURITY_HEADERS["Strict-Transport-Security"], "max-age=63072000");
  assert.doesNotMatch(SECURITY_HEADERS["Strict-Transport-Security"], /includeSubDomains|preload/);
  assert.match(SECURITY_HEADERS["Content-Security-Policy"], /frame-ancestors 'self'/);
  assert.match(SECURITY_HEADERS["Content-Security-Policy"], /object-src 'none'/);
  assert.doesNotMatch(SECURITY_HEADERS["Content-Security-Policy"], /script-src|style-src|default-src/,
    "no resource rules that could block fonts, forms, weather or video");
  assert.equal(SECURITY_HEADERS["X-Content-Type-Options"], "nosniff");
});

test("the members area fails closed when the password or cookie secret is missing", async () => {
  for (const missing of [{ MEMBERS_PASSWORD: "" }, { COOKIE_SECRET: undefined }, { MEMBERS_PASSWORD: "   " }, { LOGIN_LIMITER: undefined }]) {
    const e = env(missing);
    const res = await worker.fetch(get("/members/"), e);
    assert.equal(res.status, 503);
    assert.equal(e.ASSETS.seen.length, 0);
    const res2 = await worker.fetch(post("/members/", "password=anything"), e);
    assert.equal(res2.status, 503);
    assert.equal(res2.headers.get("Set-Cookie"), null);
  }
  const pub = await worker.fetch(get("/"), env({ MEMBERS_PASSWORD: "" }));
  assert.equal(pub.status, 200, "the public site still works");
});

test("a wrong password shows the form again with a note and sets no cookie", async () => {
  const res = await worker.fetch(post("/members/", "password=nope"), env());
  assert.equal(res.status, 401);
  assert.equal(res.headers.get("Set-Cookie"), null);
  assert.match(await res.text(), new RegExp(COPY.wrong));
});

test("the right password sets a 30 day signed cookie and goes back to the same page", async () => {
  const res = await worker.fetch(post("/members/docs/", "password=" + encodeURIComponent(` ${PASSWORD} `)), env());
  assert.equal(res.status, 303);
  assert.equal(res.headers.get("Location"), "/members/docs/");
  const set = res.headers.get("Set-Cookie");
  assert.match(set, new RegExp(`^${COOKIE_NAME}=\\d+\\.[A-Za-z0-9_-]{43};`));
  for (const attr of ["Path=/", "HttpOnly", "Secure", "SameSite=Lax", `Max-Age=${MAX_AGE}`]) {
    assert.ok(set.includes(attr), attr);
  }
  assert.doesNotMatch(set, /Domain=/i, "__Host- cookies carry no Domain");
  assert.equal(MAX_AGE, 2592000);
});

test("a signed in member sees the page; the cookie is not passed on and nothing is cached", async () => {
  const e = env();
  const cookie = await signedInCookie(e);
  const res = await worker.fetch(get("/members/", { Cookie: `other=1; ${cookie}` }), e);
  assert.equal(res.status, 200);
  assert.equal(e.ASSETS.seen.at(-1).path, "/members/");
  assert.equal(e.ASSETS.seen.at(-1).cookie, null, "cookies stay at the Worker");
  assert.equal(res.headers.get("Cache-Control"), "private, no-store");
  assert.equal(res.headers.get("X-Robots-Tag"), "noindex, nofollow");
});

test("a changed, expired, tampered or foreign cookie does not open the members area", async () => {
  const now = Math.floor(Date.now() / 1000);
  const e = env();
  const good = await makeCookieValue(e, now);
  assert.equal(await cookieValid(e, good, now), true);
  assert.equal(await cookieValid(e, good, now + MAX_AGE + 1), false, "expired");
  assert.equal(await cookieValid({ ...e, MEMBERS_PASSWORD: "new-password" }, good, now), false, "password changed");
  assert.equal(await cookieValid({ ...e, COOKIE_SECRET: "x".repeat(32) }, good, now), false, "secret changed");
  const [exp, sig] = good.split(".");
  const edited = sig.slice(0, -1) + (sig.endsWith("A") ? "B" : "A");
  assert.equal(await cookieValid(e, `${Number(exp) + 1000}.${sig}`, now), false, "expiry edited");
  assert.equal(await cookieValid(e, `${exp}.${edited}`, now), false, "signature edited");
  const far = await makeCookieValue(e, now + 10 * MAX_AGE);
  assert.equal(await cookieValid(e, far, now), false, "expiry too far ahead");
  for (const junk of [null, "", "abc", `${exp}`, `${exp}.`, "1.".padEnd(46, "a")]) {
    assert.equal(await cookieValid(e, junk, now), false, String(junk));
  }
  const res = await worker.fetch(get("/members/", { Cookie: `${COOKIE_NAME}=${exp}.${edited}` }), e);
  assert.equal(res.status, 401);
});

test("strings compare equal only when they are equal", async () => {
  assert.equal(await safeEqual("abc", "abc"), true);
  assert.equal(await safeEqual("abc", "abd"), false);
  assert.equal(await safeEqual("abc", "abcd"), false);
  assert.equal(await safeEqual("", ""), true);
});

test("the login form only takes a small url encoded form from this site", async () => {
  const e = env();
  const json = await worker.fetch(post("/members/", "{}", { "Content-Type": "application/json" }), e);
  assert.equal(json.status, 415);
  const big = await worker.fetch(post("/members/", "password=" + "a".repeat(MAX_BODY + 10)), e);
  assert.equal(big.status, 413);
  const cross = await worker.fetch(post("/members/", "password=" + PASSWORD, { Origin: "https://evil.example" }), e);
  assert.equal(cross.status, 403);
  assert.equal(cross.headers.get("Set-Cookie"), null);
  const same = await worker.fetch(post("/members/", "password=" + PASSWORD, { Origin: SITE }), e);
  assert.equal(same.status, 303);
  const crossNoOrigin = await worker.fetch(post("/members/", "password=" + PASSWORD, { "Sec-Fetch-Site": "cross-site" }), e);
  assert.equal(crossNoOrigin.status, 403);
  assert.equal(crossNoOrigin.headers.get("Set-Cookie"), null);
  const sameNoOrigin = await worker.fetch(post("/members/", "password=" + PASSWORD, { "Sec-Fetch-Site": "same-origin" }), e);
  assert.equal(sameNoOrigin.status, 303);
});

test("a large body sent without a length (chunked) is refused before it is all read", async () => {
  let pulled = 0;
  const body = new ReadableStream({
    pull(c) {
      pulled++;
      if (pulled > 50) return c.close();
      c.enqueue(new TextEncoder().encode("password=" + "a".repeat(1000)));
    },
  });
  const req = new Request(SITE + "/members/", {
    method: "POST", body, duplex: "half",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  assert.equal(req.headers.get("Content-Length"), null);
  const res = await worker.fetch(req, env());
  assert.equal(res.status, 413);
  assert.ok(pulled < 10, `read ${pulled} chunks`);
});

test("password tries are capped per network when the rate limit binding is present", async () => {
  const keys = [];
  const e = env({ LOGIN_LIMITER: { async limit({ key }) { keys.push(key); return { success: false }; } } });
  const res = await worker.fetch(post("/members/", "password=" + PASSWORD, { "CF-Connecting-IP": "203.0.113.9" }), e);
  assert.equal(res.status, 429);
  assert.equal(res.headers.get("Set-Cookie"), null);
  assert.deepEqual(keys, ["203.0.113.9"]);
  assert.match(await res.text(), new RegExp(COPY.tooMany));
});

test("only reading is allowed on public pages", async () => {
  const e = env();
  const res = await worker.fetch(new Request(SITE + "/memberships/", { method: "POST", body: "x" }), e);
  assert.equal(res.status, 405);
  assert.equal(e.ASSETS.seen.length, 0);
  const head = await worker.fetch(new Request(SITE + "/", { method: "HEAD" }), e);
  assert.equal(head.status, 200);
});

test("signing out clears the cookie", async () => {
  const res = await worker.fetch(get("/members/sign-out"), env());
  assert.equal(res.status, 303);
  assert.equal(res.headers.get("Location"), "/");
  assert.match(res.headers.get("Set-Cookie"), new RegExp(`^${COOKIE_NAME}=; .*Max-Age=0`));
});

test("origin mode rewrites the site's redirects back to this host", async () => {
  const realFetch = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (url, init) => {
    calls.push({ url, cookie: new Headers(init.headers).get("Cookie"), redirect: init.redirect });
    return new Response(null, { status: 301, headers: { Location: "https://example.github.io/website/memberships/" } });
  };
  try {
    const e = { ORIGIN: "https://example.github.io/website/", MEMBERS_PASSWORD: PASSWORD, COOKIE_SECRET: SECRET };
    const res = await worker.fetch(get("/memberships", { Cookie: "a=b" }), e);
    assert.equal(res.status, 301);
    assert.equal(res.headers.get("Location"), `${SITE}/memberships/`);
    assert.equal(calls[0].url, "https://example.github.io/website/memberships");
    assert.equal(calls[0].cookie, null);
    assert.equal(calls[0].redirect, "manual");
  } finally {
    globalThis.fetch = realFetch;
  }
});

test("the page copy follows the house rules", async () => {
  const res = await worker.fetch(get("/members/"), env());
  const html = await res.text();
  const words = [html, JSON.stringify(COPY)].join(" ");
  assert.doesNotMatch(words, /[–—]/, "no en or em dashes");
  assert.match(html, /class="mw-name">Spring Lakes Golf Club</, "club name set in the Cinzel caps class");
  assert.match(html, /our team/);
  assert.match(html, /noindex/);
  assert.doesNotMatch(html, /enquiry/i);
});

test("nothing secret is committed with the Worker", () => {
  const toml = readFileSync(new URL("./wrangler.toml", import.meta.url), "utf8");
  assert.doesNotMatch(toml, /^\s*account_id\s*=/m);
  assert.doesNotMatch(toml, /MEMBERS_PASSWORD\s*=|COOKIE_SECRET\s*=/);
  assert.match(toml, /run_worker_first\s*=\s*true/, "the Worker runs before any file is served");
  assert.match(toml, /binding\s*=\s*"ASSETS"/);
});
