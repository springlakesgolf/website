// Local test harness for the members Worker, no Cloudflare account needed.
//
//   MEMBERS_PASSWORD=some-test-password node tools/members-worker/dev.mjs
//
// Serves http://localhost:8787 through worker.js in ORIGIN mode, proxying the
// staff preview (or ORIGIN=... to point elsewhere). PORT changes the port.
// Without MEMBERS_PASSWORD the members area answers 503, which is the
// fail closed behaviour to check. COOKIE_SECRET defaults to a fresh random value
// per run, so restarting signs everyone out.
import { createServer } from "node:http";
import { randomBytes } from "node:crypto";
import { Readable } from "node:stream";
import worker from "./worker.js";

const PORT = Number(process.env.PORT || 8787);
const env = {
  ORIGIN: process.env.ORIGIN || "https://springlakesgolf.github.io/website",
  MEMBERS_PASSWORD: process.env.MEMBERS_PASSWORD || "",
  COOKIE_SECRET: process.env.COOKIE_SECRET || randomBytes(32).toString("hex"),
};

createServer(async (req, res) => {
  try {
    const url = `http://localhost:${PORT}${req.url}`;
    const headers = new Headers();
    for (const [k, v] of Object.entries(req.headers)) {
      if (Array.isArray(v)) v.forEach((x) => headers.append(k, x));
      else if (v !== undefined) headers.set(k, v);
    }
    headers.delete("host");
    const hasBody = !["GET", "HEAD"].includes(req.method);
    const request = new Request(url, {
      method: req.method,
      headers,
      body: hasBody ? Readable.toWeb(req) : undefined,
      duplex: hasBody ? "half" : undefined,
    });
    const response = await worker.fetch(request, env);
    // Node's fetch has already decompressed the body, so the length and
    // encoding headers from the origin no longer describe it.
    const out = {};
    response.headers.forEach((v, k) => {
      if (k === "content-encoding" || k === "content-length" || k === "set-cookie") return;
      out[k] = v;
    });
    const cookies = response.headers.getSetCookie();
    if (cookies.length) out["set-cookie"] = cookies;
    res.writeHead(response.status, out);
    if (response.body && req.method !== "HEAD") {
      Readable.fromWeb(response.body).pipe(res);
    } else {
      res.end();
    }
  } catch (err) {
    console.error(err);
    res.writeHead(500, { "content-type": "text/plain" });
    res.end("harness error");
  }
}).listen(PORT, "127.0.0.1", () => {
  console.log(`members worker harness on http://localhost:${PORT} -> ${env.ORIGIN}`);
  console.log(env.MEMBERS_PASSWORD ? "members password set" : "no MEMBERS_PASSWORD: /members/ will answer 503");
});
