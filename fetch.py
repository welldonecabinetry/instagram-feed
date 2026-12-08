"""Daily job: pulls the latest @welldone.cabinetry posts and saves them for the website.
Output: docs/feed.json + docs/img/<id>.jpg (served by GitHub Pages)."""
import json, os, pathlib, urllib.parse, urllib.request, datetime

TOKEN = os.environ["IG_TOKEN"]
COUNT = int(os.environ.get("IG_COUNT", "12"))
OUT = pathlib.Path("docs"); IMG = OUT / "img"
IMG.mkdir(parents=True, exist_ok=True)

def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()

q = urllib.parse.urlencode({
    "fields": "id,caption,media_type,media_url,thumbnail_url,permalink,timestamp",
    "limit": COUNT, "access_token": TOKEN})
data = json.loads(get("https://graph.instagram.com/me/media?" + q))["data"]

posts, keep = [], set()
for p in data:
    src = p.get("thumbnail_url") if p["media_type"] == "VIDEO" else p.get("media_url")
    if not src:
        continue
    name = f"{p['id']}.jpg"
    f = IMG / name
    if not f.exists():
        f.write_bytes(get(src))
    keep.add(name)
    posts.append({"img": "img/" + name, "caption": p.get("caption", ""),
                  "link": p["permalink"], "video": p["media_type"] == "VIDEO",
                  "date": p["timestamp"]})

for f in IMG.iterdir():            # remove photos of posts that dropped out
    if f.name not in keep:
        f.unlink()

(OUT / "feed.json").write_text(json.dumps({
    "updated": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z",
    "posts": posts}, ensure_ascii=False, indent=1))
print(f"saved {len(posts)} posts")
