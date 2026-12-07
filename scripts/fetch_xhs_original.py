#!/usr/bin/env python3
# fetch_xhs_original.py
#
# Fetches the ORIGINAL images from a Xiaohongshu (小红书 / RED) note, given a
# share link (short link like https://xhslink.cn/o/xxxxx or a full note URL).
#
# Route (designed to survive the rednote.com login-wall redirect):
#   1. Resolve the share link by following redirects ONE HOP AT A TIME (a
#      no-follow opener), collecting every URL and every body along the chain.
#      This captures the noteId even when the chain ends on a rednote.com
#      login wall, because the login-wall page carries the target path
#      (discovery/item/<id>) in its redirectPath / next / location fields.
#   2. Extract the noteId from the whole chain + all bodies (multiple
#      patterns: /discovery/item/<id>, /explore/<id>, /item/<id>, noteId=,
#      "noteId":"...", og:url, etc.).
#   3. With the noteId, fetch the SSR note page directly from
#      xiaohongshu.com (explore/<id> then discovery/item/<id>), which embeds
#      window.__INITIAL_STATE__ -> note.noteDetailMap[id].note.imageList.
#   4. Strip the CDN resize query (?imageView2/...) so the ORIGINAL
#      full-resolution bytes are served, then download each image.
#   5. Fallbacks if __INITIAL_STATE__ has no images: parse og:image meta,
#      then regex-scan all collected HTML for xhscdn.com / ci.xiaohongshu.com
#      image URLs.
#   6. Write manifest.json (note id, title, per-image sources).
#
# ASCII-only source.

import json
import os
import random
import re
import string
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36")


def base_headers(referer="https://www.xiaohongshu.com/"):
    # random-ish webId/gid so the request looks like a real browser session
    def rnd(n):
        return "".join(random.choices(string.hexdigits.lower()[:16], k=n))
    cookie = "webId=%s; gid=%s; abRequestId=%s" % (rnd(32), rnd(28), rnd(16))
    return {
        "User-Agent": UA,
        "Accept": ("text/html,application/xhtml+xml,application/xml;q=0.9,"
                   "image/avif,image/webp,*/*;q=0.8"),
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "identity",
        "Referer": referer,
        "Cookie": cookie,
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Upgrade-Insecure-Requests": "1",
    }


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Stop urllib from auto-following 3xx so we can walk the chain ourselves."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


NOFOLLOW = urllib.request.build_opener(NoRedirect)


def fetch_no_follow(url, headers, timeout=45):
    """GET without following redirects. Returns (code, body_bytes, location|None)."""
    req = urllib.request.Request(url, headers=headers)
    try:
        resp = NOFOLLOW.open(req, timeout=timeout)
        code = resp.getcode()
        body = resp.read()
        loc = resp.headers.get("Location")
        return code, body, loc
    except urllib.error.HTTPError as e:
        body = b""
        try:
            body = e.read()
        except Exception:
            pass
        loc = e.headers.get("Location") if e.headers else None
        return e.code, body, loc
    except Exception as e:
        sys.stderr.write("   net error %s: %s\n" % (url, e))
        return 0, b"", None


def find_js_or_meta_redirect(html):
    """Detect client-side redirects inside a body."""
    for pat in (
        r"location(?:\.href)?\s*=\s*['\"]([^'\"]+)['\"]",
        r"location\.replace\(\s*['\"]([^'\"]+)['\"]\s*\)",
        r"window\.location\s*=\s*['\"]([^'\"]+)['\"]",
        r"window\.location(?:\.href)?\s*=\s*['\"]([^'\"]+)['\"]",
        r"<meta[^>]+http-equiv=['\"]?refresh['\"]?[^>]+content=['\"]?\d+;\s*url=([^'\">]+)",
        r"redirectPath['\"]?\s*[:=]\s*['\"]([^'\"]+)['\"]",
        r"\"redirectUrl\"\s*:\s*\"([^\"]+)\"",
        r"\"next\"\s*:\s*\"([^\"]+)\"",
    ):
        m = re.search(pat, html, re.I)
        if m:
            return m.group(1)
    return None


def resolve_chain(start_url, max_hops=12):
    """Walk redirects manually. Returns (chain_urls, [(url, html), ...])."""
    chain = [start_url]
    bodies = []
    cur = start_url
    seen = set()
    for _ in range(max_hops):
        if cur in seen:
            break
        seen.add(cur)
        code, body, loc = fetch_no_follow(cur, base_headers())
        html = body.decode("utf-8", errors="replace")
        bodies.append((cur, html))
        nxt = loc
        if not nxt:
            nxt = find_js_or_meta_redirect(html)
        if not nxt:
            break
        nxt = urllib.parse.urljoin(cur, nxt.strip())
        chain.append("%s [via %d %s]" % (nxt, code, "loc" if loc else "js/meta"))
        cur = nxt
    return chain, bodies


NOTE_ID_PATTERNS = [
    r"/discovery/item/([A-Za-z0-9_-]{12,40})",
    r"/explore/([A-Za-z0-9_-]{12,40})(?:[/?#]|$)",
    r"/item/([A-Za-z0-9_-]{12,40})",
    r"/note/([A-Za-z0-9_-]{12,40})",
    r"[?&]noteId=([A-Za-z0-9_-]{12,40})",
    r"[?&]id=([A-Za-z0-9_-]{12,40})",
    r"\"noteId\"\s*:\s*\"([A-Za-z0-9_-]{12,40})\"",
    r"\"source_note_id\"\s*:\s*\"([A-Za-z0-9_-]{12,40})\"",
    r"noteId=([A-Za-z0-9_-]{12,40})",
]


def extract_note_id(chain, bodies):
    """Search the whole chain + all bodies for a noteId."""
    haystack = "\n".join(chain) + "\n"
    for url, html in bodies:
        haystack += html + "\n"
    for pat in NOTE_ID_PATTERNS:
        m = re.search(pat, haystack, re.I)
        if m:
            nid = m.group(1)
            # filter out obviously-not-id values like 'explore', 'item'
            if nid.lower() not in ("explore", "item", "discovery", "note"):
                return nid
    return None


def normalize_url(u):
    """Drop the imageView resize query so the CDN serves the original."""
    if not u:
        return u
    u = u.strip().replace("\\/", "/").replace("&amp;", "&")
    if u.startswith("//"):
        u = "https:" + u
    if not u.startswith("http"):
        u = "https://" + u
    # unescape unicode escapes that appear in JSON-embedded URLs
    try:
        u = u.encode("utf-8").decode("unicode_escape")
    except Exception:
        pass
    parsed = urllib.parse.urlparse(u)
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, parsed.path,
                                    parsed.params, "", ""))


def parse_initial_state(html):
    m = re.search(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*</script>",
                  html, re.S)
    if not m:
        m = re.search(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*;?\s*$",
                      html, re.S)
    if not m:
        return None
    raw = m.group(1)
    # bare `undefined` values are not valid JSON
    raw = re.sub(r"(?<=[:,\[])\s*undefined(?=\s*[,}\]])", " null", raw)
    raw = re.sub(r":\s*undefined(?=\s*[,}])", ": null", raw)
    try:
        return json.loads(raw)
    except Exception as e:
        sys.stderr.write("   WARN: __INITIAL_STATE__ parse failed: %s\n" % e)
        return None


def images_from_state(state, note_id):
    note = None
    title = ""
    try:
        ndm = state["note"]["noteDetailMap"]
        if note_id and note_id in ndm:
            note = ndm[note_id]["note"]
        else:
            for k, v in ndm.items():
                note = v.get("note")
                note_id = k
                break
    except Exception:
        pass
    if not note:
        try:
            note = state["note"]["note"]
        except Exception:
            pass
    if not note:
        return note_id, title, []
    title = note.get("title") or note.get("desc") or ""
    imgs = note.get("imageList") or []
    out = []
    for img in imgs:
        cand = (img.get("urlDefault") or img.get("url")
                or img.get("original") or img.get("urlPre") or "")
        if not cand and img.get("infoList"):
            # pick the largest / non-watermark entry
            best = ""
            for info in img["infoList"]:
                iu = info.get("url") or ""
                if iu:
                    best = iu
            cand = best
        if cand:
            out.append(normalize_url(cand))
    return note_id, title, out


def og_image(html):
    m = re.search(r"<meta[^>]+property=['\"]og:image['\"][^>]+content=['\"]([^'\"]+)['\"]",
                  html, re.I)
    if not m:
        m = re.search(r"<meta[^>]+content=['\"]([^'\"]+)['\"][^>]+property=['\"]og:image['\"]",
                      html, re.I)
    return normalize_url(m.group(1)) if m else None


def regex_images(*htmls):
    found = []
    for html in htmls:
        for u in re.findall(
            r"https?://(?:sns-img-[\w-]+|ci|ci-bd|natalie|ci\.xiaohongshu)\.[\w.-]+/[^\s\"'<>\\]+",
            html):
            found.append(u)
        for u in re.findall(r"https?://[\w.-]*xhscdn\.com/[^\s\"'<>\\]+", html):
            found.append(u)
    seen = []
    for u in found:
        n = normalize_url(u)
        if n not in seen:
            seen.append(n)
    return seen


def fetch_note_html(note_id):
    """Try several hosts/paths; return the HTML with the most promise."""
    candidates = [
        "https://www.xiaohongshu.com/explore/%s" % note_id,
        "https://www.xiaohongshu.com/discovery/item/%s" % note_id,
        "https://www.xiaohongshu.com/item/%s" % note_id,
        "https://www.rednote.com/discovery/item/%s" % note_id,
        "https://www.rednote.com/explore/%s" % note_id,
    ]
    best = None
    for url in candidates:
        print("   try note page: %s" % url)
        # follow redirects this time (opener without NoRedirect) to land on the
        # rendered page; but also capture chain via no-follow for diagnostics
        code, body, loc = fetch_no_follow(url, base_headers(referer=url))
        html = body.decode("utf-8", errors="replace")
        print("      code=%d bytes=%d has_INITSTATE=%s has_imageList=%s loc=%s"
              % (code, len(html),
                 "window.__INITIAL_STATE__" in html,
                 "imageList" in html,
                 loc))
        if "imageList" in html or "__INITIAL_STATE__" in html or "og:image" in html.lower():
            if best is None or ("imageList" in html and "imageList" not in (best[1] if best else "")):
                best = (url, html)
        if best and "imageList" in best[1]:
            break
    return best


def main():
    share_url = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("XHS_URL", "")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "xhs-original-images"
    if not share_url:
        sys.stderr.write("usage: fetch_xhs_original.py <share_url> [out_dir]\n")
        return 2
    os.makedirs(out_dir, exist_ok=True)

    print("== STEP 1: resolve share link: %s" % share_url)
    chain, bodies = resolve_chain(share_url)
    print("   redirect chain (%d hops):" % len(chain))
    for c in chain:
        print("     - %s" % c)

    print("== STEP 2: extract noteId")
    note_id = extract_note_id(chain, bodies)
    print("   note_id = %s" % note_id)

    # gather all html we already have
    all_html = [h for _, h in bodies]

    urls = []
    title = ""

    # 3a. try __INITIAL_STATE__ from any body we already fetched (short link may
    #     have landed on a page that embeds it)
    for html in all_html:
        st = parse_initial_state(html)
        if st:
            nid, ttl, imgs = images_from_state(st, note_id)
            if nid:
                note_id = nid
            if ttl:
                title = ttl
            if imgs:
                urls = imgs
                print("   images from __INITIAL_STATE__ in chain body: %d"
                      % len(imgs))
                break

    # 3b. if still nothing, fetch the note page directly by noteId
    if not urls and note_id:
        print("== STEP 3: fetch note page by noteId")
        best = fetch_note_html(note_id)
        if best:
            nurl, nhtml = best
            all_html.append(nhtml)
            st = parse_initial_state(nhtml)
            if st:
                nid, ttl, imgs = images_from_state(st, note_id)
                if nid:
                    note_id = nid
                if ttl:
                    title = ttl
                if imgs:
                    urls = imgs
                    print("   images from note page __INITIAL_STATE__: %d"
                          % len(imgs))
            if not urls:
                og = og_image(nhtml)
                if og:
                    urls = [og]
                    print("   using og:image fallback: %s" % og)

    # 3c. last resort: regex scan everything
    if not urls:
        print("== STEP 4: regex fallback across all collected HTML")
        urls = regex_images(*all_html)
        print("   regex images: %d" % len(urls))

    # de-dupe, keep order
    urls = list(dict.fromkeys(urls))
    print("   TOTAL images found: %d" % len(urls))

    if not urls:
        sys.stderr.write("ERROR: no images extracted.\n")
        for url, html in bodies[:3]:
            sys.stderr.write("---- body @ %s (first 1200 chars) ----\n"
                             % url)
            sys.stderr.write(html[:1200] + "\n")
        # write a diagnostic manifest so the run isn't a black box
        with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump({
                "share_url": share_url,
                "chain": chain,
                "note_id": note_id,
                "title": title,
                "image_count": 0,
                "images": [],
                "bodies_preview": [{"url": u, "head": h[:3000]} for u, h in bodies[:6]],
            }, f, ensure_ascii=False, indent=2)
        return 3

    print("== STEP 5: download originals")
    saved = []
    for i, u in enumerate(urls, 1):
        ext = ".jpg"
        path = urllib.parse.urlparse(u).path.lower()
        for e in (".png", ".jpeg", ".jpg", ".webp", ".gif"):
            if path.endswith(e):
                ext = e
                break
        fname = "xhs_%s_%02d%s" % (note_id or "note", i, ext)
        fpath = os.path.join(out_dir, fname)
        print("   [%d/%d] %s -> %s" % (i, len(urls), u, fpath))
        try:
            dcode, dbody, _ = fetch_no_follow(
                u, base_headers(referer="https://www.xiaohongshu.com/"))
            if dcode and dcode >= 400 or not dbody:
                # retry with a image Accept header
                ih = base_headers(referer="https://www.xiaohongshu.com/")
                ih["Accept"] = "image/avif,image/webp,image/*,*/*;q=0.8"
                ih["Sec-Fetch-Dest"] = "image"
                ih["Sec-Fetch-Mode"] = "no-cors"
                ih["Sec-Fetch-Site"] = "cross-site"
                dcode, dbody, _ = fetch_no_follow(u, ih)
            with open(fpath, "wb") as f:
                f.write(dbody)
            saved.append({"index": i, "file": fname, "size": len(dbody),
                          "http": dcode, "source_url": u})
        except Exception as e:
            sys.stderr.write("   FAIL %s: %s\n" % (u, e))

    manifest = {
        "share_url": share_url,
        "chain": chain,
        "note_id": note_id,
        "title": title,
        "image_count": len(saved),
        "images": saved,
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("== done: %d images saved to %s" % (len(saved), out_dir))
    print("   title: %s" % title)
    return 0 if saved else 4


if __name__ == "__main__":
    sys.exit(main())
