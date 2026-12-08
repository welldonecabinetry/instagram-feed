"""Instagram tokens live 60 days. This extends ours; the workflow saves the new one."""
import json, os, urllib.parse, urllib.request
q = urllib.parse.urlencode({"grant_type": "ig_refresh_token", "access_token": os.environ["IG_TOKEN"]})
with urllib.request.urlopen("https://graph.instagram.com/refresh_access_token?" + q, timeout=60) as r:
    print(json.loads(r.read())["access_token"])
