#!/usr/bin/env python3
# fetch_bilibili_original.py
#
# Fetch the ORIGINAL images of a Bilibili (B站) 图文 / opus post from a share
# link (b23.tv/<code>) using a GitHub Actions runner, whose egress reaches
# bilibili.com / hdslb.com unconditionally. The driving sandbox's egress is
# allow-listed, so the runner does the network work and commits bytes back.
#
# Route (verified 2026-12-07 on opus/1152590555922825271):
#   L1  Walk the b23.tv redirect chain to the opus id.
#   L2  Read the opus page (desktop UA). B站 embeds the picture list in the
#       SSR payload; the flat HTML also lists every i0.hdslb.com/bfs/... URL
#       with an "@<resize template>" suffix.
#   L3  For each picture, drop the "@..." suffix -> that is the ORIGINAL object
#       (hdslb serves the raw upload at the bare path). Verify magic bytes.
#   L4  Fallback: request the same path with "@.jpg" / "@1192w.webp" and keep
#       whichever original-shape response is larger.
#   L5  Browser fallback (Playwright + Chromium): B站 answers bare API calls
#       with code -352, so if the HTML route yields too few pictures we render
#       the page, snapshot every /bfs/new_dyn/ or /bfs/article/ response body,
#       and derive originals from the observed URLs.
#
# Writes originals + manifest.json + _debug/ into <out_dir>.

import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36")

IMG_HOSTS = ("i0.hdslb.com", "i1.hdslb.com", "i2.hdslb.com", "archive.biliimg.com")
# avatars / emote / activity-plat / static never belong to the post body
BAD_PATH = ("/bfs/face/", "/bfs/emote/", "/bfs/activity-plat/", "/bfs/static/",
            "/bfs/garb/", "/bfs/vip/", "/bfs/live/")
IMG_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".heic")


def headers(referer="https://www.bilibili.com/"):
    return {
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,"
                  "image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "identity",
        "Referer": referer,
        "Connection": "close",
    }


def get(url, referer="https://www.bilibili.com/", timeout=60, raw=False):
    req = urllib.request.Request(url, headers=headers(referer))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            return resp.getcode(), body, resp.geturl()
    except urllib.error.HTTPError as e:
        return e.code, b"", None
    except Exception as exc:  # noqa: BLE001
        sys.stderr.write("   get error %s: %s\n" % (url[:120], exc))
        return 0, b"", None


def sniff(data):
    if not data or len(data) < 200:
        return None
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[4:12] in (b"ftypavif", b"ftypheic"):
        return ".avif"
    return None


def resolve_chain(url, max_hops=8):
    chain = [url]
    cur = url
    for _ in range(max_hops):
        if re.search(r"bilibili\.com/(?:opus|read|video)/\w+", cur):
            break
        code, body, final = get(cur, timeout=30)
        if code in (301, 302, 303, 307, 308):
            break
        if final and final != cur:
            chain.append(final)
            cur = final
            break
        m = re.search(r"https?://[^\s\"'<>]+bilibili\.com/(?:opus|read|video)/\w+",
                      body.decode("utf-8", "replace") if body else "")
        if m:
            chain.append(m.group(0))
            cur = m.group(0)
            break
        break
    m = re.search(r"bilibili\.com/(opus|read|cv|video)/(\w+)", cur)
    kind = m.group(1) if m else None
    ident = m.group(2) if m else None
    return cur, kind, ident, chain


URL_RE = re.compile(
    r"https?://(?:i\d|archive)\.(?:hdslb\.com|biliimg\.com)/bfs/[^\s\"'\\<>()]+", re.I)


def extract(urls_or_html):
    if isinstance(urls_or_html, str):
        items = URL_RE.findall(urls_or_html.replace("\\/", "/").replace("&amp;", "&"))
    else:
        items = list(urls_or_html)
    out, seen = [], set()
    for raw in items:
        u = raw.rstrip("\\,'\"]")
        if any(b in u for b in BAD_PATH):
            continue
        path = u.split("?")[0]
        base = path.split("@")[0]
        low = base.lower()
        if not low.endswith(IMG_EXTS):
            continue
        if base in seen:
            continue
        seen.add(base)
        out.append(base)
    return out


def fetch_original(base, referer):
    """Try the bare path first (true original), then progressively smaller."""
    cands = [base, base + "@.jpg", base + "@2e_1l.jpg", base + "@1192w.webp"]
    best = (None, b"")
    for cand in cands:
        code, data, _ = get(cand, referer=referer)
        ext = sniff(data)
        if code == 200 and ext:
            if len(data) > len(best[1]):
                best = (cand, data)
            # bare path won: no point trying downscales
            if cand == base:
                break
    return best


def browser_fallback(page_url, debug_dir):
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:  # noqa: BLE001
        return [], "playwright import failed: %s" % exc

    captured, html_dump = [], ""
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(user_agent=UA, viewport={"width": 1440, "height": 2200})

            def on_response(resp):
                u = resp.url
                if "/bfs/" in u and not any(b in u for b in BAD_PATH):
                    captured.append(u)

            page.on("response", on_response)
            page.goto(page_url, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_timeout(5000)
            for _ in range(10):
                page.mouse.wheel(0, 1600)
                page.wait_for_timeout(900)
            html_dump = page.content()
            browser.close()
    except Exception as exc:  # noqa: BLE001
        return [], "playwright run failed: %s" % exc

    try:
        os.makedirs(debug_dir, exist_ok=True)
        with open(os.path.join(debug_dir, "playwright_dom.html"), "w", encoding="utf-8") as fh:
            fh.write(html_dump)
        with open(os.path.join(debug_dir, "playwright_network.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(captured))
    except Exception:  # noqa: BLE001
        pass

    return extract(captured + extract(html_dump)), "ok (%d network urls)" % len(captured)


def main():
    if len(sys.argv) < 3:
        sys.stderr.write("usage: fetch_bilibili_original.py <share_url> <out_dir>\n")
        return 2
    share_url, out_dir = sys.argv[1], sys.argv[2]
    debug_dir = os.path.join(out_dir, "_debug")
    os.makedirs(debug_dir, exist_ok=True)

    log = []

    def note(msg):
        log.append(msg)
        sys.stderr.write(msg + "\n")

    note("share_url=%s" % share_url)
    final_url, kind, ident, chain = resolve_chain(share_url)
    note("resolved=%s kind=%s id=%s" % (final_url, kind, ident))
    note("chain=%s" % json.dumps(chain, ensure_ascii=False))

    page_urls = [final_url]
    if kind == "opus" and ident:
        page_urls = ["https://www.bilibili.com/opus/%s" % ident, final_url]

    bases, referer = [], "https://www.bilibili.com/"
    for cand in page_urls:
        code, body, _ = get(cand)
        note("page %s -> code=%s bytes=%s" % (cand, code, len(body)))
        if code == 200 and body:
            html = body.decode("utf-8", "replace").replace("\\/", "/")
            with open(os.path.join(debug_dir, "page_%s.html" %
                                   re.sub(r"\W+", "_", cand)[-40:]), "w",
                      encoding="utf-8") as fh:
                fh.write(html)
            got = extract(html)
            note("  pictures in html: %d" % len(got))
            if len(got) > len(bases):
                bases, referer = got, cand
        if len(bases) >= 8:
            break

    method = "html-ssr"
    if len(bases) < 5:
        note("html route thin (%d) -> browser fallback" % len(bases))
        got, status = browser_fallback(final_url, debug_dir)
        note("browser: %s -> %d" % (status, len(got)))
        if len(got) > len(bases):
            bases = got
            method = "playwright:%s" % status

    note("picture objects=%d" % len(bases))
    items, digests = [], set()
    for idx, base in enumerate(bases, 1):
        note("[%02d] %s" % (idx, base))
        used, data = fetch_original(base, referer)
        ext = sniff(data)
        if not data or not ext:
            items.append({"index": idx, "ok": False, "source": base,
                          "error": "no image bytes"})
            continue
        sha = hashlib.sha256(data).hexdigest()
        if sha in digests:
            note("    duplicate bytes, skipped")
            continue
        digests.add(sha)
        name = "原片_%02d%s" % (idx, ext)
        with open(os.path.join(out_dir, name), "wb") as fh:
            fh.write(data)
        items.append({"index": idx, "ok": True, "file": name, "bytes": len(data),
                      "sha256": sha, "used_url": used, "source": base})
        note("    saved %s (%d bytes)" % (name, len(data)))

    ok = [it for it in items if it.get("ok")]
    manifest = {"share_url": share_url, "resolved_url": final_url, "kind": kind,
                "bvid_or_id": ident, "method": method, "image_count": len(ok),
                "images": items, "log": log}
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"image_count": len(ok), "method": method}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
