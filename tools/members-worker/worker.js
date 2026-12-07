// Spring Lakes website, Cloudflare Worker for launch.
//
// What it does:
//  1. Serves the built site from the Worker's own static assets (env.ASSETS),
//     so there is no second public copy that skips the checks below.
//  2. Keeps /members/ (and everything under it) behind one shared password held
//     as a Worker secret. A correct password sets a signed cookie for 30 days.
//  3. Adds the club platform's security headers to every response.
//
// ORIGIN mode (env.ORIGIN, no ASSETS) proxies another copy of the site instead.
// It exists for the local test harness (dev.mjs). Do not use it in production in
// front of GitHub Pages: the github.io copy of /members/ would stay open.
//
// Secrets: MEMBERS_PASSWORD (the shared password) and COOKIE_SECRET (32+ random
// bytes, hex). Missing either one closes /members/ with a 503; it never opens.
// Binding LOGIN_LIMITER (Workers rate limiting) caps password tries per
// network address. When the Worker serves the site (ASSETS), a missing limiter
// also closes /members/ with a 503. See README.md in this folder.

export const COOKIE_NAME = "__Host-slg_members";
export const MAX_AGE = 30 * 24 * 60 * 60; // seconds
export const MAX_BODY = 2048; // bytes; the form sends one short field
const CLUB_PHONE = "905-640-3633";

// Same set as the club platform (springlakes-tournaments next.config.ts) with
// three changes for a public brochure site: framing by the site itself is
// allowed (SAMEORIGIN) in case a staff page embeds a public one; HSTS leaves
// out includeSubDomains because the club's mail subdomains are managed by
// Lightspeed and may not all speak HTTPS; and the CSP stays limited to the
// directives that cannot break the site's fonts, forms, weather or video.
export const SECURITY_HEADERS = {
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "SAMEORIGIN",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
  "Content-Security-Policy": "frame-ancestors 'self'; base-uri 'self'; form-action 'self'; object-src 'none'",
  "Cross-Origin-Opener-Policy": "same-origin",
  "Strict-Transport-Security": "max-age=63072000",
};

const enc = new TextEncoder();

/**
 * The one spelling of a path that every check and the upstream fetch use.
 * Percent codes are decoded once, backslashes count as slashes, repeated
 * slashes collapse and dot segments are resolved. Returns the decoded path
 * (for checking) and a re-encoded copy (for forwarding), so the upstream sees
 * exactly the path that was checked and cannot decode a second layer itself.
 * Returns null for a malformed percent code.
 */
export function canonicalPath(pathname) {
  let decoded;
  try {
    decoded = decodeURIComponent(pathname);
  } catch {
    return null;
  }
  if (decoded.includes("\0")) return null;
  const unified = decoded.replace(/\\/g, "/");
  const segs = [];
  for (const s of unified.split("/")) {
    if (s === "" || s === ".") continue;
    if (s === "..") segs.pop();
    else segs.push(s);
  }
  const lastSeg = unified.split("/").pop();
  const dir = segs.length > 0 && (unified.endsWith("/") || lastSeg === "." || lastSeg === "..");
  const path = "/" + segs.join("/") + (dir ? "/" : "");
  const encoded = "/" + segs.map(encodeURIComponent).join("/") + (dir ? "/" : "");
  return { path, encoded };
}

/** /members, /members/, /members/anything, /members.html, any letter case. */
export function isProtected(path) {
  return /^\/members(?:[/.]|$)/i.test(path);
}

function b64url(bytes) {
  let s = "";
  for (const b of new Uint8Array(bytes)) s += String.fromCharCode(b);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

/** Equal strings, compared in time that does not depend on where they differ. */
export async function safeEqual(a, b) {
  const [x, y] = await Promise.all([
    crypto.subtle.digest("SHA-256", enc.encode(String(a))),
    crypto.subtle.digest("SHA-256", enc.encode(String(b))),
  ]);
  const xa = new Uint8Array(x);
  const ya = new Uint8Array(y);
  let diff = 0;
  for (let i = 0; i < xa.length; i++) diff |= xa[i] ^ ya[i];
  return diff === 0;
}

function configured(env) {
  return Boolean(
    env && typeof env.MEMBERS_PASSWORD === "string" && env.MEMBERS_PASSWORD.trim() &&
    typeof env.COOKIE_SECRET === "string" && env.COOKIE_SECRET.trim() &&
    // in production (the Worker serves the site) password guessing must be capped
    (!env.ASSETS || env.LOGIN_LIMITER),
  );
}

/**
 * The request body as text, or null once it passes max bytes. Reads the stream
 * itself, so a body sent without a Content-Length (chunked) is capped too.
 */
export async function readCapped(request, max) {
  if (!request.body) return "";
  const reader = request.body.getReader();
  const chunks = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > max) {
      try { await reader.cancel(); } catch {}
      return null;
    }
    chunks.push(value);
  }
  const all = new Uint8Array(size);
  let at = 0;
  for (const c of chunks) { all.set(c, at); at += c.byteLength; }
  return new TextDecoder().decode(all);
}

/**
 * The signing key mixes in the password, so changing the password signs every
 * member out at once.
 */
async function sign(env, exp) {
  const key = await crypto.subtle.importKey(
    "raw",
    enc.encode(`${env.COOKIE_SECRET}\n${env.MEMBERS_PASSWORD}`),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  return b64url(await crypto.subtle.sign("HMAC", key, enc.encode(`members.${exp}`)));
}

export async function makeCookieValue(env, nowSec) {
  const exp = nowSec + MAX_AGE;
  return `${exp}.${await sign(env, exp)}`;
}

export async function cookieValid(env, value, nowSec) {
  if (typeof value !== "string") return false;
  const m = /^(\d{1,12})\.([A-Za-z0-9_-]{43})$/.exec(value);
  if (!m) return false;
  const exp = Number(m[1]);
  if (exp <= nowSec || exp > nowSec + MAX_AGE + 300) return false;
  return safeEqual(m[2], await sign(env, exp));
}

function readCookie(request, name) {
  const header = request.headers.get("Cookie") || "";
  for (const part of header.split(";")) {
    const i = part.indexOf("=");
    if (i > 0 && part.slice(0, i).trim() === name) return part.slice(i + 1).trim();
  }
  return null;
}

function withHeaders(response, extra = {}) {
  const r = new Response(response.body, response);
  for (const [k, v] of Object.entries(SECURITY_HEADERS)) r.headers.set(k, v);
  for (const [k, v] of Object.entries(extra)) r.headers.set(k, v);
  return r;
}

const PRIVATE = { "Cache-Control": "private, no-store", "X-Robots-Tag": "noindex, nofollow" };

function page(status, { title, lead, error, form }) {
  const body = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>${title} | Spring Lakes Golf Club</title>
<link rel="icon" type="image/png" href="/assets/img/heron-flying-icon-64.png">
<link rel="stylesheet" href="/assets/css/style.css">
<style>
body{background:var(--cream,#f7f5ef);min-height:100vh;display:flex;flex-direction:column}
.mw-band{background:var(--navy,#323C60);padding:22px 16px;text-align:center}
.mw-band a{display:inline-flex;flex-direction:column;align-items:center;gap:10px;text-decoration:none}
.mw-band img{width:64px;height:auto}
.mw-name{font-family:var(--display,'Cinzel',Georgia,serif);color:var(--gold-soft,#cdb155);font-size:1.02rem;font-weight:600;letter-spacing:.17em;text-transform:uppercase;line-height:1.3}
.mw-main{flex:1;display:flex;align-items:flex-start;justify-content:center;padding:clamp(40px,8vh,72px) 16px 64px}
.mw-card{background:#fff;border:1px solid var(--line,#e3ded1);border-radius:var(--radius,4px);width:100%;max-width:420px;padding:36px 28px}
.mw-card h1{font-size:2.3rem;margin:0 0 .6rem}
.mw-card p{margin:0 0 1.2rem;color:var(--ink,#222639);text-wrap:balance}
.mw-card label{display:block;font-weight:600;font-size:.82rem;letter-spacing:.08em;text-transform:uppercase;color:var(--navy,#323C60);margin:0 0 .45rem}
.mw-card input[type=password]{width:100%;font:inherit;font-size:1rem;padding:12px 14px;min-height:48px;border:1.5px solid var(--line,#e3ded1);border-radius:var(--radius,4px);background:#fff;color:var(--ink,#222639)}
.mw-card input[type=password]:focus{outline:3px solid var(--gold-soft,#cdb155);outline-offset:1px;border-color:var(--navy,#323C60)}
.mw-card .btn{width:100%;justify-content:center;margin-top:18px;font-size:1rem;font-weight:600;min-height:48px}
.mw-card .mw-error{background:#fbeeee;border-left:3px solid #a33;color:#6b1f1f;padding:10px 14px;margin:0 0 1.1rem;font-size:.95rem}
.mw-card .mw-help{font-size:.92rem;color:var(--muted,#5b6178);margin:1.4rem 0 0}
.mw-help a[href^=tel]{white-space:nowrap}
.mw-help a{color:var(--navy,#323C60);font-weight:600;display:inline-block;padding:6px 0}
</style></head>
<body>
<header class="mw-band"><a href="/" aria-label="Spring Lakes Golf Club home"><img src="/assets/img/heron-gold.png" width="416" height="321" alt=""><span class="mw-name">Spring Lakes Golf Club</span></a></header>
<main class="mw-main"><div class="mw-card">
<h1>${title}</h1>
<p>${lead}</p>
${error ? `<p class="mw-error" role="alert">${error}</p>` : ""}
${form ? `<form method="post" action="">
<label for="mw-password">Members password</label>
<input id="mw-password" name="password" type="password" autocomplete="current-password" required autofocus>
<button class="btn btn-gold" type="submit">Continue</button>
</form>` : ""}
<p class="mw-help">Need a hand? Call our team at <a href="tel:+19056403633">${CLUB_PHONE}</a>.<br><a href="/">Back to the home page</a></p>
</div></main>
</body></html>`;
  return new Response(body, {
    status,
    headers: { "Content-Type": "text/html; charset=utf-8" },
  });
}

export const COPY = {
  login: { title: "Members area", lead: "Enter the members password to continue.", form: true },
  wrong: "That password did not work. Please try again.",
  tooMany: "Too many tries. Please wait a minute, then try again.",
  closed: { title: "Members area", lead: "The members area is closed for a moment. Please try again later.", form: false },
};

function clearCookie() {
  return `${COOKIE_NAME}=; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=0`;
}

async function fetchSite(request, env, canon, search) {
  const headers = new Headers(request.headers);
  headers.delete("Cookie");
  headers.delete("Authorization");
  if (env.ASSETS) {
    const url = new URL(request.url);
    url.pathname = canon.encoded;
    url.search = search;
    return env.ASSETS.fetch(new Request(url.toString(), { method: request.method, headers }));
  }
  const origin = String(env.ORIGIN || "").replace(/\/+$/, "");
  if (!origin) return new Response("Site not configured", { status: 503 });
  const res = await fetch(origin + canon.encoded + search, {
    method: request.method,
    headers,
    redirect: "manual",
  });
  const loc = res.headers.get("Location");
  if (loc && loc.startsWith(origin)) {
    const r = new Response(res.body, res);
    r.headers.set("Location", new URL(request.url).origin + loc.slice(origin.length));
    return r;
  }
  return res;
}

async function handleLogin(request, env, canon, url) {
  const origin = request.headers.get("Origin");
  if (origin && origin !== url.origin) return page(403, { ...COPY.login, error: COPY.wrong });
  // no Origin: a browser that still says where the form came from must say this site
  const site = (request.headers.get("Sec-Fetch-Site") || "").toLowerCase();
  if (!origin && site && site !== "same-origin" && site !== "none") {
    return page(403, { ...COPY.login, error: COPY.wrong });
  }

  const type = (request.headers.get("Content-Type") || "").split(";")[0].trim().toLowerCase();
  if (type !== "application/x-www-form-urlencoded") return new Response("Unsupported form", { status: 415 });
  const declared = Number(request.headers.get("Content-Length") || 0);
  if (declared > MAX_BODY) return new Response("Form too large", { status: 413 });
  const text = await readCapped(request, MAX_BODY);
  if (text === null) return new Response("Form too large", { status: 413 });

  if (env.LOGIN_LIMITER) {
    const ip = request.headers.get("CF-Connecting-IP") || "unknown";
    const { success } = await env.LOGIN_LIMITER.limit({ key: ip });
    if (!success) return page(429, { ...COPY.login, error: COPY.tooMany });
  }

  const typed = (new URLSearchParams(text).get("password") || "").trim();
  if (!typed || !(await safeEqual(typed, env.MEMBERS_PASSWORD.trim()))) {
    return page(401, { ...COPY.login, error: COPY.wrong });
  }

  const value = await makeCookieValue(env, Math.floor(Date.now() / 1000));
  return new Response(null, {
    status: 303,
    headers: {
      Location: canon.encoded + url.search,
      "Set-Cookie": `${COOKIE_NAME}=${value}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${MAX_AGE}`,
    },
  });
}

export async function handle(request, env) {
  const url = new URL(request.url);
  const canon = canonicalPath(url.pathname);
  if (!canon) return withHeaders(new Response("Bad request", { status: 400 }));

  const method = request.method.toUpperCase();
  const guarded = isProtected(canon.path);

  if (guarded && /^\/members\/sign-out\/?$/i.test(canon.path)) {
    return withHeaders(
      new Response(null, { status: 303, headers: { Location: "/", "Set-Cookie": clearCookie() } }),
      PRIVATE,
    );
  }

  if (!guarded) {
    if (method !== "GET" && method !== "HEAD") {
      return withHeaders(new Response("Method not allowed", { status: 405, headers: { Allow: "GET, HEAD" } }));
    }
    return withHeaders(await fetchSite(request, env, canon, url.search));
  }

  if (!configured(env)) return withHeaders(page(503, COPY.closed), PRIVATE);

  if (method === "POST") return withHeaders(await handleLogin(request, env, canon, url), PRIVATE);
  if (method !== "GET" && method !== "HEAD") {
    return withHeaders(new Response("Method not allowed", { status: 405, headers: { Allow: "GET, HEAD, POST" } }), PRIVATE);
  }

  const ok = await cookieValid(env, readCookie(request, COOKIE_NAME), Math.floor(Date.now() / 1000));
  if (!ok) return withHeaders(page(401, COPY.login), PRIVATE);
  return withHeaders(await fetchSite(request, env, canon, url.search), PRIVATE);
}

export default {
  fetch(request, env) {
    return handle(request, env);
  },
};
