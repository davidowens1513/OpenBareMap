# North American route wave release audit — 21 December 2026

## Scope

This release adds 19 independently downloadable route-corridor maps in three ordered route sets:

- North Country Trail: 13 maps from North Dakota to Vermont.
- Superior Hiking Trail: 2 maps from the southern terminus to the 270° Overlook.
- International Appalachian Trail: 4 maps from Katahdin Loop Road through Maine, New Brunswick and Québec to Cap Gaspé.

Every member name includes its position (`1/13`, `1/2` or `1/4`), every set has a main page and complete iOS, Android and Garmin packages, and member pages provide Main page, Start, Previous, Next and End navigation. Individual and combined bare GPX downloads preserve distinct mapped segments rather than drawing straight connectors across gaps.

## Route sources and treatment

The displayed routes expand pinned OpenStreetMap walking relations under ODbL. Scope, status and termini were checked against the [North Country Trail Association](https://northcountrytrail.org/the-trail/hike-resources/), [Superior Hiking Trail Association](https://superiorhiking.org/thru-hiking/), [IAT/SIA Council](https://iat-sia.org/the-trail/), [Maine IAT](https://www.maineiat.org/the-trail/maps-and-guides/), [Tourism New Brunswick](https://tourismnewbrunswick.ca/listing/international-appalachian-trail-tide-head-perth-andover) and [SIA Québec](https://www.sia-iat.com/).

The OSM relation labelled New Brunswick also contains the Maine approach. The released New Brunswick map deliberately retains only the roughly 290 km border-to-border component, while the Maine map uses the corresponding route geometry south of the international boundary. Québec is divided at the formal inland/coast relation boundary. No route connector is invented.

Each map carries 10 km of offline topographic coverage on both sides of every retained route line. The long North Country route is divided at state boundaries or stable internal geographic cuts; adjoining cut sections share their exact cut line.

## Cartographic and publication audits

- Named mountain features are audited from the locked OSM extract inside each corridor. The audit retains explicit zero results where applicable and rejects anonymous substitutes.
- Glacier and permanent-snow classes are enabled and audited on every map. All 19 locked corridors have explicit zero-feature results.
- Tracks, paths, hiking routes, contours, terrain, water names, boundaries and transport layers use the normal route-map presentation and preview key.
- Cuyahoga Valley, Gaspésie and Forillon park references appear only on the route and section pages that cross them.
- The release must update catalogue counts, README, route GPX manifests, map-set manifests, statistics, sitemap, previews, both websites and the Worldwide catalogue before publication.

## Build and publication

```sh
PYTHONPATH=work/python:scripts python3 scripts/build_north_american_route_wave.py --sources-only --jobs 2
PYTHONPATH=work/python:scripts python3 scripts/build_north_american_route_wave.py --resume --jobs 2
PYTHONPATH=work/python:scripts python3 scripts/stage_north_american_route_wave.py \
  --website-repo /Users/davidowens/Documents/ChatGPT/appsbyonzy.dev/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
```
