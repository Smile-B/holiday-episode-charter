# Holiday Episode Charter

A curated, structured dataset of holiday-themed US TV episodes — built to make
tagging your Jellyfin/Plex library for holiday Smartlists/collections
(Thanksgiving, Christmas, Halloween, St. Patrick's Day, Easter, Valentine's Day)
far less manual.

## What's here

| File | Holiday |
|---|---|
| `thanksgiving_wikipedia.csv` | Thanksgiving |
| `christmas_wikipedia.csv` | Christmas |
| `halloween_wikipedia.csv` | Halloween |
| `st_patricks_day_wikipedia.csv` | St. Patrick's Day |
| `easter_wikipedia.csv` | Easter |
| `valentines_day_wikipedia.csv` | Valentine's Day |

Each CSV has four columns: `show, season, episode, episode_title`.
`season`/`episode` are blank when Wikipedia's source page only gave a title
(no season/episode number) — treat those as a title to match on instead.

`scrape_wiki_holiday_list.py` is the scraper that generates these files,
straight from Wikipedia's own "List of ___ television specials/episodes"
pages (via the API, as raw wikitext). Re-run it anytime to refresh.

## This is NOT a Jellyfin plugin / import file

Jellyfin and Plex have no native way to import a CSV of tags. This repo is a
**data source**, meant to be cross-referenced against your *own* media
library so you only tag episodes you actually own — not a drop-in plugin.

## How to actually use this

1. Grab the raw CSV for the holiday you want, e.g.:
   `https://raw.githubusercontent.com/<you>/holiday-episode-charter/main/christmas_wikipedia.csv`
2. Cross-check it against your own Sonarr/Jellyfin library (a script for this
   is included — see `sonarr_holiday_finder.py`) to find out which of these
   episodes you actually have downloaded.
3. Review the output and delete any false positives.
4. Tag the confirmed episodes in Jellyfin directly (`jellyfin_tag_episodes.py`).
5. In Jellyfin's Smartlists plugin, create a rule-based list: Media Type =
   Episode, rule `Tags contains "Christmas"` (etc.) for each holiday.

## Data quality notes

Season/episode numbers come straight from Wikipedia's own wikitext and are
occasionally sparse or inconsistent, since formatting varies by editor. Treat
this as a strong starting point, not infallible ground truth — always
cross-check against your own library before tagging blindly.

## Attribution / license

Episode list content is derived from Wikipedia (CC BY-SA 4.0):
- [List of Thanksgiving television specials](https://en.wikipedia.org/wiki/List_of_Thanksgiving_television_specials)
- [List of United States Christmas television episodes](https://en.wikipedia.org/wiki/List_of_United_States_Christmas_television_episodes)
- [List of Halloween television specials](https://en.wikipedia.org/wiki/List_of_Halloween_television_specials)
- [List of St. Patrick's Day television specials](https://en.wikipedia.org/wiki/List_of_St._Patrick%27s_Day_television_specials)
- [List of Easter television episodes](https://en.wikipedia.org/wiki/List_of_Easter_television_episodes)
- [List of Valentine's Day television specials](https://en.wikipedia.org/wiki/List_of_Valentine%27s_Day_television_specials)

Code in this repo (scraper and tagging scripts) is MIT licensed — do
whatever you want with it.
