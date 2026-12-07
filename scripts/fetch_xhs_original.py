#!/usr/bin/env python3
# fetch_xhs_original.py
#
# Fetches the ORIGINAL images from a Xiaohongshu (小红书 / RED) note, given a
# share link (short link like https://xhslink.cn/o/xxxxx or a full note URL).
#
# Route:
#   L1. Walk the short link's redirects one hop at a time; capture noteId +
#       xsec_token + xsec_source from the chain.
#   L2. Fetch the note page on www.xiaohongshu.com with multiple URL forms
#       (discovery/item, explore, item) x UAs (Googlebot desktop/smartphone,
#       Bingbot, Chrome). XHS serves a search-crawler SSR for some of these
#       that embeds window.__INITIAL_STATE__ -> note.noteDetailMap[id].note.
#       We deep-scan the whole state for any imageList and dump the full HTML
#       of every 200/state response for inspection.
#   L3. og:image meta.
#   L4. Playwright headless Chromium (crawler UAs) fallback.
#   L5. STRICT regex scan (real image hosts only, never .js/.css).
# Strip the CDN resize query (?imageView2/...) to fetch ORIGINAL bytes.
# A diagnostic manifest.json + debug HTML dumps are ALWAYS committed.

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

# hosts that serve real note images
IMG_HOSTS = ("sns-img-", "ci-bd.xhscdn", "natalie.xhscdn", "ci.xiaohongshu")
# static asset hosts / extensions to NEVER treat as images
STATIC_BAD = ("fe-static.xhscdn.com", "fe-platform", ".js", ".css", ".html",
              ".woff", ".svg", "formula-static", "runtime", "vendor", "main.",
              "allstyle")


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


def is_real_image_url(u):
    low = u.lower()
    if any(b in low for b in STATIC_BAD):
        return False
    # real XHS image hosts
    if any(h in u for h in IMG_HOSTS):
        return True
    # otherwise require an image extension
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
    return cand


def deep_find_images(obj, acc):
    """Recursively find any imageList-like list in the state."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("imageList", "images", "imgList", "image_list") and isinstance(v, list):
                for img in v:
                    c = _img_obj_to_url(img)
                    if c:
                        acc.append(normalize_url(c))
                    elif isinstance(img, str) and is_real_image_url(img):
                        acc.append(normalize_url(img))
            deep_find_images(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            deep_find_images(v, acc)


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
    out = []
    if note:
        title = note.get("title") or note.get("desc") or ""
        for img in note.get("imageList") or []:
            c = _img_obj_to_url(img)
            if c:
                out.append(normalize_url(c))
    # deep fallback: scan whole state for imageList anywhere
    if not out:
        deep_acc = []
        deep_find_images(state, deep_acc)
        out = deep_acc
    return note_id, title, out


def state_summary(state):
    if not state:
        return {}
    def keys(d):
        return list(d.keys())[:20] if isinstance(d, dict) else type(d).__name__
    summ = {"top": keys(state)}
    try:
        summ["note"] = keys(state.get("note"))
    except Exception:
        pass
    try:
        ndm = state["note"]["noteDetailMap"]
        summ["noteDetailMap_keys"] = list(ndm.keys())[:10]
        for k, v in list(ndm.items())[:1]:
            n = v.get("note", {})
            summ["note_keys"] = keys(n)
            summ["note_imageList_len"] = len(n.get("imageList") or [])
            summ["note_title"] = (n.get("title") or "")[:80]
    except Exception as e:
        summ["noteDetailMap_err"] = str(e)
    # deep image scan presence
    acc = []
    deep_find_images(state, acc)
    summ["deep_image_count"] = len(acc)
    return summ


def og_image(html):
    m = re.search(r"<meta[^>]+property=['\"]og:image['\"][^>]+content=['\"]([^'\"]+)['\"]",
                  html, re.I)
    if not m:
        m = re.search(r"<meta[^>]+content=['\"]([^'\"]+)['\"][^>]+property=['\"]og:image['\"]",
                      html, re.I)
    u = normalize_url(m.group(1)) if m else None
    return u if (u and is_real_image_url(u)) else None


def regex_images(*htmls):
    found = []
    for html in htmls:
        found += re.findall(
            r"https?://(?:sns-img-[\w-]+|ci|ci-bd|natalie|ci\.xiaohongshu)\.[\w.-]+/[^\s\"'<>\\?]+",
            html)
        found += re.findall(r"https?://[\w.-]*xhscdn\.com/[^\s\"'<>\\?]+", html)
    seen = []
    for u in found:
        n = normalize_url(u)
        if n not in seen and is_real_image_url(n):
            seen.append(n)
    return seen


def fetch_note_html(note_id, xsec_token, xsec_source, attempts, out_dir):
    candidates = []
    if xsec_token:
        xs = xsec_source or "app_share"
        for path in ("item/%s", "discovery/item/%s", "explore/%s"):
            candidates.append("https://www.xiaohongshu.com/" + path % note_id
                              + "?xsec_source=%s&xsec_token=%s" % (xs, xsec_token))
    else:
        for path in ("explore/%s", "discovery/item/%s"):
            candidates.append("https://www.xiaohongshu.com/" + path % note_id)
    best = None
    dbg_idx = 0
    for url in candidates:
        for name, ua in CRAWLER_UAS:
            hh = headers_for(name, ua, url)
            code, body, loc = fetch_no_follow(url, hh)
            html = body.decode("utf-8", errors="replace")
            has_state = "window.__INITIAL_STATE__" in html
            rec = {"url": url, "ua": name, "code": code, "bytes": len(html),
                   "redirect": loc, "has_state": has_state,
                   "state_summary": None, "head": html[:1500]}
            if has_state and code == 200:
                st = parse_initial_state(html)
                if st is not None:
                    rec["state_summary"] = state_summary(st)
                    dbg_idx += 1
                    dbg_path = os.path.join(out_dir, "debug_state_%d.html" % dbg_idx)
                    with open(dbg_path, "w", encoding="utf-8") as f:
                        f.write(html)
                    with open(dbg_path.replace(".html", ".json"), "w",
                              encoding="utf-8") as f:
                        json.dump(st, f, ensure_ascii=False, indent=1)
                    print("   DUMP %s (%s, %d bytes, state ok)"
                          % (dbg_path, name, len(html)))
            attempts.append(rec)
            print("   try %-30s [%s] code=%d bytes=%d state=%s loc=%s"
                  % (url.split("xiaohongshu.com/", 1)[-1][:30], name, code,
                     len(html), has_state, (loc or "")[:60]))
            if has_state:
                best = (url, html)
    return best


def _urls_from_feed_json(obj, acc):
    """edith feed response: data.items[*].note_card.image_list[*].info_list[*].url
    Be liberal: recursively find any 'url' near image-ish keys."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("image_list", "imageList", "images", "img_urls") and isinstance(v, list):
                _collect_img_urls(v, acc)
            else:
                _urls_from_feed_json(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            _urls_from_feed_json(v, acc)


def _collect_img_urls(lst, acc):
    for item in lst:
        if isinstance(item, dict):
            cand = ""
            for key in ("url_default", "urlDefault", "url", "original", "url_pre"):
                if item.get(key):
                    cand = item[key]
                    break
            if not cand and isinstance(item.get("info_list"), list):
                for info in item["info_list"]:
                    if isinstance(info, dict) and info.get("url"):
                        cand = info["url"]
                        break
            if not cand and isinstance(item.get("infoList"), list):
                for info in item["infoList"]:
                    if isinstance(info, dict) and info.get("url"):
                        cand = info["url"]
                        break
            if cand:
                acc.append(normalize_url(cand))
            # also descend
            _urls_from_feed_json(item, acc)


PW_DIAG = []


STEALTH_INIT = """
() => {
  Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
  Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3,4,5]});
  Object.defineProperty(navigator, 'languages', {get: () => ['zh-CN','zh','en']});
  window.chrome = window.chrome || {runtime:{}};
  Object.defineProperty(navigator, 'permissions', {get: () => ({query: () => Promise.resolve({state:'granted'})})});
  const origQuery = window.navigator.permissions && window.navigator.permissions.query;
  if (origQuery) window.navigator.permissions.query = (p) => p.name==='notifications'?Promise.resolve({state:'prompt'}):origQuery(p);
}
"""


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
        xs = xsec_source or "app_share"
        targets.append("https://www.xiaohongshu.com/item/%s?xsec_source=%s&xsec_token=%s"
                        % (note_id, xs, xsec_token))
        targets.append("https://www.xiaohongshu.com/discovery/item/%s?xsec_source=%s&xsec_token=%s"
                        % (note_id, xs, xsec_token))
        targets.append("https://www.xiaohongshu.com/explore/%s?xsec_source=%s&xsec_token=%s"
                        % (note_id, xs, xsec_token))
    targets.append(short_url)
    gbot = CRAWLER_UAS[1][1]

    # try stealth+headed first (xvfb), then plain headless
    mode_list = [("stealth", True, True), ("plain", False, False)]
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True, args=["--no-sandbox", "--disable-dev-shm-usage",
                                 "--disable-blink-features=AutomationControlled"])
        for mode_name, want_stealth, _headed in mode_list:
            ua_name = "googlebot-smartphone"
            ua = gbot
            ctx = browser.new_context(user_agent=ua, locale="zh-CN",
                                      viewport={"width": 1440, "height": 900},
                                      extra_http_headers={"Accept-Language": "zh-CN,zh;q=0.9"})
            # seed a realistic webId cookie so the anti-bot sees a "returning" client
            try:
                ctx.add_cookies([
                    {"name": "webId", "value": "abcdef0123456789abcdef0123456789",
                     "domain": ".xiaohongshu.com", "path": "/"},
                    {"name": "gid", "value": "y0Y0Y0Y0Y0Y0Y0Y0Y0Y0Y0Y0Y0Y0",
                     "domain": ".xiaohongshu.com", "path": "/"},
                ])
            except Exception:
                pass
            if want_stealth:
                try:
                    from playwright_stealth import Stealth
                    Stealth().apply_stealth_sync(ctx)
                except Exception:
                    try:
                        from playwright_stealth import stealth_sync
                        stealth_sync(ctx)
                    except Exception as e:
                        sys.stderr.write("   stealth pkg unavailable: %s\n" % e)
                try:
                    ctx.add_init_script(STEALTH_INIT)
                except Exception:
                    pass
            page = ctx.new_page()

            # The /item/ page only returns 200 for a googlebot UA, but XHS may
            # 461-block API calls that carry a crawler UA. Rewrite the UA on
            # API endpoints (edith/as) to a real Chrome UA, keep googlebot for
            # the document so the SSR shell still loads.
            def _is_api(url):
                return ("edith.xiaohongshu.com" in url or "/api/sns/" in url
                        or "as.xiaohongshu.com" in url)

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
                sys.stderr.write("   route setup err: %s\n" % e)

            feed_responses = []
            img_responses = []
            all_req_urls = []

            def on_response(resp):
                try:
                    ru = resp.url
                    all_req_urls.append("%d %s" % (resp.status, ru[:140]))
                    if ("edith.xiaohongshu.com" in ru or "/api/sns/web" in ru
                            or "/feed" in ru):
                        try:
                            body = resp.text()
                        except Exception:
                            body = ""
                        feed_responses.append({"url": ru, "status": resp.status,
                                               "body": body[:30000]})
                    if is_real_image_url(ru) and ("xhscdn" in ru or "xiaohongshu" in ru):
                        if ru not in img_responses:
                            img_responses.append(ru)
                except Exception:
                    pass

            page.on("response", on_response)
            for tgt in targets:
                print("   pw[%s|%s] goto %s" % (mode_name, ua_name, tgt[:80]))
                try:
                    page.goto(tgt, wait_until="domcontentloaded", timeout=60000)
                    try:
                        page.wait_for_load_state("networkidle", timeout=20000)
                    except Exception:
                        pass
                    # give aegis + client JS time to call the note feed API
                    for _ in range(6):
                        page.wait_for_timeout(3000)
                        if any("/api/sns/web/v1/feed" in f["url"] or
                               "image_list" in f["body"] or "imageList" in f["body"]
                               for f in feed_responses):
                            break
                    # The /item/ shell mounts the app but doesn't fetch THIS
                    # note. Trigger the SPA note-detail route client-side via
                    # pushState+popstate (no server round-trip, so no geo 302),
                    # then wait for the note feed API to fire.
                    if not any("/api/sns/web/v1/feed" in f["url"] for f in feed_responses):
                        xs = xsec_source or "app_share"
                        for rte in ("discovery/item/%s", "explore/%s"):
                            path = ("/%s" % rte) % note_id
                            path += "?xsec_source=%s&xsec_token=%s" % (xs, urllib.parse.quote(xsec_token or "", safe=""))
                            print("      pw client-nav to %s" % path[:70])
                            try:
                                page.evaluate(
                                    "(p) => { window.history.pushState({}, '', p); "
                                    "window.dispatchEvent(new PopStateEvent('popstate')); }",
                                    path)
                            except Exception as e:
                                sys.stderr.write("   client-nav err: %s\n" % e)
                            for _w in range(8):
                                page.wait_for_timeout(2500)
                                if any("/api/sns/web/v1/feed" in f["url"] for f in feed_responses):
                                    break
                            if any("/api/sns/web/v1/feed" in f["url"] for f in feed_responses):
                                break
                except Exception as e:
                    sys.stderr.write("   pw goto err: %s\n" % e)
                    continue
                print("      pw final url: %s | feed=%d img=%d reqs=%d"
                      % (page.url[:90], len(feed_responses), len(img_responses),
                         len(all_req_urls)))
                PW_DIAG.append({"mode": mode_name, "ua": ua_name, "target": tgt,
                                "final_url": page.url,
                                "feed_responses": [{"url": f["url"], "status": f["status"],
                                                    "body_head": f["body"][:600]}
                                                   for f in feed_responses],
                                "img_responses": img_responses[:50],
                                "all_req_urls": all_req_urls[:140]})

                # 1) parse captured feed API responses
                for fr in feed_responses:
                    body = fr["body"]
                    obj = None
                    try:
                        obj = json.loads(body)
                    except Exception:
                        m = re.search(r"\{.*\}", body, re.S)
                        if m:
                            try:
                                obj = json.loads(m.group(0))
                            except Exception:
                                obj = None
                    if obj:
                        acc = []
                        _urls_from_feed_json(obj, acc)
                        acc = [u for u in acc if is_real_image_url(u)]
                        if acc:
                            urls = list(dict.fromkeys(acc))
                            print("      pw feed-api images: %d" % len(urls))
                        try:
                            items = obj["data"]["items"]
                            if items:
                                nc = items[0].get("note_card", {})
                                title = nc.get("title") or nc.get("desc") or title
                        except Exception:
                            pass

                # 2) state
                if not urls:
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
                                urls = [u for u in imgs if is_real_image_url(u)]
                                if urls:
                                    print("      pw state images: %d" % len(urls))
                        except Exception as e:
                            sys.stderr.write("   pw state parse err: %s\n" % e)

                # 3) network image hits (real images the browser actually loaded)
                if not urls and img_responses:
                    urls = [normalize_url(u) for u in img_responses
                            if is_real_image_url(u)]
                    urls = list(dict.fromkeys(urls))
                    if urls:
                        print("      pw network image hits: %d" % len(urls))

                # 4) <img> srcs
                if not urls:
                    try:
                        srcs = page.evaluate(
                            "() => { const s=[]; document.querySelectorAll('img').forEach(i=>{ "
                            "if(i.src)s.push(i.src); }); return s; }")
                        cand = [normalize_url(s) for s in srcs
                                if is_real_image_url(s)]
                        cand = list(dict.fromkeys(cand))
                        if cand:
                            urls = cand
                            print("      pw <img> images: %d" % len(cand))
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
    # clear stale output from previous runs so each commit reflects only this run
    for fn in os.listdir(out_dir):
        try:
            os.remove(os.path.join(out_dir, fn))
        except Exception:
            pass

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
    used_layer = "none"

    for html in all_html:
        st = parse_initial_state(html)
        if st:
            nid, ttl, imgs = images_from_state(st, note_id)
            if nid:
                note_id = nid
            if ttl:
                title = ttl
            if imgs:
                urls = [u for u in imgs if is_real_image_url(u)]
                used_layer = "L1c-chain-state"
                print("   L1c images from chain state: %d" % len(urls))
                break

    if not urls and note_id:
        print("== L2: fetch note page (multi-UA, xsec_token)")
        best = fetch_note_html(note_id, xsec_token, xsec_source, attempts, out_dir)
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
                    urls = [u for u in imgs if is_real_image_url(u)]
                    used_layer = "L2-note-state"
                    print("   L2 images from note state: %d" % len(urls))
            if not urls:
                og = og_image(nhtml)
                if og:
                    urls = [og]
                    used_layer = "L3-og"
                    print("   L3 og:image: %s" % og)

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
                used_layer = "L4-playwright"
                print("   L4 playwright images: %d" % len(urls))
        except Exception as e:
            sys.stderr.write("   playwright crashed: %s\n" % e)

    if not urls:
        print("== L5: strict regex fallback")
        urls = regex_images(*all_html)
        used_layer = "L5-regex" if urls else "none"
        print("   L5 regex images: %d" % len(urls))

    urls = list(dict.fromkeys(urls))
    print("   TOTAL images found: %d (via %s)" % (len(urls), used_layer))

    def write_manifest(image_count, images, exit_code):
        with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump({
                "share_url": share_url, "chain": chain,
                "note_id": note_id, "xsec_token": xsec_token,
                "xsec_source": xsec_source, "title": title,
                "image_count": image_count, "images": images,
                "exit_code": exit_code, "used_layer": used_layer,
                "fetch_attempts": attempts,
                "playwright_diag": PW_DIAG,
                "bodies_preview": [{"url": u, "head": h[:1500]} for u, h in bodies[:6]],
            }, f, ensure_ascii=False, indent=2)

    if not urls:
        sys.stderr.write("ERROR: no images extracted.\n")
        write_manifest(0, [], 3)
        return 3

    print("== download originals")
    saved = []
    for i, u in enumerate(urls, 1):
        ext = ".jpg"
        low = u.lower()
        for e in (".png", ".jpeg", ".jpg", ".webp", ".gif"):
            if low.endswith(e):
                ext = e
                break
        fname = "xhs_%s_%02d%s" % (note_id or "note", i, ext)
        fpath = os.path.join(out_dir, fname)
        print("   [%d/%d] %s -> %s" % (i, len(urls), u, fpath))
        try:
            ih = headers_for("chrome", UA, "https://www.xiaohongshu.com/")
            ih["Accept"] = "image/avif,image/webp,image/*,*/*;q=0.8"
            ih["Sec-Fetch-Dest"] = "image"
            ih["Sec-Fetch-Mode"] = "no-cors"
            ih["Sec-Fetch-Site"] = "cross-site"
            dcode, dbody, _ = fetch_no_follow(u, ih)
            if (dcode and dcode >= 400) or not dbody:
                dcode, dbody, _ = fetch_no_follow(
                    u, headers_for("googlebot", CRAWLER_UAS[0][1],
                                   "https://www.xiaohongshu.com/"))
            with open(fpath, "wb") as f:
                f.write(dbody)
            saved.append({"index": i, "file": fname, "size": len(dbody),
                          "http": dcode, "source_url": u})
        except Exception as e:
            sys.stderr.write("   FAIL %s: %s\n" % (u, e))

    code = 0 if saved else 4
    write_manifest(len(saved), saved, code)
    print("== done: %d images saved to %s (via %s)" % (len(saved), out_dir, used_layer))
    print("   title: %s" % title)
    return code


if __name__ == "__main__":
    sys.exit(main())
