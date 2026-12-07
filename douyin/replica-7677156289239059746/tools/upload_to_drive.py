#!/usr/bin/env python3
"""Upload the finished 抖音 deliverables to Google Drive.

Run it from a shell that can reach www.googleapis.com (the connector's
resumable-upload session URI is a plain Google endpoint; this sandbox's egress
is allow-listed, so uploads run through the connector tool instead).

    python3 upload_to_drive.py --stage originals --session-sizes <json>

The session URIs are produced by google_drive.initiate_resumable_upload; each
POST/PUT body is the raw file bytes and the response is the Drive file JSON.
"""
import argparse
import json
import os
import sys
import urllib.request

CHUNK = 4 * 1024 * 1024  # multiple of 256 KiB required by the resumable API


def put(session_uri, path):
    size = os.path.getsize(path)
    offset = 0
    with open(path, "rb") as fh:
        while True:
            data = fh.read(CHUNK)
            if not data:
                break
            last = offset + len(data) >= size
            cmd = "upload" if last else "upload"
            req = urllib.request.Request(session_uri, data=data, method="PUT")
            req.add_header("Content-Length", str(len(data)))
            req.add_header("Content-Range",
                           "bytes %d-%d/%d" % (offset, offset + len(data) - 1, size))
            req.add_header("X-Goog-Upload-Offset", str(offset))
            req.add_header("X-Goog-Upload-Command", cmd)
            req.add_header("X-Goog-Upload-Total-Size", str(size))
            with urllib.request.urlopen(req, timeout=180) as resp:
                body = resp.read().decode("utf-8", "replace")
                status = resp.headers.get("X-Goog-Upload-Status")
            offset += len(data)
            if status == "final" or offset >= size:
                return json.loads(body) if body.strip().startswith("{") else {"raw": body}
    return {"error": "no bytes sent"}


STAGES = {
    "originals": "originals",
    "masters": "masters",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="originals", choices=sorted(STAGES))
    ap.add_argument("--sessions", required=True,
                    help="JSON file: {filename: session_uri}")
    args = ap.parse_args()

    root = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(root, STAGES[args.stage])
    sessions = json.load(open(args.sessions, encoding="utf-8"))
    ok, bad = [], []
    for name, uri in sessions.items():
        path = os.path.join(src, name)
        if not os.path.exists(path):
            bad.append((name, "missing locally"))
            continue
        try:
            out = put(uri, path)
            ok.append((name, out.get("id")))
            print("OK   %s -> %s" % (name, out.get("id")))
        except Exception as exc:  # noqa: BLE001
            bad.append((name, str(exc)))
            print("FAIL %s: %s" % (name, exc))
    print(json.dumps({"ok": len(ok), "failed": len(bad)}, ensure_ascii=False))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
