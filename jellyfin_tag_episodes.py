#!/usr/bin/env python3
"""
Tag confirmed holiday episodes directly in Jellyfin, so Smartlists can build
a native (non-external-list) smart list from a Tag rule -- no MDBList needed.

Usage:
    python3 jellyfin_tag_episodes.py \
        --jellyfin-url http://172.16.4.121:8096 \
        --jellyfin-api-key 7a31b46f101c440c8ecae4d3d3640382 \
        --csv my_holiday_episodes_reviewed.csv \
        --tag Thanksgiving

CSV must have columns: show, season, episode (episode_title/notes columns, if
present, are ignored). Only put rows in this file that you've actually
confirmed after reviewing sonarr_holiday_finder.py's output -- every row
present gets tagged, with no further filtering done here.

Run it once per holiday with a different --csv and --tag, e.g. once for
Thanksgiving and again for Christmas.
"""
import argparse
import csv
import requests


def _auth_headers(api_key):
    # Recent Jellyfin releases (10.9+) reject the api_key query-string param
    # by default (401 Unauthorized on every call) -- auth has to go in a
    # header instead. X-Emby-Token is accepted by both old and new servers,
    # so send it as a header and keep the query param too for older builds.
    return {
        "X-Emby-Token": api_key,
        "Authorization": (
            'MediaBrowser Client="jellyfin_tag_episodes", Device="script", '
            f'DeviceId="jellyfin_tag_episodes", Version="1.0", Token="{api_key}"'
        ),
    }


def jf_get(base_url, api_key, path, params=None):
    params = dict(params or {})
    params["api_key"] = api_key
    r = requests.get(f"{base_url}{path}", params=params, headers=_auth_headers(api_key), timeout=30)
    r.raise_for_status()
    return r.json()


def jf_post(base_url, api_key, path, json_body, params=None):
    params = dict(params or {})
    params["api_key"] = api_key
    r = requests.post(f"{base_url}{path}", params=params, json=json_body, headers=_auth_headers(api_key), timeout=30)
    r.raise_for_status()
    return r


import re as _re

_QUALIFIER_RE = _re.compile(r"\s*\((?:\d{4}\s*)?(?:tv series|franchise|us|uk)\)\s*$", _re.IGNORECASE)


def _strip_qualifier(title):
    return _QUALIFIER_RE.sub("", title).strip()


def _search_series(base_url, api_key, search_term):
    data = jf_get(base_url, api_key, "/Items", {
        "IncludeItemTypes": "Series",
        "Recursive": "true",
        "SearchTerm": search_term,
    })
    return data.get("Items", [])


def find_series_id(base_url, api_key, title, cache):
    key = title.strip().lower()
    if key in cache:
        return cache[key]

    # Jellyfin's search can come back EMPTY for a query like "The Office (US)"
    # even when the series exists as plain "The Office" -- the parenthetical
    # qualifier (a Wikipedia naming convention, not a Jellyfin one) throws the
    # search off. Try the title as given first, then with the qualifier
    # stripped.
    search_titles = [title]
    stripped = _strip_qualifier(title)
    if stripped != title:
        search_titles.append(stripped)

    items = []
    for t in search_titles:
        items = _search_series(base_url, api_key, t)
        if items:
            break

    match = None
    want_keys = {key, stripped.strip().lower()}
    for item in items:
        if item.get("Name", "").strip().lower() in want_keys:
            match = item
            break
    if not match and items:
        match = items[0]  # best-effort fallback to the top search hit
    series_id = match["Id"] if match else None
    cache[key] = series_id
    return series_id


def find_episode_item(base_url, api_key, series_id, season, episode):
    data = jf_get(base_url, api_key, f"/Shows/{series_id}/Episodes", {
        "season": str(season),
        "Fields": "Tags,ProviderIds",
    })
    for ep in data.get("Items", []):
        if ep.get("IndexNumber") == int(episode) and ep.get("ParentIndexNumber") == int(season):
            return ep
    return None


def tag_episode(base_url, api_key, item, tag):
    tags = item.get("Tags") or []
    if tag in tags:
        return "already tagged"
    tags.append(tag)
    item["Tags"] = tags
    jf_post(base_url, api_key, f"/Items/{item['Id']}", item)
    return "tagged"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jellyfin-url", required=True, help="e.g. http://172.16.4.121:8096 (no trailing slash)")
    ap.add_argument("--jellyfin-api-key", required=True)
    ap.add_argument("--csv", required=True, help="Reviewed episode list: show,season,episode[,episode_title,notes]")
    ap.add_argument("--tag", default="Thanksgiving")
    args = ap.parse_args()

    base_url = args.jellyfin_url.rstrip("/")
    series_cache = {}

    with open(args.csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    ok, missing, errors = 0, 0, 0
    for row in rows:
        show = row["show"].strip()
        season = row["season"].strip()
        episode = row["episode"].strip()
        try:
            series_id = find_series_id(base_url, args.jellyfin_api_key, show, series_cache)
            if not series_id:
                print(f"NO SERIES MATCH: {show}")
                missing += 1
                continue
            ep_item = find_episode_item(base_url, args.jellyfin_api_key, series_id, season, episode)
            if not ep_item:
                print(f"NO EPISODE MATCH: {show} S{season}E{episode}")
                missing += 1
                continue
            status = tag_episode(base_url, args.jellyfin_api_key, ep_item, args.tag)
            print(f"{status.upper()}: {show} S{season}E{episode} - {ep_item.get('Name')}")
            ok += 1
        except requests.HTTPError as e:
            print(f"ERROR: {show} S{season}E{episode} -- {e}")
            errors += 1

    print(f"\nDone. {ok} tagged/already-tagged, {missing} not found in Jellyfin, {errors} errors.")
    print(f"\nIn Smartlists, create a rule-based smart list: Media Type = Episode, "
          f"rule Tags contains \"{args.tag}\".")


if __name__ == "__main__":
    main()
