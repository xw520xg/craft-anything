#!/usr/bin/env python3
# fetch_xhs_original.py
#
# Fetches the ORIGINAL images from a Xiaohongshu (小红书 / RED) note, given a
# share link (short link like https://xhslink.cn/o/xxxxx or a full note URL).
#
# Strategy (layered, each layer a fallback):
#   L1. Manual one-hop redirect walk of the short link, collecting every URL
#       and body. Extract noteId from the whole chain (login-wall pages carry
#       the target discovery/item/<id> in redirectPath/next/location).
#   L2. Fetch the SSR note page directly on xiaohongshu.com (explore/<id>,
#       discovery/item/<id>) and parse window.__INITIAL_STATE__ ->
#       note.noteDetailMap[id].note.imageList.
#   L3. og:image meta from any fetched page.
#   L4. Playwright headless Chromium: drive the short link / note page in a
#       real browser (executes JS, follows client-side redirects, bypasses the
#       naive bot checks that block raw HTTP). Scrape __INITIAL_STATE__ /
#       <img> / og:image from the rendered DOM.
#   L5. Regex scan of all collected HTML for xhscdn.com image URLs.
# Then strip the CDN resize query (?imageView2/...) to fetch ORIGINAL bytes.
# A diagnostic manifest.json is ALWAYS written (chain, noteId, previews) so the
# run is never a black box.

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
    def rnd(n):
        return "".join(random.choices("0123456789abcdef", k=n))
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
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


NOFOLLOW = urllib.request.build_opener(NoRedirect)


def fetch_no_follow(url, headers, timeout=45):
    req = urllib.request.Request(url, headers=headers)
    try:
        resp = NOFOLLOW.open(req, timeout=timeout)
        return resp.getcode(), resp.read(), resp.headers.get("Location")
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
        nxt = loc or find_js_or_meta_redirect(html)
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
    r"[?&]source_note_id=([A-Za-z0-9_-]{12,40})",
    r"\"noteId\"\s*:\s*\"([A-Za-z0-9_-]{12,40})\"",
    r"\"source_note_id\"\s*:\s*\"([A-Za-z0-9_-]{12,40})\"",
]


def extract_note_id(chain, bodies):
    haystack = "\n".join(chain) + "\n"
    for _, html in bodies:
        haystack += html + "\n"
    for pat in NOTE_ID_PATTERNS:
        m = re.search(pat, haystack, re.I)
        if m:
            nid = m.group(1)
            if nid.lower() not in ("explore", "item", "discovery", "note"):
                return nid
    return None


def normalize_url(u):
    if not u:
        return u
    u = u.strip().replace("\\/", "/").replace("&amp;", "&")
    if u.startswith("//"):
        u = "https:" + u
    if not u.startswith("http"):
        u = "https://" + u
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
            for info in img["infoList"]:
                iu = info.get("url") or ""
                if iu:
                    cand = iu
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
        found += re.findall(
            r"https?://(?:sns-img-[\w-]+|ci|ci-bd|natalie|ci\.xiaohongshu)\.[\w.-]+/[^\s\"'<>\\]+",
            html)
        found += re.findall(r"https?://[\w.-]*xhscdn\.com/[^\s\"'<>\\]+", html)
    seen = []
    for u in found:
        n = normalize_url(u)
        if n not in seen:
            seen.append(n)
    return seen


def fetch_note_html(note_id):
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
        code, body, loc = fetch_no_follow(url, base_headers(referer=url))
        html = body.decode("utf-8", errors="replace")
        print("      code=%d bytes=%d INITSTATE=%s imageList=%s loc=%s"
              % (code, len(html),
                 "window.__INITIAL_STATE__" in html, "imageList" in html, loc))
        if "imageList" in html or "__INITIAL_STATE__" in html or "og:image" in html.lower():
            best = (url, html)
            if "imageList" in html:
                break
    return best


def extract_via_playwright(short_url, note_id_hint, all_html):
    """Headless browser fallback. Returns (note_id, title, [urls])."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        sys.stderr.write("   playwright NOT installed: %s\n" % e)
        return note_id_hint, "", []
    urls = []
    title = ""
    note_id = note_id_hint
    targets = [short_url]
    if note_id_hint:
        targets += [
            "https://www.xiaohongshu.com/explore/%s" % note_id_hint,
            "https://www.xiaohongshu.com/discovery/item/%s" % note_id_hint,
            "https://www.rednote.com/discovery/item/%s" % note_id_hint,
        ]
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            user_agent=UA, locale="zh-CN",
            extra_http_headers={"Accept-Language": "zh-CN,zh;q=0.9"},
            viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        for tgt in targets:
            print("   playwright goto: %s" % tgt)
            try:
                page.goto(tgt, wait_until="domcontentloaded", timeout=60000)
            except Exception as e:
                sys.stderr.write("   goto err: %s\n" % e)
                continue
            try:
                page.wait_for_load_state("networkidle", timeout=20000)
            except Exception:
                pass
            final_url = page.url
            print("      final url: %s" % final_url)
            nid = extract_note_id([final_url], [(final_url, "")])
            if nid:
                note_id = nid
            # __INITIAL_STATE__ via JSON.stringify (safe: undefined dropped)
            st_json = None
            try:
                st_json = page.evaluate(
                    "() => { try { return JSON.stringify(window.__INITIAL_STATE__); }"
                    " catch(e){ return null; } }")
            except Exception as e:
                sys.stderr.write("   eval INITSTATE err: %s\n" % e)
            if st_json:
                try:
                    st = json.loads(st_json)
                    nid, ttl, imgs = images_from_state(st, note_id)
                    if nid:
                        note_id = nid
                    if ttl:
                        title = ttl
                    if imgs:
                        urls = imgs
                        print("      playwright __INITIAL_STATE__ images: %d"
                              % len(imgs))
                except Exception as e:
                    sys.stderr.write("   state parse err: %s\n" % e)
            if not urls:
                # scrape rendered <img> srcs + srcsets
                try:
                    srcs = page.evaluate(
                        "() => { const s=[]; "
                        "document.querySelectorAll('img').forEach(i=>{ "
                        "if(i.src)s.push(i.src); "
                        "if(i.srcset)i.srcset.split(',').forEach(p=>s.push(p.trim().split(' ')[0])); "
                        "}); return s; }")
                    cand = [normalize_url(s) for s in srcs
                            if ("xhscdn" in s or "xiaohongshu" in s)
                            and ("imageView" in s or "/image/" in s
                                 or s.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))]
                    # keep originals only (strip resize query already done)
                    cand = list(dict.fromkeys(cand))
                    if cand:
                        urls = cand
                        print("      playwright <img> images: %d" % len(cand))
                except Exception as e:
                    sys.stderr.write("   img scrape err: %s\n" % e)
            if not urls:
                try:
                    og = page.evaluate(
                        "() => { const m=document.querySelector('meta[property=\"og:image\"]');"
                        " return m?m.content:null; }")
                    if og:
                        urls = [normalize_url(og)]
                        print("      playwright og:image: %s" % og)
                except Exception:
                    pass
            if urls:
                break
        # also dump rendered HTML head into all_html for the regex fallback
        try:
            all_html.append(page.content())
        except Exception:
            pass
        browser.close()
    return note_id, title, urls


def main():
    share_url = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("XHS_URL", "")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "xhs-original-images"
    if not share_url:
        sys.stderr.write("usage: fetch_xhs_original.py <share_url> [out_dir]\n")
        return 2
    os.makedirs(out_dir, exist_ok=True)

    print("== L1: resolve share link: %s" % share_url)
    chain, bodies = resolve_chain(share_url)
    print("   chain (%d hops):" % len(chain))
    for c in chain:
        print("     - %s" % c)

    print("== L1b: extract noteId")
    note_id = extract_note_id(chain, bodies)
    print("   note_id = %s" % note_id)

    all_html = [h for _, h in bodies]
    urls = []
    title = ""

    # L1c: __INITIAL_STATE__ from any chain body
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
                print("   L1c images from chain __INITIAL_STATE__: %d" % len(imgs))
                break

    # L2: note page by noteId
    if not urls and note_id:
        print("== L2: fetch note page by noteId")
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
                    print("   L2 images from note page __INITIAL_STATE__: %d" % len(imgs))
            if not urls:
                og = og_image(nhtml)
                if og:
                    urls = [og]
                    print("   L3 og:image: %s" % og)

    # L4: Playwright fallback
    if not urls:
        print("== L4: Playwright headless fallback")
        try:
            nid, ttl, imgs = extract_via_playwright(share_url, note_id, all_html)
            if nid:
                note_id = nid
            if ttl:
                title = ttl
            if imgs:
                urls = imgs
                print("   L4 playwright images: %d" % len(imgs))
        except Exception as e:
            sys.stderr.write("   playwright fallback crashed: %s\n" % e)

    # L5: regex scan everything
    if not urls:
        print("== L5: regex fallback across all collected HTML")
        urls = regex_images(*all_html)
        print("   L5 regex images: %d" % len(urls))

    urls = list(dict.fromkeys(urls))
    print("   TOTAL images found: %d" % len(urls))

    if not urls:
        sys.stderr.write("ERROR: no images extracted.\n")
        for url, html in bodies[:4]:
            sys.stderr.write("---- body @ %s (first 1500) ----\n" % url)
            sys.stderr.write(html[:1500] + "\n")
        with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump({
                "share_url": share_url, "chain": chain, "note_id": note_id,
                "title": title, "image_count": 0, "images": [],
                "bodies_preview": [{"url": u, "head": h[:3000]} for u, h in bodies[:6]],
            }, f, ensure_ascii=False, indent=2)
        return 3

    print("== download originals")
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
            if (dcode and dcode >= 400) or not dbody:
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
        "share_url": share_url, "chain": chain, "note_id": note_id,
        "title": title, "image_count": len(saved), "images": saved,
    }
    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("== done: %d images saved to %s" % (len(saved), out_dir))
    print("   title: %s" % title)
    return 0 if saved else 4


if __name__ == "__main__":
    sys.exit(main())
