#!/usr/bin/env python3
# fetch_xhs_original.py
#
# Fetches the ORIGINAL images from a Xiaohongshu (小红书 / RED) note, given a
# share link (short link like https://xhslink.cn/o/xxxxx or a full note URL).
#
# Why this is non-trivial: from a US GitHub Actions runner, www.xiaohongshu.com
# 302-redirects note pages to www.rednote.com -> /login (geo + login wall).
# The short link carries an xsec_token that authorises viewing, and XHS exposes
# a search-crawler SSR path (note pages are Google-indexed and the page sets
# window.__XHS_SEARCH_CRAWLER_FLAG__). So the working route is:
#
#   L1. Walk the short link's redirects one hop at a time; capture noteId +
#       xsec_token + xsec_source from the chain (they survive onto the
#       rednote.com login URL too).
#   L2. Fetch the note page on www.xiaohongshu.com (discovery/item/<id> and
#       explore/<id>) WITH the xsec_token, using search-crawler User-Agents
#       (Googlebot / Bingbot) as well as a desktop Chrome UA. The crawler SSR
#       embeds window.__INITIAL_STATE__ -> note.noteDetailMap[id].note.imageList.
#   L3. og:image meta from any fetched page.
#   L4. Playwright headless Chromium (same crawler UAs) as a browser fallback.
#   L5. Regex scan of all collected HTML for xhscdn.com image URLs.
# Then strip the CDN resize query (?imageView2/...) to fetch ORIGINAL bytes.
# A diagnostic manifest.json (chain, noteId, token, every fetch attempt) is
# ALWAYS written and committed so the run is never a black box.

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

CRAWLER_UAS = [
    ("googlebot", "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"),
    ("googlebot-smartphone", "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/W.X.Y.Z Mobile Safari/537.36 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"),
    ("bingbot", "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)"),
    ("chrome", UA),
]


def base_headers(referer="https://www.xiaohongshu.com/"):
    def rnd(n):
        return "".join(random.choices("0123456789abcdef", k=n))
    return {
        "User-Agent": UA,
        "Accept": ("text/html,application/xhtml+xml,application/xml;q=0.9,"
                   "image/avif,image/webp,*/*;q=0.8"),
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "identity",
        "Referer": referer,
        "Cookie": "webId=%s; gid=%s" % (rnd(32), rnd(28)),
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Upgrade-Insecure-Requests": "1",
    }


def headers_for(ua_name, ua, referer):
    h = base_headers(referer)
    h["User-Agent"] = ua
    if "bot" in ua.lower():
        for k in ("Sec-Fetch-Dest", "Sec-Fetch-Mode", "Sec-Fetch-Site",
                  "Upgrade-Insecure-Requests", "Cookie"):
            h.pop(k, None)
        h["Accept"] = "text/html,application/xhtml+xml,*/*;q=0.8"
        h["Accept-Language"] = "*"
        h["From"] = ("googlebot@google.com" if "google" in ua.lower()
                     else "bingbot@microsoft.com")
    return h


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
    for pat in (r"location(?:\.href)?\s*=\s*['\"]([^'\"]+)['\"]",
                r"location\.replace\(\s*['\"]([^'\"]+)['\"]\s*\)",
                r"window\.location\s*=\s*['\"]([^'\"]+)['\"]",
                r"<meta[^>]+http-equiv=['\"]?refresh['\"]?[^>]+content=['\"]?\d+;\s*url=([^'\">]+)"):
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
]


def extract_note_id(chain, bodies):
    haystack = "\n".join(chain) + "\n"
    for _, html in bodies:
        haystack += html + "\n"
    for pat in NOTE_ID_PATTERNS:
        m = re.search(pat, haystack, re.I)
        if m and m.group(1).lower() not in ("explore", "item", "discovery"):
            return m.group(1)
    return None


def extract_query_param(chain, bodies, key):
    haystack = "\n".join(chain) + "\n"
    for _, html in bodies:
        haystack += html + "\n"
    m = re.search(key + r"=([A-Za-z0-9%._~+=-]+)", haystack)
    return urllib.parse.unquote(m.group(1)) if m else None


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
    out = []
    for img in note.get("imageList") or []:
        cand = (img.get("urlDefault") or img.get("url")
                or img.get("original") or img.get("urlPre") or "")
        if not cand and img.get("infoList"):
            for info in img["infoList"]:
                if info.get("url"):
                    cand = info["url"]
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


def fetch_note_html(note_id, xsec_token, xsec_source, attempts):
    """Try note page with multiple URL forms x crawler/desktop UAs.
    Records every attempt in `attempts`. Returns (url, html) best or None."""
    candidates = []
    if xsec_token:
        xs = xsec_source or "pc_note"
        for path in ("discovery/item/%s", "explore/%s", "item/%s"):
            candidates.append("https://www.xiaohongshu.com/" + path % note_id
                              + "?xsec_source=%s&xsec_token=%s" % (xs, xsec_token))
    else:
        for path in ("explore/%s", "discovery/item/%s"):
            candidates.append("https://www.xiaohongshu.com/" + path % note_id)
    best = None
    for url in candidates:
        for name, ua in CRAWLER_UAS:
            hh = headers_for(name, ua, url)
            code, body, loc = fetch_no_follow(url, hh)
            html = body.decode("utf-8", errors="replace")
            rec = {"url": url, "ua": name, "code": code, "bytes": len(html),
                   "redirect": loc,
                   "has_state": "window.__INITIAL_STATE__" in html,
                   "has_imageList": "imageList" in html,
                   "has_og_image": "og:image" in html.lower(),
                   "head": html[:1200]}
            attempts.append(rec)
            print("   try %-28s [%s] code=%d bytes=%d state=%s imageList=%s og=%s loc=%s"
                  % (url.split("/", 3)[-1][:28], name, code, len(html),
                     rec["has_state"], rec["has_imageList"], rec["has_og_image"],
                     (loc or "")[:60]))
            if rec["has_imageList"] or rec["has_state"]:
                best = (url, html)
                if rec["has_imageList"]:
                    return best
    return best


def extract_via_playwright(short_url, note_id, xsec_token, xsec_source, all_html):
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        sys.stderr.write("   playwright NOT installed: %s\n" % e)
        return note_id, "", []
    urls = []
    title = ""
    targets = []
    if xsec_token:
        xs = xsec_source or "pc_note"
        targets.append("https://www.xiaohongshu.com/discovery/item/%s?xsec_source=%s&xsec_token=%s"
                       % (note_id, xs, xsec_token))
        targets.append("https://www.xiaohongshu.com/explore/%s?xsec_source=%s&xsec_token=%s"
                       % (note_id, xs, xsec_token))
    targets.append(short_url)
    gbot_ua = CRAWLER_UAS[0][1]
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        for ua_name, ua in [("googlebot", gbot_ua), ("chrome", UA)]:
            ctx = browser.new_context(user_agent=ua, locale="zh-CN",
                                      viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            for tgt in targets:
                print("   pw[%s] goto %s" % (ua_name, tgt[:80]))
                try:
                    page.goto(tgt, wait_until="domcontentloaded", timeout=60000)
                    try:
                        page.wait_for_load_state("networkidle", timeout=15000)
                    except Exception:
                        pass
                except Exception as e:
                    sys.stderr.write("   pw goto err: %s\n" % e)
                    continue
                print("      pw final url: %s" % page.url[:90])
                try:
                    st_json = page.evaluate(
                        "() => { try { return JSON.stringify(window.__INITIAL_STATE__); }"
                        " catch(e){ return null; } }")
                except Exception:
                    st_json = None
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
                            print("      pw __INITIAL_STATE__ images: %d" % len(imgs))
                    except Exception as e:
                        sys.stderr.write("   pw state parse err: %s\n" % e)
                if not urls:
                    try:
                        srcs = page.evaluate(
                            "() => { const s=[]; document.querySelectorAll('img').forEach(i=>{ "
                            "if(i.src)s.push(i.src); "
                            "if(i.srcset)i.srcset.split(',').forEach(p=>s.push(p.trim().split(' ')[0])); }); return s; }")
                        cand = [normalize_url(s) for s in srcs
                                if ("xhscdn" in s or "xiaohongshu" in s)]
                        cand = list(dict.fromkeys(cand))
                        if cand:
                            urls = cand
                            print("      pw <img> images: %d" % len(cand))
                    except Exception:
                        pass
                if not urls:
                    try:
                        og = page.evaluate(
                            "() => { const m=document.querySelector('meta[property=\"og:image\"]');"
                            " return m?m.content:null; }")
                        if og:
                            urls = [normalize_url(og)]
                            print("      pw og:image: %s" % og)
                    except Exception:
                        pass
                if urls:
                    break
            try:
                all_html.append(page.content())
            except Exception:
                pass
            ctx.close()
            if urls:
                break
        browser.close()
    return note_id, title, urls


def main():
    share_url = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("XHS_URL", "")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "xhs-original-images"
    if not share_url:
        sys.stderr.write("usage: fetch_xhs_original.py <share_url> [out_dir]\n")
        return 2
    os.makedirs(out_dir, exist_ok=True)

    attempts = []

    print("== L1: resolve share link: %s" % share_url)
    chain, bodies = resolve_chain(share_url)
    print("   chain (%d hops):" % len(chain))
    for c in chain:
        print("     - %s" % c[:160])

    note_id = extract_note_id(chain, bodies)
    xsec_token = extract_query_param(chain, bodies, "xsec_token")
    xsec_source = extract_query_param(chain, bodies, "xsec_source")
    print("== L1b: note_id=%s xsec_token=%s xsec_source=%s"
          % (note_id, xsec_token, xsec_source))

    all_html = [h for _, h in bodies]
    urls = []
    title = ""

    # L1c: __INITIAL_STATE__ already in a chain body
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
                print("   L1c images from chain state: %d" % len(imgs))
                break

    # L2: note page with crawler UAs + xsec_token
    if not urls and note_id:
        print("== L2: fetch note page (crawler + desktop UAs, xsec_token)")
        best = fetch_note_html(note_id, xsec_token, xsec_source, attempts)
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
                    print("   L2 images from note state: %d" % len(imgs))
            if not urls:
                og = og_image(nhtml)
                if og:
                    urls = [og]
                    print("   L3 og:image: %s" % og)

    # L4: Playwright
    if not urls and note_id:
        print("== L4: Playwright fallback")
        try:
            nid, ttl, imgs = extract_via_playwright(
                share_url, note_id, xsec_token, xsec_source, all_html)
            if nid:
                note_id = nid
            if ttl:
                title = ttl
            if imgs:
                urls = imgs
                print("   L4 playwright images: %d" % len(imgs))
        except Exception as e:
            sys.stderr.write("   playwright crashed: %s\n" % e)

    # L5: regex
    if not urls:
        print("== L5: regex fallback")
        urls = regex_images(*all_html)
        print("   L5 regex images: %d" % len(urls))

    urls = list(dict.fromkeys(urls))
    print("   TOTAL images found: %d" % len(urls))

    def write_manifest(image_count, images, exit_code):
        with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump({
                "share_url": share_url, "chain": chain,
                "note_id": note_id, "xsec_token": xsec_token,
                "xsec_source": xsec_source, "title": title,
                "image_count": image_count, "images": images,
                "exit_code": exit_code,
                "fetch_attempts": attempts,
                "bodies_preview": [{"url": u, "head": h[:1500]} for u, h in bodies[:6]],
            }, f, ensure_ascii=False, indent=2)

    if not urls:
        sys.stderr.write("ERROR: no images extracted.\n")
        for url, html in bodies[:3]:
            sys.stderr.write("---- body @ %s (first 1200) ----\n" % url)
            sys.stderr.write(html[:1200] + "\n")
        write_manifest(0, [], 3)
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
                u, headers_for("chrome", UA, "https://www.xiaohongshu.com/"))
            if (dcode and dcode >= 400) or not dbody:
                ih = headers_for("chrome", UA, "https://www.xiaohongshu.com/")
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

    code = 0 if saved else 4
    write_manifest(len(saved), saved, code)
    print("== done: %d images saved to %s" % (len(saved), out_dir))
    print("   title: %s" % title)
    return code


if __name__ == "__main__":
    sys.exit(main())
