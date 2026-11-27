#!/usr/bin/env python3
"""
sonarr_holiday_finder.py

Cross-references a curated holiday-episode CSV (show,season,episode,episode_title
-- e.g. one of the CSVs from https://github.com/Smile-B/holiday-episode-charter)
against your own Sonarr library, keeping only the episodes you actually have a
file for. Output is a CSV in the same shape, ready to feed into
jellyfin_tag_episodes.py.

Usage:
  python3 sonarr_holiday_finder.py \
      --sonarr-url http://192.168.1.50:8989 \
      --sonarr-api-key YOUR_SONARR_KEY \
      --curated-csv christmas_wikipedia.csv \
      --output christmas_from_wikipedia.csv

Find your Sonarr API key under Settings -> General -> Security in Sonarr's
web UI. --sonarr-url is wherever Sonarr is reachable from the machine running
this script (e.g. http://192.168.1.50:8989).

A row matches if:
  - the show's name resolves to something in your Sonarr library (exact match,
    or a qualifier-stripped match -- e.g. "Magnum, P.I. (2018 TV series)" also
    matches a Sonarr series literally titled "Magnum, P.I."), AND
  - either season+episode are given and found, or no season/episode was given
    but the episode_title matches exactly one episode in that show, AND
  - that episode actually has a downloaded file (hasFile).

Rows that don't satisfy all of that are reported as "missing" (printed, not
written) -- there is no fuzzy/substring show-name matching here on purpose:
franchise shows collide too easily on substrings ('Family' is a substring of
'Family Guy', 'Teen Titans' is a substring of 'Teen Titans Go!', 'Bob' is a
substring of "Bob's Burgers"), and a wrong silent match is worse than a
row reported as not found.

Requirements: pip install requests
"""

import argparse
import csv
import re
import sys

import requests


def sonarr_get(base_url, api_key, path, params=None):
    params = dict(params or {})
    params["apikey"] = api_key
    r = requests.get(f"{base_url.rstrip('/')}/api/v3/{path}", params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def fetch_library(base_url, api_key):
    """Returns {series_title_lower: {"series": {...}, "episodes": [...]}}"""
    series_list = sonarr_get(base_url, api_key, "series")
    library = {}
    for s in series_list:
        eps = sonarr_get(base_url, api_key, "episode", {"seriesId": s["id"]})
        library[s["title"].strip().lower()] = {"series": s, "episodes": eps}
        print(f"  fetched {len(eps)} episode(s) for {s['title']}")
    return library


def has_file(ep):
    return bool(ep.get("hasFile")) or ep.get("episodeFile") is not None


_QUALIFIER_RE = re.compile(r"\s*\((?:\d{4}\s*)?(?:tv series|franchise|us|uk)\)\s*$", re.IGNORECASE)


def _normalize_show_name(name):
    """Strip qualifiers Wikipedia likes to add that Sonarr titles usually don't have,
    e.g. 'Magnum, P.I. (2018 TV series)' -> 'magnum, p.i.', 'CSI (franchise)' -> 'csi'."""
    return _QUALIFIER_RE.sub("", name.lower().strip()).strip()


def _resolve_show(library, show):
    """Return (library_key, data) or (None, None). Exact match, then a
    qualifier-stripped normalized match only -- deliberately no fuzzy/substring
    matching (see module docstring for why)."""
    key = show.strip().lower()
    if key in library:
        return key, library[key]

    norm = _normalize_show_name(show)
    if norm in library:
        return norm, library[norm]
    for lib_key, data in library.items():
        if _normalize_show_name(lib_key) == norm:
            return lib_key, data

    return None, None


def _find_by_title(data, episode_title):
    """Case-insensitive exact title match within a show's episode list.
    Returns the episode dict if exactly one match, else None."""
    if not episode_title:
        return None
    target = episode_title.strip().lower()
    matches = [ep for ep in data["episodes"] if (ep.get("title") or "").strip().lower() == target]
    if len(matches) == 1:
        return matches[0]
    return None


def curated_matches(library, curated_csv):
    found = []
    missing = []
    with open(curated_csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            show = row["show"].strip()
            season = row.get("season", "").strip()
            episode = row.get("episode", "").strip()
            episode_title = (row.get("episode_title") or "").strip()

            lib_key, data = _resolve_show(library, show)
            if not data:
                missing.append((show, season, episode, "show not in Sonarr library"))
                continue

            match = None
            if season and episode:
                for ep in data["episodes"]:
                    if str(ep["seasonNumber"]) == str(season) and str(ep["episodeNumber"]) == str(episode):
                        match = ep
                        break
                if not match:
                    missing.append((show, season, episode, "season/episode not found in Sonarr for this show"))
                    continue
            else:
                match = _find_by_title(data, episode_title)
                if not match:
                    missing.append(
                        (show, season, episode,
                         f"no season/episode given and title {episode_title!r} didn't match exactly one episode")
                    )
                    continue

            if not has_file(match):
                missing.append((show, season, episode, "found in Sonarr but no file downloaded"))
                continue
            found.append(
                {
                    "show": data["series"]["title"],
                    "season": match["seasonNumber"],
                    "episode": match["episodeNumber"],
                    "episode_title": match.get("title") or episode_title,
                    "notes": "curated match",
                }
            )
    return found, missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sonarr-url", required=True, help="e.g. http://localhost:8989 or http://192.168.1.50:8989")
    ap.add_argument("--sonarr-api-key", required=True)
    ap.add_argument("--curated-csv", required=True, help="CSV of show,season,episode,episode_title rows to cross-check")
    ap.add_argument("--output", default="my_holiday_episodes.csv")
    args = ap.parse_args()

    print(f"Fetching your Sonarr library from {args.sonarr_url} ...")
    library = fetch_library(args.sonarr_url, args.sonarr_api_key)
    print(f"\nLoaded {len(library)} series from Sonarr.")

    found, missing = curated_matches(library, args.curated_csv)
    print(f"\nFound {len(found)} match(es) you actually have:")
    for m in found:
        print(f"  - {m['show']} S{m['season']}E{m['episode']} - {m['episode_title']}")
    if missing:
        print(f"\n{len(missing)} curated row(s) skipped (not in your library / not downloaded):")
        for show, season, episode, why in missing:
            print(f"  - {show} S{season}E{episode}: {why}")

    if not found:
        print("\nNo matches found. Nothing written.")
        sys.exit(1)

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["show", "season", "episode", "episode_title", "notes"])
        writer.writeheader()
        writer.writerows(found)

    print(f"\nWrote {len(found)} episode(s) to {args.output}")
    print(
        f"Review {args.output}, then tag the confirmed episodes in Jellyfin:\n"
        f"  python3 jellyfin_tag_episodes.py --jellyfin-url ... --jellyfin-api-key ... "
        f"--csv {args.output} --tag YourHolidayName"
    )


if __name__ == "__main__":
    main()
