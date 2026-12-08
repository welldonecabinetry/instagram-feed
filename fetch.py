"""Daily job: pulls the latest @welldone.cabinetry posts and saves them for the website.
Uses a read-only, never-expiring token of the Meta system user "site-feed" (secret IG_TOKEN).
Output: docs/feed.json + docs/img/<id>.jpg (served by GitHub Pages)."""
import json, os, pathlib, urllib.parse, urllib.request, datetime

TOKEN = os.environ["IG_TOKEN"].strip()
COUNT = int(os.environ.get("IG_COUNT", "16"))
API = "https://graph.facebook.com/v21.0/"
OUT = pathlib.Path("docs"); IMG = OUT / "img"
IMG.mkdir(parents=True, exist_ok=True)

def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()

def api(path, **params):
    params["access_token"] = TOKEN
    return json.loads(get(API + path + "?" + urllib.parse.urlencode(params)))

# find the Instagram business account linked to the Facebook Page
ig_id = os.environ.get("IG_USER_ID", "").strip()
if not ig_id:
    pages = api("me/accounts", fields="name,instagram_business_account")["data"]
    ig_id = next(p["instagram_business_account"]["id"] for p in pages if p.get("instagram_business_account"))

data = api(f"{ig_id}/media", limit=COUNT,
           fields="id,caption,media_type,media_url,thumbnail_url,permalink,timestamp")["data"]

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
                  "video_url": p.get("media_url") if p["media_type"] == "VIDEO" else "",
                  "date": p["timestamp"]})

for f in IMG.iterdir():            # remove photos of posts that dropped out
    if f.name not in keep:
        f.unlink()

(OUT / "feed.json").write_text(json.dumps({
    "updated": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z",
    "posts": posts}, ensure_ascii=False, indent=1))
print(f"saved {len(posts)} posts")
