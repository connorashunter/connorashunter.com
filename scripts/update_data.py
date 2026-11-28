"""Refreshes data.js and covers/ from Substack and Manifold. Standard library only."""
import datetime, json, os, sys, urllib.parse, urllib.request

PUB = "https://arcaderhetoric.substack.com"
MANIFOLD_USER_ID = "GRaWlYn2fNah0bvr6OW28l28nFn1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "Mozilla/5.0 (site data refresh)"}


def get(url, raw=False):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        body = r.read()
    return body if raw else body.decode("utf-8")


def archive(sort):
    posts, cursor = [], None
    for _ in range(40):
        url = f"{PUB}/api/v1/archive?sort={sort}&limit=25"
        if cursor:
            url += "&cursor=" + urllib.parse.quote(str(cursor), safe="")
        page = json.loads(get(url))
        posts += page.get("posts", [])
        cursor = page.get("nextCursor")
        if not cursor or not page.get("posts"):
            break
    return posts


def cover(slug, source):
    path = f"covers/{slug}.jpg"
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        thumb = ("https://substackcdn.com/image/fetch/w_480,h_320,c_fill,f_jpg,q_auto:good,fl_progressive:steep/"
                 + urllib.parse.quote(source, safe=""))
        try:
            data = get(thumb, raw=True)
        except Exception as err:  # keep going without the picture
            print("cover failed:", slug, err)
            return None
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(data)
    return path


def main():
    newest, top = archive("new"), archive("top")
    if len(newest) < 5:
        sys.exit("Substack returned too few posts; leaving the existing data alone.")
    rank = {p["slug"]: i for i, p in enumerate(top)}
    posts, seen = [], set()
    for p in newest:
        slug = p["slug"]
        if slug in seen:
            continue
        seen.add(slug)
        posts.append({
            "t": p["title"],
            "s": p.get("subtitle") or "",
            "url": p["canonical_url"],
            "d": p["post_date"][:10],
            "img": cover(slug, p["cover_image"]) if p.get("cover_image") else None,
            "top": rank.get(slug, 999),
        })

    markets = json.loads(get(
        "https://api.manifold.markets/v0/search-markets?creatorId=" + MANIFOLD_USER_ID
        + "&filter=open&contractType=BINARY&sort=most-popular&limit=200"))
    markets = [{"q": m["question"], "p": round(m["probability"], 3), "n": m.get("uniqueBettorCount", 0), "url": m["url"]}
               for m in markets if "probability" in m]

    data = {"snapshot": datetime.date.today().isoformat(), "posts": posts, "markets": markets}
    with open(os.path.join(ROOT, "data.js"), "w", encoding="utf-8") as f:
        f.write("window.SITE_DATA=" + json.dumps(data, ensure_ascii=False) + ";\n")
    print(f"{len(posts)} posts, {len(markets)} open questions")


if __name__ == "__main__":
    main()
