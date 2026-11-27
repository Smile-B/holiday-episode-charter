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

`sonarr_holiday_finder.py` and `jellyfin_tag_episodes.py` are the two scripts
that turn one of these CSVs into actual tags on your own Jellyfin server (see
below).

## This is NOT a Jellyfin plugin / import file

Jellyfin and Plex have no native way to import a CSV of tags. This repo is a
**data source**, meant to be cross-referenced against your *own* media
library so you only tag episodes you actually own — not a drop-in plugin.

## How to actually use this

1. Grab the raw CSV for the holiday you want, e.g.:
   `https://raw.githubusercontent.com/Smile-B/holiday-episode-charter/main/christmas_wikipedia.csv`
2. Cross-check it against your own Sonarr library to find out which of these
   episodes you actually have downloaded:
   ```
   python3 sonarr_holiday_finder.py \
       --sonarr-url http://YOUR-SONARR:8989 \
       --sonarr-api-key YOUR_SONARR_API_KEY \
       --no-keyword-scan --no-date-window \
       --curated-csv christmas_wikipedia.csv \
       --output christmas_from_wikipedia.csv
   ```
3. Review `christmas_from_wikipedia.csv` and delete any rows that look wrong
   before tagging anything — curated-match is only as good as Wikipedia's
   own data (see "Data quality notes" below).
4. Tag the confirmed episodes directly in Jellyfin:
   ```
   python3 jellyfin_tag_episodes.py \
       --jellyfin-url http://YOUR-JELLYFIN:8096 \
       --jellyfin-api-key YOUR_JELLYFIN_API_KEY \
       --csv christmas_from_wikipedia.csv \
       --tag Christmas
   ```
5. In Jellyfin's Smartlists plugin, create a rule-based list: Media Type =
   Episode, rule `Tags contains "Christmas"` (repeat per holiday).

## Data quality notes

Season/episode numbers come straight from Wikipedia's own wikitext and are
occasionally sparse or inconsistent, since formatting varies by editor and by
page. Treat this as a strong starting point, not infallible ground truth —
always review the cross-checked output against your own library before
tagging anything.

## Attribution / license

Episode list content is derived from Wikipedia (CC BY-SA 4.0):
- [List of Thanksgiving television specials](https://en.wikipedia.org/wiki/List_of_Thanksgiving_television_specials)
- [List of United States Christmas television episodes](https://en.wikipedia.org/wiki/List_of_United_States_Christmas_television_episodes)
- [List of Halloween television specials](https://en.wikipedia.org/wiki/List_of_Halloween_television_specials)
- [List of St. Patrick's Day television specials](https://en.wikipedia.org/wiki/List_of_St._Patrick%27s_Day_television_specials)
- [List of Easter television episodes](https://en.wikipedia.org/wiki/List_of_Easter_television_episodes)
- [List of Valentine's Day television specials](https://en.wikipedia.org/wiki/List_of_Valentine%27s_Day_television_specials)

Code in this repository (the scraper and tagging scripts) is MIT licensed —
see `LICENSE`.
