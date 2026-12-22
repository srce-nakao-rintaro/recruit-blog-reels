"""Publish approved reels to Instagram (Instagram API with Instagram Login).

A reel lives in reels/<slug>/ with:
  reel.mp4      the video (1080x1920)
  caption.txt   the caption (everything above a line starting with "【投稿メモ" is posted)
  meta.json     {"status": "ready" | "posted", ...}

On main, every folder whose status is "ready" is published, then marked "posted".
Env: IG_ACCESS_TOKEN, IG_USER_ID, GITHUB_REPOSITORY, (optional) DRY_RUN=1, ONLY=<slug>
"""
import json, os, sys, time, urllib.parse, urllib.request, urllib.error
from pathlib import Path

API = "https://graph.instagram.com/v23.0"
TOKEN = os.environ["IG_ACCESS_TOKEN"]
IG_USER = os.environ["IG_USER_ID"]
REPO = os.environ["GITHUB_REPOSITORY"]
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
DRY = os.environ.get("DRY_RUN") == "1"
ONLY = os.environ.get("ONLY", "").strip()


def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace").replace(TOKEN, "***")
        sys.exit(f"Instagram API error {e.code} on {path}: {body}")


def caption_of(folder):
    lines = []
    for line in (folder / "caption.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("【投稿メモ"):
            break
        lines.append(line)
    return "\n".join(lines).strip()


def publish(folder):
    meta_path = folder / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    video_url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{folder.as_posix()}/reel.mp4"
    print(f"== {folder.name}: creating container from {video_url}")
    c = call("POST", f"{IG_USER}/media", media_type="REELS", video_url=video_url,
             caption=caption_of(folder), share_to_feed="true",
             is_ai_generated="true" if meta.get("ai_label", True) else "false")
    cid = c["id"]
    for _ in range(30):  # up to ~5 min
        st = call("GET", cid, fields="status_code,status")
        print("   status:", st.get("status_code"))
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            sys.exit(f"container failed: {st}")
        time.sleep(10)
    else:
        sys.exit("container did not finish in time")
    if DRY:
        print("   DRY_RUN: container is ready, not publishing")
        return False
    res = call("POST", f"{IG_USER}/media_publish", creation_id=cid)
    link = call("GET", res["id"], fields="permalink").get("permalink", "")
    meta.update(status="posted", media_id=res["id"], permalink=link,
                posted_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("   posted:", link)
    return True


def main():
    targets = []
    for meta in sorted(Path("reels").glob("*/meta.json")):
        folder = meta.parent
        if ONLY and folder.name != ONLY:
            continue
        if json.loads(meta.read_text(encoding="utf-8")).get("status") == "ready":
            targets.append(folder)
    if not targets:
        print("nothing to publish"); return
    limit = call("GET", f"{IG_USER}/content_publishing_limit", fields="quota_usage,config")
    print("publishing limit:", limit)
    for f in targets[:3]:  # safety: at most 3 per run
        publish(f)


if __name__ == "__main__":
    main()
