#!/usr/bin/env python3
# fetch_xhs_first_image.py
#
# Fetches ONLY THE FIRST IMAGE of a Xiaohongshu (小红书 / RED) note, given a
# share link (https://xhslink.cn/o/... or a full note URL).
#
# Method (the verified "public note page + public CDN" craft-anything branch
# method, as used for the Floral Reverie / 花影少女集 replication):
#   L1. Walk the short-link redirect chain to get note_id + xsec_token.
#   L2. Fetch the PUBLIC note page (rednote.com / xiaohongshu.com) with
#       several URL forms x several UAs and parse window.__INITIAL_STATE__
#       for the ordered note imageList.
#   L3. Playwright fallback: load the note in Chromium, intercept the
#       /api/sns/web/v1/feed response (authoritative ordered imageList),
#       then fall back to carousel <img> DOM order.
#   L4. Take urls[0] ONLY (never other images of the note). Build original-
#       byte variants by stripping the CDN display suffix and by trying the
#       sns-img-bd.xhscdn.com/notes_pre_post/{id} form.
#   L5. Download until a candidate passes validation (real image magic,
#       >= 80 KB, shortest side >= 700 px). Save exactly ONE file.
#
# Always writes manifest.json with full diagnostics.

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
UA_MOBILE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
             "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
             "Mobile/15E148 Safari/604.1")
GOOGLEBOT = ("Mozilla/5.0 (compatible; Googlebot/2.1; "
             "+http://www.google.com/bot.html)")
GOOGLEBOT_SMARTPHONE = (
    "Mozilla/5.0 (Linux; Android 6.0.1; Nexus 5X Build/MMB29P) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/W.X.Y.Z Mobile Safari/537.36 "
    "(compatible; Googlebot/2.1; +http://www.google.com/bot.html)")

CRAWLER_UAS = [
    ("chrome", UA),
    ("chrome-mobile", UA_MOBILE),
    ("googlebot", GOOGLEBOT),
    ("googlebot-smartphone", GOOGLEBOT_SMARTPHONE),
]

# hosts that serve real note images
IMG_HOSTS = ("sns-img-", "sns-web", "ci-bd.xhscdn", "natalie.xhscdn",
             "ci.xiaohongshu", "sns-webpic")
STATIC_BAD = ("fe-static.xhscdn.com", "fe-platform", ".js", ".css", ".html",
              ".woff", ".svg", "formula-static", "runtime", "vendor", "main.",
              "allstyle", "avatar")

MIN_BYTES = 80 * 1024
MIN_SIDE = 700


def rnd(n):
    return "".join(random.choices("0123456789abcdef", k=n))


def base_headers(referer="https://www.rednote.com/"):
    return {
        "User-Agent": UA,
        "Accept": ("text/html,application/xhtml+xml,application/xml;q=0.9,"
                   "image/avif,image/webp,*/*;q=0.8"),
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "identity",
        "Referer": referer,
        "Cookie": "webId=%s; gid=%s" % (rnd(32), rnd(28)),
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


def is_real_image_url(u):
    low = u.lower()
    if any(b in low for b in STATIC_BAD):
        return False
    if any(h in u for h in IMG_HOSTS):
        return True
    return low.endswith((".jpg", ".jpeg", ".png", ".webp", ".gif"))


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


def _img_obj_to_url(img):
    if not isinstance(img, dict):
        return ""
    cand = (img.get("urlDefault") or img.get("url")
            or img.get("original") or img.get("urlPre") or "")
    if not cand and isinstance(img.get("infoList"), list):
        for info in img["infoList"]:
            if isinstance(info, dict) and info.get("url"):
                cand = info["url"]
                break
    return cand


def deep_find_image_lists(obj, acc, path=""):
    """Collect imageList-like arrays in document order (path-tagged)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("imageList", "images", "imgList", "image_list") and isinstance(v, list):
                urls = []
                for img in v:
                    c = _img_obj_to_url(img)
                    if c:
                        urls.append(normalize_url(c))
                    elif isinstance(img, str) and is_real_image_url(img):
                        urls.append(normalize_url(img))
                if urls:
                    acc.append((path + "/" + k, urls))
            deep_find_image_lists(v, acc, path + "/" + str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            deep_find_image_lists(v, acc, path + "[%d]" % i)


def images_from_state(state, note_id):
    """Prefer the note's own imageList (matches note_id), else deepest list."""
    found = []
    deep_find_image_lists(state, found)
    if not found:
        return None, []
    # 1) lists whose path references this note id
    for path, urls in found:
        if note_id and note_id in path:
            return path, urls
    # 2) noteDetailMap / note paths
    for path, urls in found:
        if "noteDetail" in path or "note" in path.lower():
            return path, urls
    # 3) longest list last resort
    path, urls = max(found, key=lambda x: len(x[1]))
    return path, urls


def og_image(html):
    m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)',
                  html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
                      html, re.I)
    return normalize_url(m.group(1)) if m else None


def note_page_urls(note_id, xsec_token, xsec_source):
    xs = xsec_source or "app_share"
    tok = urllib.parse.quote(xsec_token or "", safe="")
    out = []
    if xsec_token:
        for base in ("https://www.rednote.com/discovery/item/%s",
                     "https://www.rednote.com/explore/%s",
                     "https://www.xiaohongshu.com/discovery/item/%s",
                     "https://www.xiaohongshu.com/explore/%s",
                     "https://www.xiaohongshu.com/item/%s"):
            out.append((base % note_id) + "?xsec_source=%s&xsec_token=%s" % (xs, tok))
    out.append("https://www.rednote.com/discovery/item/" + note_id)
    out.append("https://www.xiaohongshu.com/explore/" + note_id)
    return out


def fetch_note_html(note_id, xsec_token, xsec_source, attempts, out_dir):
    best = None
    best_score = -1
    for url in note_page_urls(note_id, xsec_token, xsec_source):
        for ua_name, ua in CRAWLER_UAS:
            h = base_headers("https://www.xiaohongshu.com/")
            h["User-Agent"] = ua
            if ua_name.startswith("googlebot"):
                h["Accept"] = "text/html,application/xhtml+xml"
            code, body, loc = fetch_no_follow(url, h, timeout=40)
            html = body.decode("utf-8", errors="replace")
            has_state = "__INITIAL_STATE__" in html or "_SSR_DATA" in html
            has_note = bool(re.search(r"noteDetailMap|imageList|image_list", html))
            attempts.append({"url": url[:200], "ua": ua_name, "code": code,
                             "bytes": len(body), "redirect": (loc or "")[:160],
                             "has_state": has_state, "has_note": has_note,
                             "head": html[:600]})
            print("   GET %s [%s] -> %d (%d bytes, state=%s note=%s)"
                  % (url[:90], ua_name, code, len(body), has_state, has_note))
            score = (2 if code == 200 else 0) + (3 if has_note else 0) + (1 if has_state else 0)
            if score > best_score and code == 200:
                best_score = score
                best = (url, html)
            if has_note:
                try:
                    with open(os.path.join(out_dir, "debug_note_%s_%s.html"
                                           % (ua_name, abs(hash(url)) % 10000)),
                              "w", encoding="utf-8") as f:
                        f.write(html)
                except Exception:
                    pass
            if score >= 5:
                return best
    return best


def extract_via_playwright(share_url, note_id, xsec_token, xsec_source):
    """Returns (title, ordered_urls, diag)."""
    diag = {"feed": [], "img_responses": [], "dom_imgs": [], "errors": []}
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        diag["errors"].append("playwright not installed: %s" % e)
        return "", [], diag

    urls = []
    title = ""
    targets = []
    if xsec_token:
        xs = xsec_source or "app_share"
        tok = urllib.parse.quote(xsec_token, safe="")
        for host in ("www.rednote.com", "www.xiaohongshu.com"):
            for route in ("discovery/item/%s", "explore/%s"):
                targets.append("https://%s/%s?xsec_source=%s&xsec_token=%s"
                               % (host, route % note_id, xs, tok))
    targets.append(share_url)

    def parse_feed_json(text):
        """Pull ordered image urls out of a /feed API response body."""
        found = []
        try:
            obj = json.loads(text)
        except Exception:
            return found

        def walk(o):
            if isinstance(o, dict):
                il = o.get("imageList") or o.get("image_list")
                if isinstance(il, list) and il:
                    local = []
                    for img in il:
                        c = _img_obj_to_url(img)
                        if c:
                            local.append(normalize_url(c))
                    if local:
                        found.append(local)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)

        walk(obj)
        return found

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage",
                  "--disable-blink-features=AutomationControlled"])
        ctx = browser.new_context(user_agent=UA, locale="zh-CN",
                                  viewport={"width": 1440, "height": 900},
                                  extra_http_headers={"Accept-Language": "zh-CN,z;q=0.9"})
        try:
            ctx.add_cookies([
                {"name": "webId", "value": rnd(32), "domain": ".xiaohongshu.com",
                 "path": "/"},
                {"name": "gid", "value": rnd(28), "domain": ".xiaohongshu.com",
                 "path": "/"},
            ])
        except Exception:
            pass
        page = ctx.new_page()
        feed_lists = []

        def _is_api(url):
            return ("edith.xiaohongshu.com" in url or "/api/sns/" in url
                    or "edith.rednote.com" in url)

        def _patch_api(route, request):
            try:
                h = dict(request.headers)
                h["user-agent"] = UA
                h.pop("from", None)
                h["accept"] = "application/json, text/plain, */*"
                route.continue_(headers=h)
            except Exception:
                route.continue_()

        try:
            page.route(_is_api, _patch_api)
        except Exception as e:
            diag["errors"].append("route setup: %s" % e)

        img_responses = []

        def on_response(resp):
            try:
                ru = resp.url
                if ("/feed" in ru or "edith" in ru) and "json" in (
                        resp.headers.get("content-type") or ""):
                    try:
                        body = resp.text()
                    except Exception:
                        body = ""
                    if body:
                        diag["feed"].append({"url": ru[:200],
                                             "status": resp.status,
                                             "len": len(body)})
                        lists = parse_feed_json(body)
                        for L in lists:
                            if L not in feed_lists:
                                feed_lists.append(L)
                if is_real_image_url(ru) and ru not in img_responses:
                    img_responses.append(ru)
            except Exception:
                pass

        page.on("response", on_response)

        for tgt in targets:
            print("   pw goto %s" % tgt[:110])
            try:
                page.goto(tgt, wait_until="domcontentloaded", timeout=60000)
            except Exception as e:
                diag["errors"].append("goto %s: %s" % (tgt[:80], e))
                continue
            try:
                page.wait_for_load_state("networkidle", timeout=20000)
            except Exception:
                pass
            # give aegis + client JS time to fire the note feed API
            for _ in range(8):
                page.wait_for_timeout(2500)
                if feed_lists:
                    break
            if not feed_lists:
                # SPA client-nav to the note route (no server round-trip)
                if xsec_token:
                    xs = xsec_source or "app_share"
                    tok = urllib.parse.quote(xsec_token, safe="")
                    for host_path in ("/discovery/item/%s", "/explore/%s"):
                        path = host_path % note_id
                        path += "?xsec_source=%s&xsec_token=%s" % (xs, tok)
                        print("      pw client-nav %s" % path[:90])
                        try:
                            page.evaluate(
                                "(p) => { window.history.pushState({}, '', p); "
                                "window.dispatchEvent(new PopStateEvent('popstate')); }",
                                path)
                        except Exception:
                            pass
                        for _w in range(6):
                            page.wait_for_timeout(2500)
                            if feed_lists:
                                break
                        if feed_lists:
                            break
            if feed_lists:
                break
            # DOM carousel imgs (ordered, deduped, filtered)
            try:
                srcs = page.evaluate(
                    "() => { const s = []; document.querySelectorAll('img')"
                    ".forEach(i => { const v = i.currentSrc || i.src; "
                    "if (v) s.push(v); }); return s; }")
                cand = []
                for s in srcs:
                    s = s.split("?")[0]
                    if is_real_image_url(s) and s not in cand:
                        cand.append(s)
                if cand:
                    diag["dom_imgs"] = cand
                    print("      pw DOM imgs: %d" % len(cand))
                    if not urls:
                        urls = cand
            except Exception as e:
                diag["errors"].append("dom scan: %s" % e)
            try:
                t = page.title()
                if t:
                    title = t
            except Exception:
                pass

        diag["img_responses"] = img_responses[:30]
        if feed_lists:
            # the FIRST ordered list from the feed API is the note's own
            urls = feed_lists[0]
            print("   pw feed imageList: %d urls" % len(urls))
        try:
            browser.close()
        except Exception:
            pass
    return title, urls, diag


def variant_urls(first_url):
    """Original-byte variants of the FIRST image URL."""
    out = []
    u = first_url
    # 1) strip CDN display suffix after '!' and any query string
    base = u.split("!")[0].split("?")[0]
    out.append(base)
    # 2) sns-img-bd notes_pre_post form (Floral Reverie pattern)
    m = re.search(r"/([0-9a-z]{20,})$", base, re.I)
    if m:
        image_id = m.group(1)
        out.append("https://sns-img-bd.xhscdn.com/notes_pre_post/" + image_id)
        out.append("https://sns-webpic-qc.xhscdn.com/notes_pre_post/" + image_id)
    # 3) keep original URL as-is (display version) — last resort
    out.append(u)
    seen = set()
    deduped = []
    for v in out:
        if v and v not in seen:
            seen.add(v)
            deduped.append(v)
    return deduped


def sniff_image(data):
    """Return (fmt, width, height) or (None, 0, 0)."""
    try:
        from PIL import Image
        import io
        im = Image.open(io.BytesIO(data))
        return im.format, im.size[0], im.size[1]
    except Exception:
        pass
    # lightweight fallbacks
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 24:
        w = int.from_bytes(data[16:20], "big")
        h = int.from_bytes(data[20:24], "big")
        return "PNG", w, h
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                break
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h = int.from_bytes(data[i + 5:i + 7], "big")
                w = int.from_bytes(data[i + 7:i + 9], "big")
                return "JPEG", w, h
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seglen = int.from_bytes(data[i + 2:i + 4], "big")
            i += 2 + seglen
        return "JPEG", 0, 0
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "WEBP", 0, 0
    if data[:3] == b"GIF":
        return "GIF", 0, 0
    return None, 0, 0


def download(url, referer="https://www.rednote.com/"):
    h = base_headers(referer)
    h["Accept"] = "image/avif,image/webp,image/*,*/*;q=0.8"
    h["Sec-Fetch-Dest"] = "image"
    h["Sec-Fetch-Mode"] = "no-cors"
    h["Sec-Fetch-Site"] = "cross-site"
    code, body, _ = fetch_no_follow(url, h, timeout=60)
    if (code and code >= 400) or not body:
        h2 = base_headers("https://www.xiaohongshu.com/")
        h2["User-Agent"] = GOOGLEBOT_SMARTPHONE
        code, body, _ = fetch_no_follow(url, h2, timeout=60)
    return code, body


def main():
    share_url = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("XHS_URL", "")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "xhs-original-images"
    if not share_url:
        sys.stderr.write("usage: fetch_xhs_first_image.py <share_url> [out_dir]\n")
        return 2
    os.makedirs(out_dir, exist_ok=True)
    for fn in os.listdir(out_dir):
        try:
            os.remove(os.path.join(out_dir, fn))
        except Exception:
            pass

    attempts = []
    pw_diag = {}
    title = ""
    used_layer = "none"
    urls = []
    first_url = ""

    print("== L1: resolve share link: %s" % share_url)
    chain, bodies = resolve_chain(share_url)
    for c in chain:
        print("   - %s" % c[:160])
    note_id = extract_note_id(chain, bodies)
    xsec_token = extract_query_param(chain, bodies, "xsec_token")
    xsec_source = extract_query_param(chain, bodies, "xsec_source")
    print("== L1b: note_id=%s xsec_source=%s" % (note_id, xsec_source))

    all_html = [h for _, h in bodies]

    if not urls and note_id:
        print("== L2: fetch public note page (multi-UA)")
        best = fetch_note_html(note_id, xsec_token, xsec_source, attempts, out_dir)
        if best:
            nurl, nhtml = best
            all_html.append(nhtml)
            st = parse_initial_state(nhtml)
            if st:
                path, imgs = images_from_state(st, note_id)
                imgs = [u for u in imgs if is_real_image_url(u)]
                if imgs:
                    urls = imgs
                    used_layer = "L2-state:%s" % path
                    print("   L2 imageList (%s): %d urls" % (path, len(urls)))
            if not urls:
                # regex: ordered occurrences of real image urls in the HTML
                reg = []
                for m in re.finditer(r"https?:\\?/\\?/[A-Za-z0-9._-]*"
                                     r"(?:xhscdn|rednotecdn|xiaohongshu)[^\"'<>\\s]+",
                                     nhtml):
                    u = normalize_url(m.group(0))
                    if is_real_image_url(u) and u not in reg:
                        reg.append(u)
                if reg:
                    urls = reg
                    used_layer = "L2-regex"
                    print("   L2 regex images: %d" % len(urls))
            if not urls:
                og = og_image(nhtml)
                if og and is_real_image_url(og):
                    urls = [og]
                    used_layer = "L3-og"
                    print("   L3 og:image: %s" % og)

    if not urls:
        print("== L4: Playwright fallback (feed API intercept)")
        try:
            pw_title, pw_urls, pw_diag = extract_via_playwright(
                share_url, note_id, xsec_token, xsec_source)
            if pw_title:
                title = pw_title
            if pw_urls:
                urls = pw_urls
                used_layer = "L4-playwright"
                print("   L4 playwright images: %d" % len(urls))
        except Exception as e:
            sys.stderr.write("   playwright crashed: %s\n" % e)
            pw_diag = {"errors": [str(e)]}

    if not urls:
        print("== L5: og:image from chain bodies")
        for html in reversed(all_html):
            og = og_image(html)
            if og and is_real_image_url(og):
                urls = [og]
                used_layer = "L5-og"
                break

    urls = list(dict.fromkeys(urls))
    if urls:
        first_url = urls[0]
    print("== total found: %d (via %s); FIRST = %s"
          % (len(urls), used_layer, (first_url or "NONE")[:140]))

    def write_manifest(saved, exit_code, note=None):
        with open(os.path.join(out_dir, "manifest.json"), "w",
                  encoding="utf-8") as f:
            json.dump({
                "share_url": share_url,
                "method": "public note page + public CDN (craft-anything branch method)",
                "scope": "first image only (post has %d discovered)" % len(urls),
                "chain": chain,
                "note_id": note_id,
                "xsec_token": xsec_token,
                "xsec_source": xsec_source,
                "title": title,
                "used_layer": used_layer,
                "first_url": first_url,
                "all_urls": urls,
                "images": saved,
                "exit_code": exit_code,
                "fetch_attempts": attempts,
                "playwright_diag": pw_diag,
                "note": note or "",
            }, f, ensure_ascii=False, indent=2)

    if not first_url:
        sys.stderr.write("ERROR: no image extracted.\n")
        write_manifest([], 3, note="no images found")
        return 3

    print("== download FIRST image only")
    saved = []
    last_err = ""
    for v in variant_urls(first_url):
        print("   try %s" % v)
        try:
            dcode, dbody = download(v)
        except Exception as e:
            last_err = str(e)
            print("   fail: %s" % e)
            continue
        fmt, w, h = sniff_image(dbody) if dbody else (None, 0, 0)
        ok = (dcode == 200 and fmt and len(dbody) >= MIN_BYTES
              and min(w, h) >= MIN_SIDE)
        print("   -> http=%s fmt=%s %dx%d bytes=%d ok=%s"
              % (dcode, fmt, w, h, len(dbody), ok))
        if ok:
            ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp",
                   "GIF": ".gif"}.get(fmt, ".img")
            fname = "原片_01_%dx%d%s" % (w, h, ext)
            fpath = os.path.join(out_dir, fname)
            with open(fpath, "wb") as f:
                f.write(dbody)
            saved.append({"index": 1, "file": fname, "bytes": len(dbody),
                          "http": dcode, "format": fmt, "width": w,
                          "height": h, "source_url": v,
                          "discovered_first_url": first_url})
            write_manifest(saved, 0)
            print("== done: saved %s (%d bytes, %dx%d) via %s"
                  % (fname, len(dbody), w, h, used_layer))
            return 0
        last_err = "http=%s fmt=%s size=%d dims=%dx%d" % (dcode, fmt,
                                                          len(dbody), w, h)

    write_manifest([], 4, note="all variants failed: " + last_err)
    sys.stderr.write("ERROR: download/validation failed: %s\n" % last_err)
    return 4


if __name__ == "__main__":
    sys.exit(main())
