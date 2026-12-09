"""Daily job: pulls the latest @welldone.cabinetry posts and saves them for the website.
Uses a read-only, never-expiring token of the Meta system user "site-feed" (secret IG_TOKEN).
Output: docs/feed.json + docs/img/<id>.jpg (full size, for the lightbox)
+ docs/thumb/<id>.jpg (small, fast copies for the grid). Served by GitHub Pages."""
import io, json, os, pathlib, urllib.parse, urllib.request, datetime
try:
    from PIL import Image
except ImportError:          # thumbnails are optional; the site falls back to full images
    Image = None

TOKEN = os.environ["IG_TOKEN"].strip()
COUNT = int(os.environ.get("IG_COUNT", "48"))
API = "https://graph.facebook.com/v21.0/"
OUT = pathlib.Path("docs"); IMG = OUT / "img"; THUMB = OUT / "thumb"
IMG.mkdir(parents=True, exist_ok=True); THUMB.mkdir(parents=True, exist_ok=True)
THUMB_W = 640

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

FIELDS = "id,caption,media_type,media_url,thumbnail_url,permalink,shortcode,timestamp,is_shared_to_feed"
media, after = [], None
while len(media) < 1000:                     # enough history to find pinned/older grid posts
    q = {"limit": 50, "fields": FIELDS}
    if after:
        q["after"] = after
    page = api(f"{ig_id}/media", **q)
    media += page.get("data", [])
    after = page.get("paging", {}).get("cursors", {}).get("after")
    if not after or not page.get("paging", {}).get("next"):
        break

# like the Instagram profile grid: skip reels that were posted to the Reels tab only
media = [m for m in media if m.get("is_shared_to_feed") is not False]

# order like the Instagram profile grid (pins + custom order are listed in pinned.txt)
pinned, order, hidden, synced = [], [], set(), ""
if os.path.exists("pinned.txt"):
    for l in open("pinned.txt"):
        l = l.strip()
        if not l or l.startswith("#"):
            continue
        if l.startswith("synced:"):
            synced = l.split(":", 1)[1].strip()
        elif l.startswith("hide:"):          # shown on Instagram, but not on the website
            hidden.add(l.split(":", 1)[1].strip().rstrip("/").split("/")[-1])
        elif l.startswith("pinned:"):
            pinned.append(l.split(":", 1)[1].strip().rstrip("/").split("/")[-1])
        else:
            order.append(l.rstrip("/").split("/")[-1])
media = [m for m in media if m.get("shortcode") not in hidden]
by_code = {m.get("shortcode"): m for m in media}
listed = set(pinned + order)
ts = lambda m: m["timestamp"].replace("+0000", "Z")
new_posts = [m for m in media if m.get("shortcode") not in listed and (not synced or ts(m) > synced)]
rest = [m for m in media if m.get("shortcode") not in listed and synced and ts(m) <= synced]
data = [by_code[c] for c in pinned if c in by_code] + new_posts + [by_code[c] for c in order if c in by_code]
if not order:
    data += rest
data = data[:COUNT]

def make_thumb(src, dst):
    if Image is None:
        return False
    try:
        im = Image.open(src)
        im = im.convert("RGB")
        if im.width > THUMB_W:
            im = im.resize((THUMB_W, round(im.height * THUMB_W / im.width)), Image.LANCZOS)
        im.save(dst, "JPEG", quality=80, optimize=True, progressive=True)
        return True
    except Exception as e:
        print("thumb failed", src, e)
        return False

posts, keep, keep_t = [], set(), set()
for p in data:
    src = p.get("thumbnail_url") if p["media_type"] == "VIDEO" else p.get("media_url")
    if not src:
        continue
    name = f"{p['id']}.jpg"
    f = IMG / name
    if not f.exists():
        f.write_bytes(get(src))
    keep.add(name)
    t = THUMB / name
    has_t = t.exists() or make_thumb(f, t)
    if has_t:
        keep_t.add(name)
    posts.append({"img": "img/" + name, "thumb": ("thumb/" + name) if has_t else "img/" + name, "caption": p.get("caption", ""),
                  "link": p["permalink"], "video": p["media_type"] == "VIDEO",
                  "video_url": p.get("media_url") if p["media_type"] == "VIDEO" else "",
                  "date": p["timestamp"], "pinned": p.get("shortcode") in pinned})

for f in IMG.iterdir():            # remove photos of posts that dropped out
    if f.name not in keep:
        f.unlink()
for f in THUMB.iterdir():
    if f.name not in keep_t:
        f.unlink()

(OUT / "feed.json").write_text(json.dumps({
    "updated": datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z",
    "posts": posts}, ensure_ascii=False, indent=1))
print(f"saved {len(posts)} posts")
