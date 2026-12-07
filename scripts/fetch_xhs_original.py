#!/usr/bin/env python3
# fetch_xhs_original.py
#
# Fetches the ORIGINAL images from a Xiaohongshu (小红书 / RED) note, given a
# share link (short link like https://xhslink.cn/o/xxxxx or a full note URL).
#
# Route:
#   1. Resolve the share link (follow redirects) to the canonical note URL and
#      pull the note id out of it.
#   2. Fetch the note page HTML with a realistic desktop User-Agent.
#   3. Parse the embedded `window.__INITIAL_STATE__` JSON blob and read
#      note.imageList (highest-quality URL per slot).
#   4. Strip the CDN resize query so the ORIGINAL full-resolution bytes are
#      served, then download each image.
#   5. Write a manifest.json recording note id, title, and per-image sources.
#
# Fallbacks: if __INITIAL_STATE__ is absent or has no imageList, scan the HTML
# for xhscdn.com image URLs directly. ASCII-only source.

import json
import os
import re
import sys
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36")
HEADERS = {
    "User-Agent": UA,
    "Accept": ("text/html,application/xhtml+xml,application/xml;q=0.9,"
               "image/avif,image/webp,*/*;q=0.8"),
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Accept-Encoding": "identity",
    "Referer": "https://www.xiaohongshu.com/",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Upgrade-Insecure-Requests": "1",
}


def http_get(url, headers=None, timeout=45):
    req = urllib.request.Request(url, headers=headers or HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        final = resp.geturl()
    return data, final


def normalize_url(u):
    """Return the original-resolution URL: drop the imageView resize query.
    The CDN path already carries the signed token; the query only controls
    on-the-fly resizing, so removing it yields the full-size original."""
    if not u:
        return u
    u = u.strip().replace("\\/", "/")
    # some blobs start with // (protocol-relative)
    if u.startswith("//"):
        u = "https:" + u
    if not u.startswith("http"):
        u = "https://" + u
    parsed = urllib.parse.urlparse(u)
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, parsed.path,
                                    parsed.params, "", ""))


def find_note_id(final_url, html):
    for pat in (r"/(?:discovery|explore|item)/([a-z0-9]{16,32})",
                r'"noteId"\s*:\s*"([a-z0-9]{16,32})"',
                r'noteId=([a-z0-9]{16,32})'):
        m = re.search(pat, final_url + "\n" + html, re.I)
        if m:
            return m.group(1)
    return None


def parse_initial_state(html):
    m = re.search(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*</script>",
                  html, re.S)
    if not m:
        m = re.search(r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\})\s*$",
                      html, re.S)
    if not m:
        return None
    raw = m.group(1)
    # XHS state contains bare `undefined` values; JSON can't parse those.
    raw = re.sub(r"(?<=[:,\[])\s*undefined(?=\s*[,}\]])", " null", raw)
    raw = re.sub(r":\s*undefined(?=\s*[,}])", ": null", raw)
    try:
        return json.loads(raw)
    except Exception as e:
        sys.stderr.write("WARN: __INITIAL_STATE__ JSON parse failed: %s\n" % e)
        return None


def extract_images_from_state(state, note_id):
    note = None
    try:
        ndm = state["note"]["noteDetailMap"]
        if note_id and note_id in ndm:
            note = ndm[note_id]["note"]
        else:
            # take the first available note
            for k, v in ndm.items():
                note = v.get("note")
                note_id = k
                break
    except Exception:
        pass
    if not note:
        return note_id, []
    title = note.get("title") or note.get("desc") or ""
    imgs = note.get("imageList") or []
    out = []
    for img in imgs:
        cand = (img.get("urlDefault") or img.get("url")
                or img.get("original") or "")
        if not cand and img.get("infoList"):
            cand = img["infoList"][-1].get("url") or ""
        if cand:
            out.append(normalize_url(cand))
    return note_id, out


def extract_images_regex(html):
    found = re.findall(
        r"https?://(?:sns-img-[\w-]+|ci|ci-bd|natalie)\.xhscdn\.com/[^\s\"'<>\\]+",
        html)
    seen = []
    for u in found:
        n = normalize_url(u)
        if n not in seen:
            seen.append(n)
    return seen


def main():
    share_url = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("XHS_URL", "")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "xhs-original-images"
    if not share_url:
        sys.stderr.write("usage: fetch_xhs_original.py <share_url> [out_dir]\n")
        return 2
    os.makedirs(out_dir, exist_ok=True)

    print("== resolving share link: %s" % share_url)
    data, final_url = http_get(share_url)
    html = data.decode("utf-8", errors="replace")
    print("   final url: %s (%d bytes html)" % (final_url, len(html)))

    note_id = find_note_id(final_url, html)
    print("   note id: %s" % note_id)

    urls = []
    title = ""
    state = parse_initial_state(html)
    if state:
        nid, urls = extract_images_from_state(state, note_id)
        if nid:
            note_id = nid
        try:
            title = state["note"]["noteDetailMap"][note_id]["note"].get("title", "")
        except Exception:
            pass

    if not urls:
        print("   __INITIAL_STATE__ yielded no images; falling back to regex")
        urls = extract_images_regex(html)

    # de-dupe, keep order
    urls = list(dict.fromkeys(urls))
    print("   images found: %d" % len(urls))
    if not urls:
        sys.stderr.write("ERROR: no images could be extracted from the note.\n")
        # dump a small snippet to aid debugging
        sys.stderr.write(html[:800] + "\n")
        return 3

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
            body, _ = http_get(u)
            with open(fpath, "wb") as f:
                f.write(body)
            saved.append({"index": i, "file": fname, "size": len(body),
                          "source_url": u})
        except Exception as e:
            sys.stderr.write("   FAIL %s: %s\n" % (u, e))

    manifest = {
        "share_url": share_url,
        "final_url": final_url,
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
