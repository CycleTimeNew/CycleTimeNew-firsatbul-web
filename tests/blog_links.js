#!/usr/bin/env node
/* Blog and video links must open the right page on an address typed or shared without its final slash.

On /blog/post (no slash) a browser resolves "../other-post/" one level too high, which opened a 404 page.
Blog and video links therefore start at the site root. This test serves a built site locally, opens pages in a real
browser in three forms (no slash, no slash + "?", slash), clicks their blog and video links and compares the page
that opens with the one the link means. It runs with and without Vercel's trailingSlash redirect, so the
links do not depend on that setting. It does not run on Vercel and skips middleware.js.

Needs Playwright:  node tests/blog_links.js [folder of another build]     BROWSER=webkit for another engine,
REDIRECT=off or on for one half (to run both halves at the same time) */
const fs = require("fs"), http = require("http"), path = require("path"), playwright = require("playwright");

const FIXED = ["/blog/maltodextrin-in-food", "/blog/taraweeh-prayer-guide",       // pages where the fault was seen in Safari
  "/blog/how-to-tell-if-a-photo-is-ai-generated", "/blog/us-appraisal-gap-explained"];
const ROOT = path.resolve(process.argv[2] || path.join(__dirname, ".."));
let redirect = false;
const browserName = process.env.BROWSER || "chromium";
const TYPES = { ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml" };
const isFile = (p) => fs.existsSync(p) && fs.statSync(p).isFile();

const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://localhost"), p = decodeURIComponent(url.pathname);
  const go = (to) => { res.writeHead(308, { location: to + url.search }); res.end(); };
  if (p.endsWith("/index.html")) return go(p.slice(0, -"index.html".length));
  if (redirect && !p.endsWith("/") && !path.extname(p)) return go(p + "/");
  const file = [path.join(ROOT, p), path.join(ROOT, p, "index.html")].find((f) => f.startsWith(ROOT) && isFile(f));
  res.writeHead(file ? 200 : 404, { "content-type": TYPES[path.extname(file || "404.html")] || "application/octet-stream" });
  res.end(file ? fs.readFileSync(file) : "<h1>404</h1>");
});

(async () => {
  await new Promise((done) => server.listen(0, "127.0.0.1", done));
  const base = `http://127.0.0.1:${server.address().port}`;
  const browser = await playwright[browserName].launch();
  const context = await browser.newContext();
  await context.route("**/*", (r) => r.request().url().startsWith(base) && !["image", "font", "media"].includes(r.request().resourceType())
    ? r.continue() : r.abort());
  const posts = fs.readdirSync(path.join(ROOT, "blog"), { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => `/blog/${d.name}`).sort();
  const fixed = FIXED.filter((p) => posts.includes(p));
  const sample = posts.filter((_, i) => i % Math.ceil(posts.length / 4) === 0);
  // Every link on every page, without a browser: with and without the final slash it must mean the same page.
  let failed = 0, pages = 0;
  const all = fs.readdirSync(ROOT, { recursive: true }).filter((f) => /[\\/]index\.html$/.test(f) && !/(^|[\\/])(\.|node_modules)/.test(f)).map(path.dirname).sort();
  for (const dir of all) {
    const file = path.join(ROOT, dir, "index.html");
    if (!isFile(file)) continue;
    pages++;
    const where = (href, end) => new URL(href, `${base}/${dir.split(path.sep).join("/")}${end}`).href;
    const wrong = [...fs.readFileSync(file, "utf8").matchAll(/<(?:a|link)\b[^>]*?\bhref="([^"#][^"]*)"/g)].filter((m) => where(m[1], "/") !== where(m[1], ""));
    if (wrong.length) { failed += wrong.length; if (failed < 400 && pages % 20 === 1) console.log(`/${dir}: ${wrong.length} links depend on the slash, e.g. ${wrong[0][1]}`); }
  }
  console.log(`static: ${pages} pages, ${failed} links that depend on the final slash`);

  const hubs = all.filter((d) => path.basename(d) === "videos").map((d) => "/" + d.split(path.sep).join("/"));
  const videos = hubs.map((h) => h + "/" + fs.readdirSync(path.join(ROOT, h)).filter((d) => isFile(path.join(ROOT, h, d, "index.html"))).sort()[0]);
  const addresses = [...new Set([...fixed, ...sample, "/blog", "/tr/blog", "/de", "/tr", ...hubs, ...videos])].flatMap((p) => [p, p + "?", p + "/"]);
  async function check(address) {
    const page = await context.newPage();
    page.setDefaultTimeout(9000);
    const clean = address.replace(/[/?]+$/, "");
    const links = page.locator(clean.endsWith("/blog") ? "a.post-row" : clean.endsWith("/videos") ? "a.video-card"
      : /\/(blog|videos)\//.test(clean) ? "aside.more-posts a, nav.crumbs a:last-of-type" : 'a[href$="blog/"], a[href$="videos/"]');
    const open = () => page.goto(base + address, { waitUntil: "load" });
    const row = { address, clicks: [], faults: 0 };
    try {
      const first = await open(), hop = first.request().redirectedFrom();
      row.status = hop ? (await hop.response()).status() : first.status();
      row.landed = new URL(page.url()).pathname;
      const count = Math.min(4, await links.count());
      if (!count) throw new Error("no links to click");
      for (let i = 0; i < count; i++) {
        if (i) await open();
        // where the link leads on the address with its slash: that is the page it means
        const meant = new URL(await links.nth(i).getAttribute("href"), base + clean + "/").pathname;
        const answer = page.waitForResponse((r) => r.request().isNavigationRequest() && (r.status() < 300 || r.status() >= 400));
        await links.nth(i).evaluate((a) => a.click());
        const r = await answer, to = new URL(r.url()).pathname;
        await page.waitForURL((u) => u.pathname === to, { waitUntil: "load" });
        const verdict = r.status() !== 200 ? "dead" : to !== meant ? "wrong page" : "ok";
        row.clicks.push({ status: r.status(), to, verdict });
        if (verdict !== "ok") row.faults++;
      }
    } catch (e) { row.faults++; row.error = String(e).split("\n")[0]; }
    await page.close();
    return row;
  }

  for (redirect of { off: [false], on: [true] }[process.env.REDIRECT] || [false, true]) {
    const rows = [];
    let next = 0;
    await Promise.all([1, 2, 3, 4].map(async () => { while (next < addresses.length) { const i = next++; rows[i] = await check(addresses[i]); } }));
    console.log(`-- trailingSlash redirect ${redirect ? "on" : "off"}`);
    for (const r of rows) {
      console.log(`${r.address} -> ${r.status} ${r.landed} | clicks ${r.clicks.map((c) => c.verdict === "ok" ? c.status : `${c.status} ${c.verdict}`).join(", ")}${r.error ? " | " + r.error : ""}`);
      if (fixed.includes(r.address.replace(/[/?]+$/, ""))) r.clicks.forEach((c) => console.log(`      ${c.status} ${c.to}`));
    }
    const clicks = rows.flatMap((r) => r.clicks), count = (v) => clicks.filter((c) => c.verdict === v).length;
    console.log(`blog links: ${browserName} ${browser.version()}, redirect ${redirect ? "on" : "off"}, ${rows.length} addresses, ${clicks.length} clicks, ` +
      `${count("dead")} dead, ${count("wrong page")} wrong page, ${rows.filter((r) => r.error).length} test errors`);
    failed += rows.reduce((n, r) => n + r.faults, 0);
  }
  await browser.close();
  server.close();
  process.exit(failed ? 1 : 0);
})();
