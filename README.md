[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/zenoonne/news-image-20261126/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/zenoonne/news-image-20261126/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)

# Thursday 26 November 2026 — in one image

A single newspaper front page that sums up **Thursday 26 November 2026**: 33
stories, every one an event of that day, laid out as a broadsheet with three
illustrated big features, ten illustrated medium features, a 20-item list, a
world map, a markets box, an hours timeline and a DATE CHECK panel.

The page is drawn entirely with Python + Pillow primitives (no photos, no
network), rendered at 1024×1024 and saved as `entry.png` (under 1 MiB).

## The 33 stories

**Big (3):** US unveils sweeping new tariffs on trading partners · Drone strike
in Kuwait kills two Italian Rheinmetall technicians (Iran blamed, denies) ·
Thanksgiving storm batters the US East Coast; Macy's parade postponed.

**Medium (10):** Trump tells Putin to "pull back" in Europe · Israeli strikes
kill Gaza's deputy education minister · EU leaders fail to agree a budget · De
Cos lined up as next ECB chief · Saudi says it hit 50 Houthi targets · Kim vows
to expand North Korea's nuclear arsenal · Zelensky warns of a big grid strike ·
Guilty verdict over the 2025 LNER train stabbings · Australia to keep 20% of
gas at home · India bowl first in the 2nd Test against New Zealand.

**Also (20):** China and Brazil hit back at US tariffs · Bitcoin tops $60,000 ·
oil rises as Iran claims ship mine strikes · FCC clears SpaceX for up to 1m
satellites · Eldridge-led group to buy Lukoil's foreign assets · China closes
18 golf courses · Guinea-Bissau delays elections to 2028 · 400 Bangladesh
garment factories shut · Bangkok oil-facility blast · tanker sinks off Ibiza ·
Beirut minibus shootout · Serbia sets election for 27 December · Brazil and
China trade in own currencies · Depardieu ordered to stand trial · Europa
League wins for Bournemouth and Milan · Davis Cup: Spain beat Austria · chess
title game 3 drawn · NFL Thanksgiving: Eagles edge Cowboys 39-38 · FDA
withdraws vaccine research findings · Steinmeier urges investment in Africa.

Story-by-story event dates and verifying outlets are in [`SOURCES.md`](SOURCES.md).
Other-day stories left off the page are listed there and in the DATE CHECK box.

## How to render

```bash
pip install pillow
python3 render.py            # writes ./entry.png and $MAKEFUN_OUTPUT_DIR/entry.png
# or just ship the committed image:
node main.ts                 # copies ./entry.png to $MAKEFUN_OUTPUT_DIR (or /output)
```

`render.py` is deterministic: two runs produce byte-identical PNGs. The world
map polygons live in `worldmap.py`.

MIT licensed. Made for [make.fun](https://make.fun/bounty/news-image-20261126).