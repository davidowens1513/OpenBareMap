# Maintaining regional editions

## Sorrento, Amalfi & Bay of Naples

This Italian edition covers the Sorrento Peninsula and Amalfi Coast through Salerno,
the Monti Lattari ridge, Capri, Ischia, Procida and Vivara. It also includes the
Naples and Pozzuoli ferry gateways, Pompeii and Vesuvius. The geographic bounds
are 13.82°–14.86° E and 40.49°–40.90° N.

The build uses the 22 November 2026 Geofabrik southern Italy extract and Copernicus
GLO-30 elevation. The edition has 20 m contours, hillshade, a WGS 84 / UTM 33N
grid, and mapped ferry lines. Its Garmin family ID is 4876.

```sh
export PYTHONPATH=work/python
edition=amalfi-bay-of-naples
output="work/$edition-release"
python3 scripts/run_full_region.py --region "$edition"
python3 scripts/build_app_distribution.py --regions "$edition" \
  --output "$output/kits" --catalog "$output/catalog.json"
python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
  --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview"
python3 scripts/stage_amalfi.py --website /path/to/AppsByOnzy-Website/site/index.html
```

## Rota Vicentina, High Atlas and Lycian Way

| Edition | Walking coverage | Garmin family |
| --- | --- | --- |
| Rota Vicentina | Fishermen’s Trail from São Torpes to Lagos, and the Historical Way from Santiago do Cacém to Cabo de São Vicente | 4880 |
| High Atlas & Toubkal | Imlil, Jbel Toubkal and its refuges, Asni, Ouirgane, Oukaïmeden, Tacheddirt and the upper Ourika valley | 4881 |
| Lycian Way | Ovacık to Geyikbayırı, with mapped variants and the approaches around Fethiye | 4882 |

The editions use the 22 November 2026 Geofabrik snapshots. Copernicus GLO-30
supplies terrain for 20 m contours and hillshade. For Morocco, the build uses
Latin names from OpenStreetMap when present and ICU transliteration for
Arabic names where a Latin counterpart is unavailable.

The Portugal and Türkiye editions use a 10 km buffer around the mapped
walking routes, clipped to the Geofabrik source outline where necessary.
The route source lock records the OSM relations, their versions, coverage
area and hashes. The Lycian variant network is longer than the main through
route. See [Rota Vicentina](https://rotavicentina.com/en/fishermens-trail/)
and the [Culture Routes Society](https://cultureroutesinturkey.com/the-lycian-way/books-maps-apps/)
for the operators’ current route information.

```sh
export PYTHONPATH=work/python
for edition in rota-vicentina lycian-way; do
  python3 scripts/prepare_trekking_corridors.py --region "$edition" || exit
done
for edition in rota-vicentina high-atlas-toubkal lycian-way; do
  output="work/$edition-release"
  python3 scripts/run_full_region.py --region "$edition" || exit
  python3 scripts/build_app_distribution.py --regions "$edition" \
    --output "$output/kits" --catalog "$output/catalog.json" || exit
  python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
    --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview" || exit
done
python3 scripts/stage_coast_and_atlas.py --website /path/to/AppsByOnzy-Website/site/index.html
```

Pass `--publish-assets` from the release checkout to verify R2 object hashes,
PMTiles byte ranges and the live catalogue before deploying the website.

## Cusco, Kilimanjaro and Fiordland

| Edition | Walking coverage | Grid | Garmin family |
| --- | --- | --- | --- |
| Cusco & the Inca Trail | Cusco, the Sacred Valley, the classic Inca Trail from Piscacucho (Km 82) to Machu Picchu and the Salkantay area | WGS 84 / UTM 18S | 4877 |
| Kilimanjaro | Moshi, main trekking routes and park gates, Uhuru Peak and Mawenzi | WGS 84 / UTM 37S | 4878 |
| Fiordland Great Walks | Milford, Routeburn and Kepler Tracks, Te Anau, Manapouri, Milford Sound / Piopiotahi, Glenorchy and Queenstown | NZGD2000 / New Zealand Transverse Mercator 2000 | 4879 |

The profiles use the 19 November 2026 Geofabrik OpenStreetMap snapshots for
Peru, Tanzania and New Zealand. Copernicus GLO-30 supplies elevation for 20 m
contours, hillshade and native Garmin DEM. Both permanent ice symbols are
enabled for mapped glaciers and permanent snowfields.

Use the [Peruvian protected areas authority’s Inca Trail description](https://visitaareasnaturales.sernanp.gob.pe/en/anps/historic-sanctuary-of-machupicchu/),
the [Kilimanjaro National Park guide](https://www.tanzaniaparks.go.tz/uploads/publications/en-1633175047-KI-ENG.pdf)
and the New Zealand Department of Conservation’s [Milford](https://www.doc.govt.nz/milfordtrack),
[Routeburn](https://www.doc.govt.nz/routeburntrack) and [Kepler](https://www.doc.govt.nz/keplertrack)
track guides to check the walking coverage.

```sh
export PYTHONPATH=work/python
for edition in cusco-inca-trail kilimanjaro fiordland; do
  output="work/$edition-release"
  python3 scripts/run_full_region.py --region "$edition" || exit
  python3 scripts/build_app_distribution.py --regions "$edition" \
    --output "$output/kits" --catalog "$output/catalog.json" || exit
  python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
    --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview" || exit
done
python3 scripts/stage_worldwide_trekking.py --website /path/to/AppsByOnzy-Website/site/index.html
```

Use `--cached-preview` with a verified earlier preview directory when the
PMTiles library download is unavailable. Pass `--worldwide-baseline` with a
complete Worldwide catalogue to stage a merged app catalogue for review.

From a network-enabled checkout, pass `--publish-assets` to verify the R2
downloads, PMTiles byte ranges and online catalogues. Deploy
`work/worldwide-trekking-publication/appsbyonzy-worldwide-trekking.zip` to
Cloudflare Pages after the checks pass.

## European walking editions

| Edition | Walking coverage | Geofabrik snapshot | Garmin family |
| --- | --- | --- | --- |
| Camino Francés | Saint-Jean-Pied-de-Port to Santiago de Compostela, with a 10 km buffer on each side of the main route | 22 November 2026 | 4874 |
| Cinque Terre & Portofino | Camogli, Portofino, Sestri Levante, Levanto, the five Cinque Terre villages, La Spezia and Portovenere | 4 November 2026 | 4875 |

The Camino footprint uses the FEAACS stages published by Spain's IGN from
Puente la Reina to Santiago and the OpenStreetMap-derived Open Pilgrimages
alignment from Saint-Jean-Pied-de-Port to Puente la Reina. The source lock
records the source URLs, attribution, hashes and processing. The verified
main alignment is approximately 765 km. Its ETRS89 / UTM 30N buffer is
10,000 metres and covers about 14,100 km². The build clips the elevation,
grid and basemap selection to the corridor and includes an offline map mask
and a line identifying the main Camino. Garmin's rectangular tiles may
include padding at the boundary.

The two editions use Copernicus GLO-30 for 20 m contours and hillshade.
The Ligurian edition reuses the pinned full Nord-Ovest extract and retains
the coastal and inland path network.

```sh
export PYTHONPATH=work/python
python3 scripts/prepare_camino_frances.py
for edition in camino-frances cinque-terre; do
  output="work/$edition-release"
  python3 scripts/run_full_region.py --region "$edition" || exit
  python3 scripts/build_app_distribution.py --regions "$edition" \
    --output "$output/kits" --catalog "$output/catalog.json" || exit
  python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
    --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview" || exit
done
python3 scripts/stage_european_walks.py --website /path/to/AppsByOnzy-Website/site/index.html
```

Publish the R2 assets and verify byte-range access before deploying the Pages
archive or promoting the app and preview catalogues.

### Camino Portugués, Camino del Norte and Azores

| Edition | Coverage | Garmin family |
| --- | --- | --- |
| Camino Portugués | Porto to Santiago de Compostela on the Central and Coastal routes, with 10 km on either side of both alignments | 4883 |
| Camino del Norte | Irún to Arzúa, then the shared Camino Francés approach to Santiago, with 10 km on either side | 4884 |
| Azores | All nine islands in one download | 4885 |

The two Caminos use Open Pilgrimages 1.13.0 alignments. The Portuguese
Coastal route uses IGN and FEAACS stages in Galicia and joins the Central
route near Redondela. The walking overlay breaks at the Minho crossing
near Caminha while the map coverage is continuous. The Northern route
uses the accepted Camino Francés geometry between Arzúa and Santiago.
Each edition records its route and footprint checksums in
`boundary-source.json`.

The Azores uses the dedicated Geofabrik extract and PTRA08 / UTM 26N.
Azores 2.0.1 covers São Miguel, Santa Maria, Terceira, Graciosa, São Jorge,
Pico, Faial, Flores and Corvo. Four offshore-buffered polygons cover the
full coastline of the nine islands. The three editions use 22 November
2026 OSM snapshots, Copernicus GLO-30 and 20 m contours.

```sh
export PYTHONPATH=work/python
python3 scripts/prepare_iberian_caminos.py
for edition in camino-portugues camino-del-norte; do
  output="work/$edition-release"
  python3 scripts/run_full_region.py --region "$edition" || exit
  python3 scripts/build_app_distribution.py --regions "$edition" \
    --output "$output/kits" --catalog "$output/catalog.json" || exit
  python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
    --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview" || exit
done
```

For Azores 2.0.1, use the checked-in Azores profile and footprint, and use
an isolated checkout with empty Azores build and package directories
when rebuilding. After the regional build and validation, package and
stage the release using the existing catalogue and website checkouts.

```sh
export PYTHONPATH=work/python
edition=azores
output="work/$edition-release"
python3 scripts/run_full_region.py --region "$edition"
python3 scripts/build_app_distribution.py --regions "$edition" \
  --output "$output/kits" --catalog "$output/catalog.json"
python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
  --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.1/preview"
python3 scripts/stage_azores_update.py \
  --website-repo /path/to/AppsByOnzy-Website --worldwide-repo /path/to/BareGPS-Worldwide
```

## Balkans walking editions

| Edition | Coverage | OSM snapshot | Garmin family |
| --- | --- | --- | --- |
| Peaks of the Balkans | Albania, Montenegro and Kosovo around the full cross-border circuit | 22 November 2026 | 4886 |
| Durmitor | Žabljak, Black Lake, Bobotov Kuk, Sedlo and the Tara Canyon bridge | 22 November 2026 | 4887 |
| Zagori & Vikos Gorge | Zagori villages, Vikos Gorge, Tymfi and the upper Aoos valley | 17 November 2026 | 4888 |
| Mount Olympus | Litochoro, Enipeas Gorge, Prionia, Mytikas and refuge approaches | 17 November 2026 | 4889 |
| Menalon Trail | The eight mapped stages from Stemnitsa to Lagkadia and the Lousios Gorge | 17 November 2026 | 4890 |

All five editions use ETRS89 / UTM 34N, Copernicus GLO-30 and
20 m contours. They share cached OSM and terrain sources and have
separate iOS, Android, Garmin and web preview packages. Peaks of
the Balkans merges all three extracts with complete feature references.
The website groups the five editions with the existing Lycian Way.

```sh
export PYTHONPATH=work/python
python3 scripts/prepare_balkans_editions.py
for edition in peaks-of-the-balkans durmitor zagori-vikos-gorge mount-olympus menalon-trail; do
  output="work/$edition-release"
  python3 scripts/run_full_region.py --region "$edition" || exit
  python3 scripts/build_app_distribution.py --regions "$edition" \
    --output "$output/kits" --catalog "$output/catalog.json" || exit
  python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
    --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview" || exit
done
python3 scripts/stage_balkans_editions.py --website /path/to/AppsByOnzy-Website/site/index.html
```

## Eight-map November 2026 release

This release adds eight independent `2.0.0` editions: Gran Sasso, Northern Drakensberg, Cape Peninsula, Mount Rainier, Vancouver Island West Coast Trail, Garibaldi & Whistler, Cotopaxi & Quilotoa and Aconcagua. Garmin family IDs are `4891` through `4898`; mobile resources use storage revision `r3`, and Garmin packages use revision `2.0.0-r1`.

Generate the profiles, then build and validate each region:

```sh
PYTHONPATH=work/python python3 scripts/prepare_eight_map_release.py
for region in gran-sasso northern-drakensberg cape-peninsula mount-rainier \
  vancouver-island-west-coast-trail garibaldi-whistler cotopaxi-quilotoa aconcagua; do
  PYTHONPATH=work/python python3 scripts/run_full_region.py --region "$region"
done
```

Build the app integration bundles and previews under `work/<region>-release`, then stage both catalogues and the website from clean OpenBareMap, BareGPS Worldwide and AppsByOnzy Website checkouts:

```sh
PYTHONPATH=work/python python3 scripts/stage_eight_map_release.py \
  --website-repo ../AppsByOnzy-Website \
  --worldwide ../BareGPS-Worldwide/Distribution/worldwide-catalog-v1.json
```

The staging command requires all eight completed `validation.json` records with Ireland preservation checks. It merges these editions into the catalogue baseline and stages both sites. Follow the collection publishing steps below.

Gran Sasso, Mount Rainier, Garibaldi & Whistler, Cotopaxi & Quilotoa and Aconcagua were checked for permanent ice. Gran Sasso contains two OpenStreetMap glacier polygons and no current permanent-snow polygon; the map nevertheless includes distinct glacier and permanent-snow styling and legend entries. Mount Rainier, Garibaldi & Whistler, Cotopaxi & Quilotoa and Aconcagua contain 34, 181, 2 and 242 glacier polygons respectively. The other three source extracts contain no glacier or permanent-snow polygons.

## Nine-map 27 November 2026 release

This release adds nine independent `2.0.0` editions with Garmin family IDs `4899` through `4907`: North Cascades, White Mountains, San Juan Mountains, Aoraki / Mount Cook & Westland, Upper Svaneti, Jordan Trail – Dana, Petra & Wadi Rum, Cordillera Blanca, Cordillera Huayhuash and Cerro Castillo. All use Copernicus GLO-30 for the published terrain footprint, 20 m contours, mobile storage revision `r3` and Garmin revision `2.0.0-r1`. Upper Svaneti uses Mapzen only for two padding cells outside the published footprint.

Generate the profiles and specialist inputs, then run the normal regional build:

```sh
PYTHONPATH=work/python python3 scripts/prepare_nine_map_release.py
PYTHONPATH=work/python python3 scripts/prepare_trekking_corridors.py \
  --region jordan-trail-dana-petra-wadi-rum
PYTHONPATH=work/python python3 scripts/fetch_inaigem_glaciers.py \
  --region cordillera-blanca
PYTHONPATH=work/python python3 scripts/fetch_inaigem_glaciers.py \
  --region cordillera-huayhuash
PYTHONPATH=work/python python3 scripts/prepare_chile_glaciers.py \
  --region cerro-castillo
for region in north-cascades white-mountains san-juan-mountains \
  aoraki-mount-cook-westland upper-svaneti \
  jordan-trail-dana-petra-wadi-rum cordillera-blanca \
  cordillera-huayhuash cerro-castillo; do
  PYTHONPATH=work/python python3 scripts/run_full_region.py --region "$region" || exit
done
```

The permanent-ice audit distinguishes glaciers from permanent snowfields and excludes temporary snow. North Cascades, San Juan Mountains, Aoraki / Mount Cook & Westland and Upper Svaneti contain 575, 4, 690 and 269 OSM glacier features respectively. The current INAIGEM 2026 layer supplies Cordillera Blanca with 1,819 source polygons grouped into 495 official glacier identifiers (404.24498249 km²), and Cordillera Huayhuash with 392 source polygons grouped into 83 identifiers (48.12673235 km²); seven Huayhuash rock glaciers are excluded. The historical figure of 722 for Cordillera Blanca is the 1970 Hidrandina inventory, not the current map feature count. Chile DGA’s Inventario Público de Glaciares 2022 v2 supplies 503 Cerro Castillo glacier bodies (98.48910007 km²); 19 rock glaciers are excluded. The source locks record service/archive checksums, selection rules, dates, area totals and attribution.

The Jordan corridor follows 12 pinned OSM relations from Dana to Wadi Rum, checked against the Jordan Trail Association’s official section names and endpoints. Its area-page coverage diagram includes the through-route. Build each edition’s app kits and preview under `work/<region>-release`, then stage the merged catalogues and both websites:

```sh
PYTHONPATH=work/python python3 scripts/stage_nine_map_release.py \
  --website-repo ../AppsByOnzy-Website \
  --worldwide ../BareGPS-Worldwide/Distribution/worldwide-catalog-v1.json
```

## Northern Japan Alps, Tasmania and US national parks collection

This collection defines five new version `2.0.0` editions with Garmin family IDs
`4908` through `4912`. The profiles use Copernicus GLO-30 and 20 m contours.

| Edition | Coverage check |
| --- | --- |
| Northern Japan Alps | Hakuba, Tateyama and Mount Tsurugi, Kamikochi, Yari–Hotaka and Norikura. |
| Cradle Mountain & the Overland Track | Ronny Creek to Narcissus Hut, plus the lakeside continuation and Cynthia Bay. |
| Sequoia & Kings Canyon | Both national parks, their principal entrances, Mineral King and the Mount Whitney approach. |
| Shenandoah | Front Royal to Rockfish Gap, including the in-park Appalachian Trail, Skyline Drive and Old Rag. |
| Tasman Peninsula & Three Capes Track | Denmans Cove to Fortescue Bay, including Cape Pillar and Cape Hauy, plus Port Arthur and the separate Cape Raoul walk. |

Check the full track or park footprints against the visitor maps from
[Japan Ministry of the Environment](https://www.env.go.jp/park/content/000216358.pdf),
[Tasmania Parks and Wildlife Service](https://parks.tas.gov.au/explore-our-parks/cradle-mountain/overland-track/overland-track-walk-notes),
[Three Capes Track](https://parks.tas.gov.au/explore-our-parks/tasman-national-park/three-capes-track),
[Sequoia and Kings Canyon](https://www.nps.gov/seki/planyourvisit/maps.htm) and
[Shenandoah](https://www.nps.gov/shen/planyourvisit/driving-skyline-drive.htm).

Review glacier and permanent-snowfield counts separately for each locked source.
Check mapped ice in the Northern Japan Alps and Sequoia & Kings Canyon against
[Hida Mountains glacier research](https://www.jstage.jst.go.jp/article/grj/91/1/91_910103/_article/-char/en)
and [National Park Service glacier information](https://www.nps.gov/seki/glaciers.htm).
Cross-check the two US footprints against the
[glacier and perennial snowfield inventory](https://pubs.usgs.gov/publication/70249503).
The first Sequoia & Kings Canyon build had 109 OpenStreetMap glacier polygons,
of which 91 were tagged as derived from the National Hydrography Dataset.
The [US Forest Service polygon service](https://apps.fs.usda.gov/fsgisx02/rest/services/wo_nfs_gstc/WO_OSC_Glaciers/MapServer/2)
returned 29 glacier outlines and no perennial snowfield outlines within the
edition bounds. Nineteen inventory polygons intersected an OpenStreetMap
outline. The inventory subset uses 2013–2014 imagery and excludes features
smaller than 0.01 km². The reviewed edition uses the inventory polygons for
its ice layer and retains the existing basemap source, topography, grid and
hillshade. The inventory's coverage and imagery dates limit what the ice
layer can show.

The Northern Japan Alps source contained 25 glacier-tagged polygons after
excluding seasonal ice. The reviewed layer retains eight OpenStreetMap
outlines matched to measured glaciers and uses the permanent-snowfield
symbol for Hakuba Daisekkei and Tsurugisawa. The published studies also
identify glaciers at Shakushizawa and Shiroumazawa. The source extract had
no outline that could be confidently matched to either, so they are omitted
from this edition. The two Tasmania footprints and Shenandoah yielded zero
glacier and permanent snowfield polygons in their locked extracts.

`scripts/prepare_five_map_ice.py` records the classifications and reviewed
inputs. `scripts/prepare_japanese_glyphs.py` selects the Noto Sans CJK JP
ranges used by the Japanese basemap. The mobile packages and preview include
the selected glyphs and their SIL Open Font License. Garmin binary inspection
checks the English place label Hakuba; hardware label rendering still needs
verification.

```sh
export PYTHONPATH=work/python
python3 scripts/prepare_five_map_release.py
for edition in northern-japan-alps cradle-mountain-overland-track \
  us-sequoia-kings-canyon us-shenandoah tasman-peninsula-three-capes; do
  output="work/$edition-release"
  python3 scripts/run_full_region.py --region "$edition" || exit
  python3 scripts/build_app_distribution.py --regions "$edition" \
    --output "$output/kits" --catalog "$output/catalog.json" || exit
  python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
    --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview" || exit
done

python3 scripts/stage_five_map_release.py \
  --website-repo ../AppsByOnzy-Website \
  --worldwide ../BareGPS-Worldwide/Distribution/worldwide-catalog-v1.json
```

## Tongariro and seven walking areas

The next collection adds eight editions to the 81-map catalogue. The coverage
below defines the first build footprints. Check the actual trails, endpoints and
access points against the source maps before approving the release.

| Edition | Coverage review | OSM snapshot |
| --- | --- | --- |
| Tongariro National Park | [Alpine Crossing](https://www.doc.govt.nz/tongariroalpinecrossing), [Northern Circuit](https://www.doc.govt.nz/tongarironortherncircuit), and the [Ruapehu Round the Mountain Track](https://www.doc.govt.nz/roundthemountain) | New Zealand, 19 November 2026 |
| Saxon & Bohemian Switzerland | Both national parks and the [Schmilka–Hřensko cross-border area](https://nationalpark-saechsische-schweiz.de/en/cross-border-activities), including the Elbe, Bastei, Pravčická brána and Tisá | Saxony and Czechia, 27 November 2026 |
| Hornstrandir & Drangajökull | [Hornstrandir trails](https://www.ust.is/english/visiting-iceland/protected-areas/westfjords/hornstrandir/hiking-trails/), ferry access from Ísafjörður and the glacier immediately south of the reserve | Iceland, 21 November 2026 |
| Abel Tasman Coast Track | [DOC Coast Track](https://www.doc.govt.nz/parks-and-recreation/places-to-go/nelson-tasman/places/abel-tasman-national-park/things-to-do/tracks/abel-tasman-coast-track/) from Mārahau to Wainui, including the water-taxi landings | New Zealand, 19 November 2026 |
| Blue Mountains & Grand Cliff Top Walk | Glenbrook to Mount Victoria, with the [Grand Cliff Top Walk](https://www.nationalparks.nsw.gov.au/things-to-do/experiences/grand-cliff-top-walk), Jamison, Grose and Megalong valleys | New South Wales, 27 November 2026 |
| Larapinta Trail | [All 12 trail sections](https://nt.gov.au/parks/find-a-park/tjoritja-west-macdonnell-national-park/larapinta-trail/sections-of-the-larapinta-trail), Alice Springs Telegraph Station to Mount Sonder, with road access and trailheads | Northern Territory, 27 November 2026 |
| Chianti Hills & Via Romea Sanese | [All four Florence–Siena stages](https://www.visittuscany.com/en/itineraries/via-romea-sanese/), and the walking country around Greve, Radda, Castellina and Gaiole | Central Italy, 27 November 2026 |
| Manaslu Circuit | The Arughat and Soti Khola approaches via Machhakhola, Samagaon and Larkya La to Dharapani in the [Manaslu Conservation Area](https://ntb.gov.np/manaslu-conservation-area) | Nepal, 22 November 2026 |

Before accepting the map layers, compare glacier and permanent snowfield
classes around Ruapehu, Drangajökull and Manaslu with independent inventories.
References include the [Ruapehu glacier survey](https://www.doc.govt.nz/documents/science-and-technical/SRIR24.pdf),
[Iceland IS 50V](https://www.natt.is/en/resources/geospatial-data/base-map-data),
[ICIMOD Nepal glaciers](https://geoapps.icimod.org/glacier/nepalglacier/) and the
[Randolph Glacier Inventory](https://rgidata.org/). Record imagery dates and
review separately where the source inventory distinguishes permanent snow.
The Ruapehu extract has 26 glacier polygons and the Hornstrandir extract has
three. Each had zero mapped permanent snowfields. More than 99% of the mapped
glacier area in each footprint overlaps the historical RGI 6.0 outlines.
These editions retain the OpenStreetMap outlines and use the historical
inventory for comparison.

The Manaslu extract has 558 OSM glacier polygons covering 508.8 km² within the
edition footprint. The historical RGI 6.0 outlines overlap 387.2 km². The
ICIMOD 2020 layer contributes 417 outlines to the comparison and overlaps
436.1 km², about 86% of the mapped OSM glacier area. The 94 OSM outlines
with at most 100 m² of individual overlap cover 8.5 km² in total. The edition
retains the dated OSM geometry and uses both inventories as references.
Within 5 km of the Larkya La map anchor, OSM and ICIMOD show 24.7 km² and
24.1 km² of glacier area respectively, with 20.0 km² in common.
In that same area the mapped Manaslu Circuit intersects 465 m of OSM-only
glacier geometry. Its mapped line has no intersection with the ICIMOD outlines
there. These are intersections in the source data.
The locked OSM extract has zero features tagged as permanent snowfields.
The reference layers inventory glaciers, so the comparison leaves permanent
snowfield coverage unverified independently.

Check Czech and Māori labels in the mobile archive and preview, and verify the
Latin label preparation for Manaslu. Review the coastline, landings and any
ferry approaches in Hornstrandir and Abel Tasman. Check the Larapinta and Via
Romea Sanese stage endpoints individually and compare the Manaslu pass and
approach tracks with the published itinerary.

Use `scripts/prepare_next_walking_maps.py` for the regional profiles and
`scripts/stage_next_walking_maps.py` with the collection workflow below.

### Camino Primitivo

The map follows the main route from Oviedo/Uviéu to Melide via Pola de
Allande and Lugo, then uses the accepted Camino Francés alignment from
Melide to Santiago de Compostela. The Hospitales variant has its own
overlay. The 10 km corridor covers both alignments and also contains the
A Pobra de Burón and Porta de Santiago alternatives in the Spain extract.
The route uses ETRS89 / UTM 29N and Garmin family 4921.

The route stage relations, cutline and source hashes are recorded in
[boundary-source.json](../regions/camino-primitivo/boundary-source.json).
Compare stages against [Turismo Asturias](https://www.turismoasturias.es/documents/39908/2503751/CaminoSantiago_ES.pdf/e3048e60-2cb9-2b39-a441-055f4f2287b7)
and the [Xunta de Galicia](https://www.caminodesantiago.gal/documents/17639/885417/Camino%20Primitivo?version=1.3).
Reuse the pinned Spain extract, its checksum, the Geofabrik outline and
the Copernicus source cache from Camino del Norte.

The clipped snapshot has zero glacier polygons and zero permanent
snowfield polygons. The [Iberian glacier review](https://doi.org/10.1016/j.earscirev.2019.03.006)
places active glaciers in the Pyrenees, outside this footprint.

```sh
export PYTHONPATH=work/python
python3 scripts/prepare_camino_primitivo.py
python3 scripts/run_full_region.py --region camino-primitivo
python3 scripts/build_app_distribution.py --regions camino-primitivo \
  --output work/camino-primitivo-release/kits --catalog work/camino-primitivo-release/catalog.json
python3 scripts/build_web_previews.py --regions camino-primitivo \
  --output work/camino-primitivo-release/preview \
  --cached-preview work/camino-frances-release/preview \
  --origin https://downloads.appsbyonzy.dev/OpenBareMap/camino-primitivo/2.0.0/preview
```

Use `scripts/stage_camino_primitivo.py` for preflight, staging and publication.
When committing and pushing in GitHub Desktop, pass `--git-with-desktop`
with `--publish-release`. The published catalogue is imported into the
Worldwide checkout ready for review in GitHub Desktop.

### Réunion and seven worldwide walking editions

The eight editions use the regional build workflow and Garmin families
4922–4929. Each has its own OpenStreetMap and Copernicus DEM source locks.
Heaphy reuses the checked 19 November 2026 New Zealand snapshot. The other
editions use Geofabrik's 29 November 2026 snapshots.

| Edition | Coverage review |
| --- | --- |
| Réunion | Whole island, the three cirques, GR R1, GR R2 and GR R3, and the volcano trailheads. [Réunion Tourism](https://en.reunion.fr/discover/hiking-on-reunion-island-explore-the-islands-footpaths/) |
| Gros Morne National Park | Western Brook Pond and its access, Long Range Traverse, Gros Morne Mountain trailhead, Tablelands, Green Gardens and Trout River. [Parks Canada](https://www.parks.canada.ca/pn-np/nl/grosmorne/activ/experiences/arriere-pays-backcountry/longrange) |
| Chapada Diamantina | Vale do Pati and its Guiné, Capão and Andaraí approaches, Lençóis, Palmeiras, Mucugê and the Ibicoara waterfall approaches. [ICMBio](https://www.gov.br/icmbio/pt-br/centrais-de-conteudo/travessias-uma-aventura-pelos-parques-nacionais-do-brasil-pdf) |
| Northern Kungsleden | Abisko to the Nikkaluokta approach via the chain of huts and Kebnekaise, extending south via Vakkotavare to Saltoluokta. [Swedish Tourist Association](https://www.swedishtouristassociation.com/trails/signature-trail-kungsleden-abisko/) |
| Kumano Kodo | Kii Peninsula routes including Nakahechi, Kohechi, Iseji, Ohechi and Ōmine Okugakemichi, and the three grand shrines. [Tanabe City Kumano Tourism Bureau](https://www.tb-kumano.jp/en/kumano-kodo/) |
| Grampians (Gariwerd) | Mount Zero to Dunkeld on the Grampians Peaks Trail, including Halls Gap and the main park approaches. [Parks Victoria](https://www.parks.vic.gov.au/places-to-see/parks/grampians-national-park/things-to-do/grampians-peaks-trail/the-full-grampians-peaks-trail) |
| Heaphy Track & Northwest Kahurangi | Brown Hut to Kōhaihai, both road approaches, Karamea, Golden Bay and the Cobb Valley. [New Zealand Department of Conservation](https://www.doc.govt.nz/parks-and-recreation/places-to-go/nelson-tasman/places/kahurangi-national-park/things-to-do/tracks/heaphy-track) |
| Rila Mountains | Musala and the Borovets approach, Panichishte and the Seven Rila Lakes, Malyovitsa, Rila Monastery, Ribni Lakes and Belmeken. [Rila National Park](https://rilanationalpark.bg/en/) |

Use `scripts/prepare_worldwide_walking_batch.py` for the regional profiles and
`scripts/stage_worldwide_walking_batch.py` for preflight, staging and publication.
Kumano Kodo uses the pinned Japanese Noto Sans CJK JP fallback. Rila includes
regional Cyrillic glyphs in all three Open Sans weights.

The [Northern Kungsleden ice review](../regions/northern-kungsleden/ice-review.json)
compares the 637 mapped glacier polygons with the historical Randolph Glacier
Inventory 7.0 Scandinavia outlines. Of the 52 inventory features over 1 km²
inside the footprint, 51 overlap the mapped ice by at least half. The source
snapshot contains zero features classified as permanent snowfields. The glacier
inventory provides no independent permanent-snowfield counts.

The [Rila ice review](../regions/rila-bulgaria/ice-review.json) records six
OpenStreetMap polygons excluded from the permanent-ice layers. Published field
observations identify seasonal snow patches in Rila. The two Bulgarian
microglaciers documented in those studies are in the Pirin Mountains.

### Western Europe walking editions

| Edition | Coverage checked | Garmin family |
| --- | --- | --- |
| Camino Inglés | Ferrol and A Coruña to Santiago via Bruma and Sigüeiro. [Turismo de Galicia stages](https://abertos.xunta.gal/catalogo/cultura-ocio-deporte/-/dataset/0049/ruta-camino-ingles) | 4942 |
| Camino de Invierno | Ponferrada, Las Médulas, the Sil valley, Monforte de Lemos and A Laxe, then the shared Camino Sanabrés approach to Santiago. [DGT route guide](https://caminodesantiago.dgt.es/caminos/camino-de-invierno/) | 4943 |
| Serra da Estrela | Torre, the Zêzere glacial valley, Manteigas, Seia and Covilhã. [ICNF natural park](https://www.icnf.pt/conservacao/rnapareasprotegidas/parquesnaturais/pnserradaestrela) | 4944 |
| Montserrat & Sant Llorenç del Munt | Montserrat and Sant Llorenç del Munt i l’Obac, including Sant Jeroni, La Mola, Montcau and the walking links. [Montserrat park](https://www.turismobaixllobregat.cat/en/get-organised/nature/parc-natural-de-la-muntanya-de-montserrat) · [Sant Llorenç park access](https://parcs.diba.cat/en/web/santllorenc/com-s-hi-arriba) | 4945 |
| Vosges & Hautes Chaumes | Main High Vosges crest and high pastures, including the Route des Crêtes, Lac Blanc, the Hohneck, Grand Ballon and Ballon d’Alsace. [Visit Grand Est](https://visitgrandest.fr/en/lieux/route-des-cretes/) | 4946 |

Both Camino editions use a 10 km corridor around the connected OSM route
network. Their boundary-source records pin the route relations and Spain
extract, including the shared Sanabrés section used by the Invierno edition.
The four Iberian editions use the pinned 22 November 2026 Spain and Portugal
snapshots. The Vosges combines the 29 November Alsace, Lorraine and
Franche-Comté extracts. All five use Copernicus GLO-30 and 20 m contours.

The map extents contain the complete mapped boundaries of the three Iberian
natural parks and the Vosges reserves of Rothenbach and Tanet–Gazon-du-Faing.
The [University of Lisbon's Serra da Estrela glaciation study](https://researchportal.ulisboa.pt/en/publications/the-glaciers-of-serra-da-estrela-3/)
and the [École normale supérieure's Vosges glaciation review](https://geographie.ens.psl.eu/Glaciers-et-glaciations-des-Vosges.html)
describe the past glaciers that shaped these landscapes. Each edition's
validation record reports glaciers and permanent snowfields separately.

Use `scripts/prepare_western_europe_walking.py` to prepare profiles,
`scripts/build_western_europe_walking.py` to lock sources and build,
and `scripts/stage_western_europe_walking.py` to stage the collection. After
fetching current `main` in GitHub Desktop, `--check-network --sources-only`
on the build script checks Geofabrik and authenticated R2 and Pages, then
locks inputs. Use separate website and Worldwide release checkouts and the
website publisher for Pages and download stats after publication approval.

#### Camino Sanabrés

The Camino Sanabrés edition covers the complete route from Granja de Moreruela
to Santiago de Compostela with a 10 km corridor. It contains both the Laza and
Verín/Monterrei variants described by Turismo de Galicia. The displayed route
uses pinned OpenStreetMap relations 2164353, 2164354 and 7542876. A 106 m break
at the ZA-106/N-525 junction near Lubián is joined using the recorded accessible
OSM ways, while the Verín relation meets the shared route at Pereiras.

The combined network contains about 533 km of distinct mapped linework because
it includes both variants and mapped branches; this is not the end-to-end
walking distance. The published Castilla y León guide gives 373.3 km from
Granja de Moreruela to Santiago. The footprint covers about 7,325 km² and uses
the pinned 22 November 2026 Spain extract, Copernicus GLO-30, 20 m contours and
ETRS89 / UTM 29N. Its Garmin family ID is 4968.

```sh
export PYTHONPATH=work/python:scripts
python3 scripts/prepare_camino_sanabres.py
python3 scripts/build_camino_sanabres.py
python3 scripts/stage_camino_sanabres.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide-Release
```

Review the two separately named route overlays, the Lubián join, the Pereiras
meeting point and all platform packages before publication. Publication still
requires the normal approval, live-catalogue backup and post-release device
checks.

#### Appalachian Trail

The Appalachian Trail collection is divided into eight route-based editions.
The labels deliberately keep the collection order visible in every catalogue:

| Edition | Route | OSM line | 10 km corridor | Garmin family |
| --- | --- | ---: | ---: | ---: |
| Appalachian Trail 1/8 Springer Mountain–Davenport Gap | Springer Mountain to Davenport Gap, including the separately named Appalachian Approach Trail | 374.7 km | 5,479.0 km² | 4969 |
| Appalachian Trail 2/8 Davenport Gap–Damascus | Davenport Gap to Damascus | 346.1 km | 4,357.8 km² | 4970 |
| Appalachian Trail 3/8 Damascus–Daleville | Damascus to Daleville | 431.9 km | 5,668.6 km² | 4971 |
| Appalachian Trail 4/8 Daleville–Harpers Ferry | Daleville to Harpers Ferry | 467.4 km | 6,781.5 km² | 4972 |
| Appalachian Trail 5/8 Harpers Ferry–Delaware Water Gap | Harpers Ferry to Delaware Water Gap | 424.4 km | 7,163.8 km² | 4973 |
| Appalachian Trail 6/8 Delaware Water Gap–North Adams | Delaware Water Gap to North Adams | 466.2 km | 6,948.7 km² | 4974 |
| Appalachian Trail 7/8 North Adams–Gorham | North Adams to Gorham | 449.2 km | 6,852.4 km² | 4975 |
| Appalachian Trail 8/8 Gorham–Katahdin | Gorham to Katahdin | 434.2 km | 6,531.1 km² | 4976 |

The pinned route snapshot expands OpenStreetMap superroute 156553 and its 12
ordered state or state-pair relations. The audit requires every relation to be
one unbranched line and every adjacent relation to share its endpoint. The
result is one continuous 3,394.2 km mapped line. This is the horizontal OSM
geometry length, not the Appalachian Trail Conservancy's official 2027 walking
mileage of 2,198.6 miles. The New Jersey/New York relation's `alternative`
members are excluded from the highlighted official line. The Georgia
relation's `approach` members are retained as a separately named access route.

Temporary closures and detours change independently of the permanent route.
The provenance for every edition links to the current ATC updates and does not
silently replace the official A.T. alignment with a temporary route. Recheck
the Nolichucky River, Virginia Creeper Trail and Great Gulf notices immediately
before staging or publication.

```sh
export PYTHONPATH=work/python:scripts
python3 scripts/acquire_appalachian_trail.py
python3 scripts/prepare_appalachian_trail.py
python3 scripts/build_appalachian_trail.py --sources-only
python3 scripts/build_appalachian_trail.py
python3 scripts/stage_appalachian_trail.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide-Release
```

Review every shared split point, the Approach Trail distinction, the complete
on-map line and all eight coverage graphics before publication. Maps 1, 4 and
7 intentionally overlap the existing Great Smoky Mountains, Shenandoah and
White Mountains area editions.

#### Pacific Crest Trail

The Pacific Crest Trail collection is divided into ten route-based editions.
Each edition includes the highlighted trail line and a 10 km surrounding
corridor. The labels keep the south-to-north collection order visible in every
catalogue:

| Edition | Route | PCTA line | 10 km corridor | Garmin family |
| --- | --- | ---: | ---: | ---: |
| Pacific Crest Trail 1/10 Campo–Cajon Pass | Mexican border at Campo to Cajon Pass | 541.3 km | 6,415.3 km² | 4977 |
| Pacific Crest Trail 2/10 Cajon Pass–Walker Pass | Cajon Pass to Walker Pass | 497.0 km | 6,064.4 km² | 4978 |
| Pacific Crest Trail 3/10 Walker Pass–Tuolumne Meadows | Walker Pass to Tuolumne Meadows | 477.5 km | 6,849.9 km² | 4979 |
| Pacific Crest Trail 4/10 Tuolumne Meadows–Donner Summit | Tuolumne Meadows to Donner Summit | 339.6 km | 4,635.9 km² | 4980 |
| Pacific Crest Trail 5/10 Donner Summit–Burney Falls | Donner Summit to Burney Falls | 427.6 km | 5,848.2 km² | 4981 |
| Pacific Crest Trail 6/10 Burney Falls–Ashland | Burney Falls to Ashland | 482.6 km | 6,388.0 km² | 4982 |
| Pacific Crest Trail 7/10 Ashland–Willamette Pass | Ashland to Willamette Pass | 305.0 km | 4,730.8 km² | 4983 |
| Pacific Crest Trail 8/10 Willamette Pass–Cascade Locks | Willamette Pass to Cascade Locks | 387.7 km | 5,701.4 km² | 4984 |
| Pacific Crest Trail 9/10 Cascade Locks–Snoqualmie Pass | Cascade Locks to Snoqualmie Pass | 396.9 km | 5,431.5 km² | 4985 |
| Pacific Crest Trail 10/10 Snoqualmie Pass–Canada Border | Snoqualmie Pass to Monument 78 on the Canadian border | 417.2 km | 4,938.7 km² | 4986 |

The displayed route is the Pacific Crest Trail Association's 2026 centerline,
licensed CC BY 4.0 and pinned with its ArcGIS layer metadata and checksums. It
forms one continuous 4,272.4 km line from Campo to Monument 78. The Canadian
connector to Manning Park is outside the PCT and is deliberately excluded.
The line length is calculated from the published geometry and is not a claim
about the current official walking mileage.

For an independent topology check, the source lock also pins OpenStreetMap
superroute 1225378 and its 29 child relations. The audit requires each child
relation to form a connected line. It records the known large member-order gap
in Section G rather than using the OSM relation as the published route.
Temporary closures and detours are not silently substituted into the permanent
line; recheck the PCTA closure service immediately before publication.

```sh
export PYTHONPATH=work/python:scripts
python3 scripts/acquire_pacific_crest_trail.py
python3 scripts/prepare_pacific_crest_trail.py
python3 scripts/build_pacific_crest_trail.py --sources-only
python3 scripts/build_pacific_crest_trail.py
python3 scripts/stage_pacific_crest_trail.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide-Release
```

Review every shared split point, the complete on-map line, all ten coverage
graphics and the Campo and Monument 78 endpoints before publication. These
route corridors intentionally overlap some existing Sierra Nevada, Cascade and
national-park area editions; the overlap is useful rather than an error because
the editions serve different trip-planning purposes.

#### John Muir Trail

The John Muir Trail is one complete route-based edition rather than a split
collection. Its 10 km corridor runs from Happy Isles in Yosemite Valley to the
summit of Mount Whitney:

| Edition | Route | Mapped line | 10 km corridor | Garmin family |
| --- | --- | ---: | ---: | ---: |
| John Muir Trail | Happy Isles to Mount Whitney summit | 340.3 km | 4,960.0 km² | 4987 |

The highlighted route is derived from the National Park Service's public
modern John Muir Trail ArcGIS item, pinned with the item and layer metadata and
checksums. NPS publishes the geometry as touching line parts rather than one
ordered line. The preparation audit selects the shortest complete
terminus-to-terminus path and excludes six non-route source branches. Five
source gaps over 10 m are filled along separately pinned official Yosemite or
PCTA geometry; only sub-10 m source joins remain straight. The five material
gaps total 745.2 m as straight-line gaps and the largest is 187.8 m.
The resulting horizontal geometry length is 340.3 km, close to the NPS official
210.4-mile (338.6 km) description without treating that published mileage as a
geometry checksum.

The map ends at the Mount Whitney summit. The exit to Whitney Portal is useful
trip context but is not part of the John Muir Trail and is not highlighted.
Temporary closures, permit rules and operational detours are not baked into
the permanent route; check current NPS and US Forest Service notices before
travel and again before publication.

```sh
export PYTHONPATH=work/python:scripts
python3 scripts/acquire_john_muir_trail.py
python3 scripts/prepare_john_muir_trail.py
python3 scripts/build_john_muir_trail.py --sources-only
python3 scripts/build_john_muir_trail.py
python3 scripts/stage_john_muir_trail.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide-Release
```

Before publication, inspect Happy Isles, the Yosemite source-part connectors,
the PCT overlap, the Mount Whitney switchbacks and summit endpoint, the on-map
line and the detailed coverage graphic. The route corridor intentionally
overlaps the Pacific Crest Trail 3/10, Yosemite and Sequoia/Kings Canyon area
editions; those maps serve different trip-planning purposes. Based on the two
adjacent PCT editions, the original estimate was 73–78 MB for mobile and
18–22 MB for Garmin. The completed build measures 83.3 MB for the Android ZIP,
83.3 MB for the iOS resource bundle and 22.5 MB for Garmin.

#### Via Francigena

The complete Via Francigena collection runs from Canterbury to Santa Maria di
Leuca in nine route-based editions. Each map uses a 10 km route corridor and
includes a highlighted on-map walk line:

| Edition | Principal route | Principal line | Displayed line | 10 km corridor | Garmin family |
| --- | --- | ---: | ---: | ---: | ---: |
| Via Francigena 1/9 Canterbury–Reims | Canterbury to Reims | 468.0 km | 468.0 km | 7,466.8 km² | 4988 |
| Via Francigena 2/9 Reims–Langres | Reims to Langres | 318.7 km | 318.7 km | 5,033.2 km² | 4989 |
| Via Francigena 3/9 Langres–Lausanne | Langres to Lausanne | 323.9 km | 369.8 km | 4,901.8 km² | 4990 |
| Via Francigena 4/9 Lausanne–Vercelli | Lausanne to Vercelli | 306.7 km | 669.0 km | 8,287.6 km² | 4991 |
| Via Francigena 5/9 Vercelli–Lucca | Vercelli to Lucca | 425.6 km | 513.0 km | 7,054.8 km² | 4992 |
| Via Francigena 6/9 Lucca–Rome | Lucca to Rome | 408.0 km | 535.8 km | 6,817.0 km² | 4993 |
| Via Francigena 7/9 Rome–Benevento | Rome to Benevento | 374.8 km | 448.1 km | 5,759.2 km² | 4994 |
| Via Francigena 8/9 Benevento–Bari | Benevento to Bari | 267.8 km | 795.2 km | 10,556.9 km² | 4995 |
| Via Francigena 9/9 Bari–Santa Maria di Leuca | Bari to Santa Maria di Leuca | 314.7 km | 340.4 km | 5,161.7 km² | 4996 |

The pinned European Association of the Via Francigena Ways API supplies 149
principal stages totalling 3,208.1 km. The displayed-line figures are larger
where the official source publishes alternatives and named variants. These
include the Val di Susa route on map 4 and the Monte Sant’Angelo, coastal and
Bradanica routes on map 8. `England - Francigena Britannica` is excluded because
this collection begins at the official Canterbury endpoint. The Dover–Calais
crossing remains a deliberate break between the two land routes rather than a
fabricated walk or ferry line. A few official stage endpoints do not touch
exactly; their published line parts are preserved without invented connectors.

All editions use the 4 December 2026 Geofabrik snapshots and Copernicus GLO-30
for 20 m contours and hillshade. Map 4 contains 98 mapped glacier polygons and
no separately tagged permanent-snow polygons; both ice classes survived vector
tiling and Garmin compilation. The completed mobile bundles range from about
68 MB to 253 MB and Garmin images from about 18 MB to 72 MB.

```sh
export PYTHONPATH=work/python:scripts
python3 scripts/acquire_via_francigena.py
python3 scripts/prepare_via_francigena.py
python3 scripts/build_via_francigena.py --sources-only
python3 scripts/build_via_francigena.py
python3 scripts/stage_via_francigena.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide-Release
```

Before publication, inspect every shared split point, the two sides of the
Channel gap, the Alpine variants and ice, the southern Italian variants, all
nine on-map lines and all nine contextual coverage graphics. Existing regional
map overlap is intentional: these editions package the continuous pilgrimage
route and its official alternatives for a different planning use.

### Balkans, Türkiye and Eastern Europe walking editions

| Edition | Coverage checked | Garmin family |
| --- | --- | --- |
| Via Dinarica – Bosnia & Herzegovina | The core Bosnian mountain sections around Čvrsnica, Prenj, Bjelašnica, Visočica, Zelengora and the Sutjeska approaches. [Via Dinarica](https://www.viadinarica.com/en/) | 4947 |
| Velebit & Paklenica | Zavižan, the Premužić Trail, Alan, Baške Oštarije, the southern ridge and the Velika and Mala Paklenica canyons. [Paklenica National Park](https://mail.np-paklenica.hr/en/hiking/hiking-trails-en) | 4948 |
| Llogara & Karaburun | Llogara Pass, the coastal ridge, Karaburun Peninsula, and approaches from Vlorë, Orikum and Dhërmi. [Albanian National Agency of Protected Areas](https://akzm.gov.al/parku-kombetar-i-llogarase/) | 4949 |
| Kaçkar Mountains | Ayder, both Kavrun valleys, Kaçkar Dağı, Olgunlar, Dilberdüzü and Deniz Gölü. [Türkiye Ministry of Culture and Tourism](https://www.ktb.gov.tr/EN-99416/rize---kackar-mountain-range.html) | 4950 |
| Pirin Mountains | Bansko, Dobrinishte, Vihren, Koncheto, the northern huts, Bezbog, Popovo Lake and Tevno Ezero. [Bansko walking routes](https://www.banskocity.bg/en/activities-bansko/summer-activities/461-hiking-trails) | 4951 |
| Făgăraș Mountains | The main ridge, Bâlea Lake, Negoiu, Podragu, Moldoveanu and valley approaches. [Salvamont Sibiu](https://www.salvamontsibiu.ro/?wildworld-tours=fagaras) | 4952 |
| Bucegi & Piatra Craiului | The plateau and the ridge, with Omu, Padina, Plaiul Foii, Curmătura and the main valley trailheads. [Salvamont Prahova](https://salvamontprahova.ro/trasee-bucegi/) | 4953 |
| Via Transilvanica – Terra Saxonum | Archita to Micăsasa, through Sighișoara and Biertan, with a 10 km route corridor. [Via Transilvanica](https://www.viatransilvanica.com/en/regions/terra-saxonum) | 4954 |

The Bosnia edition contains the complete mapped White Trail stages BH-W-05
through BH-W-11 and the approach to Prijevor on BH-W-12. Northern Velebit
and Paklenica both have complete mapped park boundaries within the Croatia
footprint. The Albania edition contains the mapped land boundaries of
Llogara National Park and the Karaburun Managed Nature Reserve.

The Terra Saxonum overlay uses OSM relation 12168502. It joins the gap near
Biertan with ways in the pinned Romania extract. The checked map footprint
contains the operator's complete reference track; the package contains the OSM
overlay. The boundary source record gives both hashes and the connector ways.
The map covers the Terra Saxonum section of the national trail.

All eight editions use Copernicus GLO-30 and 20 m contours. See the separate
[Kaçkar ice review](../regions/kackar-mountains/ice-review.json) and
[Pirin ice review](../regions/pirin/ice-review.json) for source counts and the
limits of the independent comparisons. Pirin reuses the pinned Cyrillic glyph
ranges from Rila. The three Romanian maps include the pinned Open Sans
range with Ș and Ț in all three font weights.

Follow the collection preflight below, or verify current GitHub branches in
GitHub Desktop and run `scripts/acquire_balkans_eastern_europe.py` in the
publishing shell. The latter checks Geofabrik, R2 and both Pages projects
before acquiring the pinned Bosnia and Romania extracts. Prepare the profiles
with `scripts/prepare_balkans_eastern_europe.py`, then run
`scripts/prepare_terra_saxonum.py --reference /path/to/terra-saxonum.gpx` with
the operator's August 2026 reference track. The route and footprint checks
must pass before fetching Terra Saxonum's clipped source. Lock sources and
build with `scripts/build_balkans_eastern_europe.py`, then stage the collection
with `scripts/stage_balkans_eastern_europe.py`.

### US park walking editions

| Edition | Mapped walking area | Garmin family |
| --- | --- | --- |
| Canyonlands – The Needles | UT 211, Elephant Hill, Chesler Park, the Joint Trail, Druid Arch and Confluence Overlook. [National Park Service](https://www.nps.gov/cany/planyourvisit/needles.htm) | 4955 |
| Capitol Reef National Park | Fruita, the Scenic Drive, Cathedral Valley and the Waterpocket Fold, including the Burr Trail and Halls Creek. [National Park Service](https://www.nps.gov/care/planyourvisit/trailguide.htm) | 4956 |
| Big Bend National Park | The Chisos Mountains, South Rim, Emory Peak and the Rio Grande approaches from Santa Elena Canyon to Rio Grande Village. [National Park Service](https://www.nps.gov/bibe/planyourvisit/maps.htm) | 4957 |
| Guadalupe Mountains National Park | Guadalupe Peak, the Bowl, McKittrick Canyon, Dog Canyon, Salt Basin Dunes and the adjoining New Mexico approach to Slaughter Canyon. [National Park Service](https://www.nps.gov/gumo/planyourvisit/maps.htm) | 4958 |
| Isle Royale National Park | Windigo / Ozaagaateng, Greenstone Ridge, Mount Desor, Rock Harbor and the island ferry landings. [National Park Service](https://www.nps.gov/isro/planyourvisit/maps.htm) | 4959 |
| Denali – Park Road & Entrance Trails | The entrance trails, Savage River, Teklanika and the eastern Park Road through the East Fork River area. [National Park Service](https://www.nps.gov/places/east-fork-river.htm) | 4960 |

These are walking footprints with trailhead and road context. All six use
Copernicus GLO-30 and 20 m contours. The Utah editions reuse the pinned
20 November 2026 Utah extract. The other editions use the 29 November 2026
Texas, New Mexico, Michigan and Alaska extracts. The releases appear under
North America alongside the existing US park editions.

The Isle Royale footprint contains the main island, both ferry landings and
64.2 km of mapped Greenstone Ridge Trail. Its coverage graphic uses the pinned
Lake Superior multipolygon for the shoreline. The
[Denali ice review](../regions/us-denali-park-road/ice-review.json) records
zero mapped ice polygons in the pinned OSM extract and three historical
GLIMS outlines from 2004 along the southern edge.

Run `scripts/prepare_us_park_walking.py` to prepare the profiles. Run
`scripts/build_us_park_walking.py --check-network --sources-only` from the
publishing shell to verify Geofabrik and authenticated Cloudflare access and
lock the inputs. The same build script with no flags builds the locked
editions. Use `scripts/stage_us_park_walking.py` with separate website and
Worldwide checkouts from GitHub Desktop to prepare the collection for review.

### Publishing a collection after the domain move

Use the current `main` of AppsByOnzy-Website and the current Worldwide distribution
catalogue as baselines. Use separate release checkouts and preserve unrelated local
changes. Define the next collection using the same
`collection_cli` entry point as the eight- and nine-map scripts, with the
new region IDs, countries, groups and work folder. Register each edition
in the appropriate group in `config/preview-region-groups.json`.

For every new edition, check whether it belongs in one or more of the four
curated front-page topics: **Caminos**, **Islands**, **Long Distance Walks** and
**National Parks**.
Add qualifying editions to the appropriate group in `scripts/explore_pages.py`
and extend `tests/test_explore_pages.py` to cover the classification. An edition
may appear in more than one topic; if it fits none, leave the topic lists
unchanged. Complete this review before staging so the generated topic pages and
their map links are included in the release-site checks.

Every new or updated edition must also be assessed for membership of a route or
collection in `scripts/map_sets.py`. Create a new set when several adjoining or
closely related editions should be downloadable together; otherwise add the
edition to the appropriate existing set or record that it stands alone. Every
published set must offer one complete iOS ZIP, one complete Android ZIP and one
complete Garmin ZIP containing all current members. When set membership or any
member package changes, run `scripts/build_map_set_packages.py`, publish and
read back all three aggregate packages, regenerate the set pages and hidden
homepage search records, and rebuild the sitemap and download-statistics
catalogue. A set is not complete if users must download its member maps one by
one.

Numbering describes consecutive maps of one named route, never a map's position
inside a broader collection. Use `Route name 1/X From–To` with no square
brackets, and put the number immediately after the common route name so the
apps' natural title sort keeps every stage together and in order. A route that
fits one map stays unnumbered. When a collection contains several different
routes, number each multi-map route independently: for example,
Gudbrandsdalsleden uses `1/3`–`3/3`, Østerdalsleden uses `1/2`–`2/2`, and the
single-map Borgleden is unnumbered. Do not label independent New Zealand Great
Walks `1/10`–`10/10`; ten is the collection size, not a route-stage count.
Before publication, validate the visible iOS and Android catalogue titles and
their natural sort order, then carry the same route identity through app bundle
display names, Garmin names and filenames, complete set packages, map pages,
Explore pages, the sitemap and download statistics. `tests/test_map_sets.py`
enforces these distinctions for registered sets.

Distinguish a missing route relation from a genuine gap before drawing coverage
or selecting map boundaries. Preserve genuine discontinuities exactly as mapped:
never invent connecting geometry merely to make a named route continuous. When
the available formal route consists of separated implemented sections, describe
the gaps honestly and use an ordered numbered map set when that is the clearest
way to package those sections.

Only add an edition to **Long Distance Walks** when the named walk is a dedicated
route overlay in the map: the profile must declare `routeCorridor` and
`routeOverlayLabel`, and the corresponding route GeoJSON must be present. A map
that covers a walking destination but shows only the standard walking-route
layer remains an area map and does not qualify for this topic.

Every edition must also receive one controlled primary classification for its
BareGPS Worldwide catalogue title: **Long-distance trail**, **National park**,
**Mountain area**, **Islands**, **Walking area** or **Geographical region**.
`scripts/catalogue_presentation.py` owns and validates these assignments. It
uses Long-distance trail only when `routeCorridor` proves the named route is
outlined. Geographical region is reserved for genuinely broad coverage; a
smaller non-mountainous destination such as Amalfi or Chianti is a Walking
area. The collection staging workflow writes structured `country`, ISO-alpha-2
`countryCodes` and `classification` fields for the iOS and Android BareGPS
Worldwide 2.0.2 build 136 clients and later. The Android catalogue generator
must carry those fields into its bundled fallback. Publication also preserves
the country flag, country name and classification on a forced second legacy
title line for older app releases.

The shared catalogue publication limit is **1,024 editions and 20,000,000
bytes**, matching BareGPS Worldwide 2.0.2 build 136 on iOS and Android. Raising
the validation ceiling does not add or alter catalogue entries; the live
catalogue changes only when a reviewed map release is published.

Every edition must also belong to exactly one canonical large-area group in
`config/preview-region-groups.json`: **Ireland & British Isles**, **Western
Europe**, **European Alps**, **Eastern Europe**, **Caucasus**, **Mediterranean
Islands**, **Atlantic Islands**, **Asia & Africa**, **North America**, **South
America** or **Oceania**. These assignments drive the website selector, map
directory, all Explore-page headings, preview menus and BareGPS Worldwide
catalogue groups. Upper Svaneti is the first Caucasus edition. Collection
staging ignores historical per-release grouping dictionaries and derives the
group from this canonical file, so a new map cannot be published without one
of these assignments. Every member of a registered `Route set` must use the
same canonical large-area group, even when the route crosses islands, mountain
ranges or other areas that would normally have different headings. Keep the
route discoverable as one ordered whole; `tests/test_area_groups.py` rejects a
route set split between groups.

Before acquiring sources, run the collection script with `--preflight` in
the shell that will publish. It checks Geofabrik, all three GitHub `main`
branches, read access through the configured R2 remote, and the two authenticated
Wrangler Pages targets. Use macOS Terminal for network steps if the Work shell
cannot connect. Run all stages against the same SSD release checkout. If Wrangler
or `npx` is absent, set up the CLI and authenticate before the builds. This
preflight reads public and authenticated resources without changing them.

After locking sources, run
`PYTHONPATH=work/python python3 scripts/audit_catalogue_permanent_ice.py --output maintenance/permanent-ice-audit-YYYY-MM-DD.json`
and review
every detected glacier or permanent-snowfield polygon against independent
mapping or field studies. This is mandatory even when a batch definition did
not request ice. `build_region_geometry.py` always records both source counts,
including zero; `validate_region.py` now fails the build if either count is
non-zero while `permanentIce` is disabled. A researched false positive must be
listed explicitly in `permanentIceExcludedOSMIds`, with the reason in
`permanentIceSourceNote`. Never use a default value of false as an ice review.

Run `scripts/sync_permanent_ice_policy.py` before release building so the
catalogue decisions in `scripts/regions.py` are persisted in every affected
`region.json`. Prepare regional offline glyphs before building mobile packages
and previews. The package step checks declared glyphs and verifies that all
required ice classes survive vector tiling and Garmin compilation. If an ice
correction is needed, keep the earlier build and reuse its verified terrain,
hillshade, grid and non-ice basemap layers where possible.

Run the collection script without a mode flag to stage the release. For every
new map, supply a contextual `coverage.svg` in the website checkout or add a
specification to `scripts/detailed_coverage_maps.py`. Staging rejects outline-only
graphics and checks that each graphic links directly to that map's preview.
Review the generated graphics for useful labels, roads and water or coastline
where relevant. Check the new area pages at phone and desktop widths, and
verify the map cards, catalogues, preview selector, area directory, sitemap,
attribution and totals in both site archives and the relevant READMEs. Commit the
reviewed build metadata in the OpenBareMap checkout before publishing.

### Website, sitemap and statistics completion

A map publication is not complete when the map assets or Pages site alone are
live. Every new map and every map-package URL change must also update the
OpenBareMap sitemap and the download-statistics catalogue and Worker routes.
Do not use a standalone `wrangler pages deploy` as the final map publication
step: it does not rebuild or deploy download tracking.

After the staged pages have been copied into the AppsByOnzy-Website checkout,
rebuild the tracked statistics catalogue from that exact website source, then
use the coordinated map publisher:

```sh
cd /path/to/AppsByOnzy-Website
python3 cloudflare/download-stats/build-catalog.py --source . \
  --output cloudflare/download-stats/catalog.json
bash cloudflare/publish.sh maps --source .
```

For a prepared collection directory containing `openbaremap-pages.zip` and
`appsbyonzy-pages.zip`, the deployment command may instead use
`bash cloudflare/publish.sh maps --release-dir /path/to/release`. The tracked
`cloudflare/download-stats/catalog.json` must still be rebuilt in the website
checkout and committed with the sitemap and map pages.

Before recording the release as complete, verify all of the following:

- `openbaremap/sitemap.xml` contains exactly one canonical map URL for every
  published region, with no missing or obsolete map URLs;
- the live `https://openbaremap.com/sitemap.xml` matches the committed file;
- `cloudflare/download-stats/catalog.json` contains every published region,
  includes every complete map-set product, uses the current canonical area
  headings and points at the current individual and aggregate packages;
- the `baregps-download-stats` Worker has a new successful deployment, and the
  owner dashboard shows each new map in the expected area; and
- the sitemap and statistics catalogue are included in the website commit and
  pushed to GitHub.

The coordinated publisher rebuilds the deployable statistics catalogue,
installs the resulting download routes, checks the dashboard password challenge
and verifies the live sitemap. A successful Pages readback without these
statistics checks is not sufficient.

Use the same arguments for each stage. For example, from the five-map OpenBareMap
checkout, substituting the relevant script and checkout paths for a future batch:

```sh
export PYTHONPATH=work/python
release=./scripts/stage_five_map_release.py
website=work/release-inputs/git-website
worldwide=work/release-inputs/git-worldwide
python3 "$release" --website-repo "$website" --worldwide-repo "$worldwide" --preflight
# After building the maps and preparing the coverage graphics:
python3 "$release" --website-repo "$website" --worldwide-repo "$worldwide"
# After reviewing the staged release:
python3 "$release" --website-repo "$website" --worldwide-repo "$worldwide" --publish-release
```

`--publish-release` checks the staged release again, merges against the live
catalogues, backs them up under `previous-catalogues/`, and uploads and verifies
the files and PMTiles range responses before publishing the catalogue entries.
It verifies both live catalogue files, deploys and checks the two production sites,
including each new coverage graphic, then imports the published Worldwide fallback
and commits and pushes the release files to all three GitHub `main` branches with
regular fast-forward pushes. The script prints the failing phase and command or
URL. Rerun the same command to resume. It reuses verified upload receipts and
checks each public site before redeploying it. Keep the stage folder and commits
until the release is verified. Publish one collection at a time. If only one
catalogue write succeeds, retry the same staged release or restore the saved originals.
Complete the website, sitemap and statistics checklist above after this command;
the release is not finished until the coordinated website publisher and stats
Worker deployment have succeeded.

Use **Check for New Maps** in BareGPS Worldwide and verify rendering on a phone
and Garmin. Record which device checks were performed and which remain pending.

## Nepal trekking

The Nepal maps use a shared 22 November 2026 Geofabrik OpenStreetMap extract,
clipped with complete feature references. Its MD5 matched Geofabrik's
published checksum. Copernicus GLO-30 supplies terrain for 20 m contours,
hillshade and Garmin elevation. The ice layers use the source's glacier and
permanent snow classifications.

| Edition | Main walking coverage | Grid | Garmin family |
| --- | --- | --- | --- |
| Everest & Khumbu | Lukla, Namche Bazaar, Everest Base Camp, Gokyo and the Three Passes circuit | WGS 84 / UTM 45N | 4872 |
| Annapurna | Annapurna Circuit, Annapurna Base Camp, the Pokhara approaches and the Kali Gandaki valley | WGS 84 / UTM 44N | 4873 |

The build uses mapped Latin names when available and ICU transliteration for
Devanagari names otherwise. The source lock records the original clipped
extract and the Latin-label derivative. Keep the checked-in Open Sans glyph
sets and both ice symbols in the web and mobile packages.

The clipped OpenStreetMap source yielded 388 glacier polygons and one
permanent snowfield for Everest & Khumbu. Annapurna yielded 1,080 glacier
polygons and two permanent snowfields. These are source polygon counts.

```sh
export PYTHONPATH=work/python
for edition in nepal-everest nepal-annapurna; do
  output="work/$edition-release"
  python3 scripts/run_full_region.py --region "$edition" || exit
  python3 scripts/build_app_distribution.py --regions "$edition" \
    --output "$output/kits" --catalog "$output/catalog.json" || exit
  python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
    --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview" || exit
done
python3 scripts/stage_nepal_trekking.py --website /path/to/AppsByOnzy-Website/site/index.html
```

Use the same command with `--publish-assets` from a release checkout with
R2 and network access. The publisher verifies the release objects and previews
before updating the online catalogues. The production Pages archive is
`work/nepal-publication/appsbyonzy-nepal-trekking.zip`.

## Iceland and Patagonia

The three editions use complete-feature Geofabrik OpenStreetMap extracts,
Copernicus GLO-30 elevation, 20 m contours, hillshade and separate symbols for
mapped glaciers and permanent snowfields. The Patagonia editions share the
Chile and Argentina raw downloads and source DEM tiles. Their map coverage
overlaps at the Southern Patagonian Ice Field.

| Edition | Walking coverage | Geofabrik extract date | Grid | Garmin family |
| --- | --- | --- | --- | --- |
| Iceland – Southern Highlands | Landmannalaugar, Laugavegur, Þórsmörk, Fimmvörðuháls, Skógar and the two ice caps | 21 November 2026 | WGS 84 / UTM 27N | 4869 |
| Torres del Paine | W and O circuits, Grey Glacier and road approaches from Puerto Natales | 22 November 2026 | WGS 84 / UTM 18S | 4870 |
| El Chaltén & Los Glaciares | Fitz Roy, Cerro Torre, Lago del Desierto, Perito Moreno Glacier and El Calafate | 22 November 2026 | WGS 84 / UTM 18S | 4871 |

Build sequentially when the Patagonia source cache is empty. The validation
report checks destination tiles, local glyphs across all three Open Sans
styles, ice geometry and release checksums. Check the report's ice counts
and compare the two classes with the map key during visual review.

The release reports record 28 glacier polygons for Iceland, 94 for Torres
del Paine and 204 for El Chaltén. None of the three OSM extracts contains
separately tagged permanent snowfield polygons inside the map coverage.
The shared permanent snowfield symbol remains in each key.

```sh
export PYTHONPATH=work/python
for edition in iceland-southern-highlands patagonia-torres-del-paine patagonia-el-chalten; do
  output="work/$edition-release"
  python3 scripts/run_full_region.py --region "$edition" || exit
  python3 scripts/build_app_distribution.py --regions "$edition" \
    --output "$output/kits" --catalog "$output/catalog.json" || exit
  python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
    --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview" || exit
done
python3 scripts/stage_iceland_patagonia.py
```

Run `python3 scripts/stage_iceland_patagonia.py --publish-assets` from a
network-enabled release checkout with the configured R2 remote. It verifies
the uploaded files and PMTiles range responses before updating the app
catalogues and website checkout. The production Pages archive is
`work/iceland-patagonia-publication/appsbyonzy-iceland-patagonia.zip`.
Deploy it to the appsbyonzy Pages project and commit the website checkout,
the verified Worldwide catalogue and the OpenBareMap release records.

## Permanent ice updates

The 22 November 2026 audit screened the 37 editions published at the time
for glaciers and permanent snowfields. The locked OpenStreetMap extracts for 18
editions contained no polygons with those tags. Sixteen editions show ice
using OpenStreetMap outlines and classifications, including five Alpine,
three Norwegian, three Canadian Rockies and five US national park editions.
The other three received research-based follow-up reviews. The
[Pyrenees](#pyrenees-ice-review) moved to 2.0.2, the
[High Tatras](#snow-and-ice-review) moved to 2.0.1, and Picos de Europa
stayed on 2.0.0.

OpenBareMap 2.0.1 adds mapped glaciers and permanent snowfields to five US
National Parks editions, all five Alpine editions, the three Norway editions
and the Pyrenees. The map key distinguishes the two features. This release
preserves the accepted contours, hillshade, grids and non-ice basemap layers.
Permanent ice outlines come from the existing locked OpenStreetMap snapshots.
For the Pyrenees, the map attribution notes that the 2025 survey measured a
smaller active Aneto glacier than the mapped OpenStreetMap outline.

Run `PYTHONPATH=work/python python3 scripts/upgrade_permanent_ice.py <region>`
for an accepted 2.0.0 region. The script verifies the prior checksums, saves
the previous regional resources in `work/glacier-updates/previous/`, and stages
the new Garmin image, mobile bundles, previews and map key. The old map
versions remain available under their existing public URLs.

Upload and verify completed releases with
`scripts/stage_permanent_ice_updates.py --upload-wave <1–5>`. Once all waves
have built, run the same script without options to stage the website and
the updated nine-map US collection, then run it with `--publish-assets`
to verify the collections, check preview byte ranges and update the online
catalogues. Deploy the final website archive to the production Pages project.

### 9 December 2026 catalogue-wide permanent-ice audit

The second audit screened all 378 published editions, including the long-route
maps added after the November review. Twenty-eight editions had permanent ice
inside their exact coverage footprints but had been built without the ice
layer. They were rebuilt from their locked sources while preserving the
accepted terrain, hillshade, grid and every non-ice basemap layer. The affected
editions are Alta Via 1 and 2; Durmitor; GR10 & GR11; GR15; all five GR5 maps;
GR52, GR54, GR58 and GR738; High Atlas & Toubkal; John Muir Trail; Pacific
Crest Trail maps 3, 4, 5 and 7–10; Pacific Northwest Trail maps 4 and 5; Peaks
of the Balkans; Quebrada de Humahuaca; and Tiger Leaping Gorge.

The exact clipped outputs contain 1,800 glacier polygons and nine permanent
snowfield polygons. High Atlas & Toubkal's two OSM glacier-tagged polygons are
rendered as permanent snowfields because the research review found late-lying
snowpatches but no present-day High Atlas glaciers. Durmitor's Debeli Namet and
the small Prokletije feature on Peaks of the Balkans remain glaciers after
research review. The El Neverón feature encountered by Picos de Europa and the
Camino Lebaniego/Vadiniense is explicitly excluded by OSM ID because it is a
remnant seasonal ice patch rather than confirmed permanent ice.

The build is now fail-closed. `build_region_geometry.py` always detects and
counts glacier and permanent-snow polygons, even when rendering is disabled;
`validate_region.py` rejects a map that contains either class while its profile
disables permanent ice. Every accepted map records an `ice-review.json` with
the locked source checksum, exact counts, policy and any reviewed exclusions.
Central policy lives in `PERMANENT_ICE_POLICIES` in `scripts/regions.py`, and
must be applied before building:

```sh
export PYTHONPATH=work/python
python3 scripts/audit_catalogue_permanent_ice.py \
  --output maintenance/permanent-ice-audit-YYYY-MM-DD.json
python3 scripts/sync_permanent_ice_policy.py --regions <region> [<region> ...]
python3 scripts/upgrade_permanent_ice.py <region> [<region> ...]
```

The audit is mandatory for every new or rebuilt map, including a zero-result
record. A detected feature must be rendered, researched and reclassified, or
explicitly excluded by stable source ID with the reason documented. Never rely
on a batch-builder default to decide that an area has no permanent ice.

### Pyrenees ice review

The 2.0.2 iOS, Android and Garmin downloads are published and verified on
Cloudflare R2. BareGPS Worldwide selects 2.0.2. The public preview keeps its
2.0.1 address and uses the reviewed ice overlay. See the
[mobile verification](../web-preview/verification/pyrenees-2.0.2-mobile-publication.json)
and [Garmin verification](../web-preview/verification/pyrenees-2.0.2-garmin-r2.json).

The 2.0.2 build uses 16 selected OpenStreetMap glacier polygons and 10
perennial ice-patch polygons. Some glaciers have multiple polygons. The
selection uses the 2023 survey and the 2024 OPCC inventory. It omits extinct
or unverified features and uses the permanent snowfield symbol for identified
ice patches such as La Paúl. The retained outlines are approximate. The 2026
Aneto field survey reported four separate ice bodies.
See the [2023 survey](https://doi.org/10.1007/s10113-024-02333-1),
[OPCC inventory](https://criosfera.opcc-ctp.org/en/origin-of-the-data/), and
[2026 Aneto field report](https://cadenaser.com/aragon/2026/11/04/el-glaciar-del-aneto-se-ha-fragmentado-en-cuatro-y-el-de-la-llardana-afronta-su-ultimo-ano-como-glaciar-radio-jaca-ser-pirineos/).

Build the release from the accepted 2.0.1 Pyrenees edition. The pipeline
preserves the original contours, hillshade, grid and non-ice basemap layers.

```sh
export PYTHONPATH=work/python
python3 scripts/upgrade_permanent_ice.py --review-pyrenees pyrenees
python3 scripts/stage_mountain_editions.py --pyrenees-ice-review
python3 scripts/stage_mountain_editions.py --pyrenees-ice-review --publish-assets
```

Deploy `work/pyrenees-ice-review/publication/appsbyonzy-pyrenees-ice-review.zip`
to the production Pages project after the public checks pass.

## Canadian Rockies

Three editions use park footprints and buffered approaches. Banff and Jasper
overlap on the Icefields Parkway between Saskatchewan River Crossing and the
Columbia Icefield. The southern edition overlaps Banff around Canmore and Spray
Valley and reaches the US Glacier edition at the 49th parallel.

| Edition | iOS bundle | Android bundle | Garmin image | Garmin family |
| --- | ---: | ---: | ---: | ---: |
| Banff, Yoho & Kootenay | 522 MB | 522 MB | 92 MB | 4866 |
| Jasper & Mount Robson | 536 MB | 536 MB | 100 MB | 4867 |
| Kananaskis & Waterton | 461 MB | 461 MB | 59 MB | 4868 |

Build inputs are the 20 November 2026 Geofabrik snapshots of Alberta and
British Columbia, Copernicus GLO-30 and park outlines from [Parks Canada],
[Alberta Parks] and [British Columbia]. The map displays generalized park
boundaries, 20 m contours and a WGS 84 / UTM 11N grid. Keep source and terrain
locks. The raw data, intermediate databases and device binaries are rebuildable.

The map key has separate entries for glaciers and permanent snowfields.
The November 2026 OpenStreetMap snapshot includes glacier polygons in all three
editions. It has no separately tagged permanent snowfields within their coverage.

```sh
export PYTHONPATH=work/python
python3 scripts/prepare_canadian_rockies.py
for edition in canadian-rockies-banff canadian-rockies-jasper canadian-rockies-kananaskis-waterton; do
  python3 scripts/run_full_region.py --region "$edition"
  output="work/$edition-release"
  python3 scripts/build_app_distribution.py --regions "$edition" \
    --output "$output/kits" --catalog "$output/catalog.json"
  python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
    --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview"
done
python3 scripts/stage_canadian_rockies.py
python3 scripts/stage_canadian_rockies.py --publish-assets
```

After the downloads, previews and catalogues verify, deploy
`work/canadian-rockies-publication/appsbyonzy-canadian-rockies.zip` to Pages.
Copy the merged `worldwide-catalog-v1.json` from the same publication folder
to `Distribution/worldwide-catalog-v1.json` in BareGPS Worldwide.

[Parks Canada]: https://open.canada.ca/data/en/dataset/e1f0c975-f40c-4313-9be2-beb951e35f4e
[Alberta Parks]: https://open.canada.ca/data/en/dataset/936b1a57-c7de-4f42-b032-5d97bc541fe6
[British Columbia]: https://open.canada.ca/data/en/dataset/1130248f-f1a3-4956-8b2e-38d29d3e4af7

## Picos de Europa and High Tatras

Picos de Europa covers the three massifs and the approaches from Asturias,
Cantabria and León. The High Tatras edition joins the Polish and Slovak
trail networks in one map. Each edition clips the 20 November 2026 Geofabrik
snapshot to its own coverage envelope and uses Copernicus GLO-30 for
20 m contours, hillshade and Garmin elevation.

| Edition | OSM extracts | Grid | Garmin family |
| --- | --- | --- | --- |
| Picos de Europa | Asturias, Cantabria, Castilla y León | ETRS89 / UTM 30N | 4864 |
| High Tatras | Małopolskie, Slovakia | ETRS89 / UTM 34N | 4865 |

Build and validate either edition using the regional pipeline.

```sh
PYTHONPATH=work/python python3 scripts/run_full_region.py --region picos-de-europa
PYTHONPATH=work/python python3 scripts/run_full_region.py --region high-tatras
```

Each `regions/<edition>/region.json` records its coverage, source URLs and
validation anchors. The build records source checksums in that directory
and publishes local validation reports under `releases/<edition>/2.0.0/`.
The extracts, terrain tiles, working databases and device binaries can be
recreated with the build commands.

After both builds pass, stage each edition's mobile kits and PMTiles preview.

```sh
export PYTHONPATH=work/python
for edition in picos-de-europa high-tatras; do
  output="work/$edition-release"
  python3 scripts/build_app_distribution.py --regions "$edition" \
    --output "$output/kits" --catalog "$output/catalog.json"
  python3 scripts/build_web_previews.py --regions "$edition" --output "$output/preview" \
    --origin "https://downloads.appsbyonzy.dev/OpenBareMap/$edition/2.0.0/preview"
done
python3 scripts/stage_mountain_editions.py
python3 scripts/stage_mountain_editions.py --publish-assets
```

The last command verifies Cloudflare readbacks before updating the public
catalogues and site package. The production Pages archive is
`work/picos-tatras-publication/appsbyonzy-picos-de-europa-and-high-tatras.zip`.
Picos de Europa appears under France & Spain and the High Tatras under
Eastern Europe.

### Snow and ice review

The locked Picos de Europa extract contains one glacier-tagged polygon named
El Neverón. The [Picos de Europa National Park research proceedings](https://parquenacionalpicoseuropa.es/wp-content/uploads/2025/02/texto-completo-libro-actas-i-joernadas-investigacion-pnpe-2023.pdf)
describe remnant ice patches with no current glacier movement, and the
[IGME geological guide](https://web.igme.es/LibrosE/GuiasGeo/picosdeeuropa_sp/75/)
discusses the Neverón de Urriellu as a possible Little Ice Age glacier. The
review found no recent surveyed outline that confirmed the mapped polygon as
perennial. The Picos edition stays on 2.0.0.

The [High Tatras research](https://web.natur.cuni.cz/kfggsekr/rggg/pdf/dlabackova_ea_23.pdf)
describes surviving perennial snowfields and firn ice patches. The High
Tatras 2.0.1 build shows the 14 outlines from the locked OpenStreetMap extract
with the permanent snowfield symbol and identifies them in the attribution as
mapped patches with variable extent and persistence. The map key includes the
snowfield symbol. The build retains the 2.0.0 contours, hillshade and grid.

```sh
export PYTHONPATH=work/python
python3 scripts/upgrade_permanent_ice.py high-tatras
python3 scripts/stage_mountain_editions.py --tatras-snowfields
python3 scripts/stage_mountain_editions.py --tatras-snowfields --publish-assets
```

The staged website archive is
`work/glacier-updates/high-tatras-publication/appsbyonzy-high-tatras-snowfields.zip`.

## US National Parks

The series covers ten parks in nine maps. Each edition uses the National Park
Service boundary and a park-specific buffer that includes nearby trailheads,
gateway towns and principal approaches. Yellowstone and Grand Teton share an
edition linked by the John D. Rockefeller Jr. Memorial Parkway. The maps use
OpenStreetMap from Geofabrik's 20 November 2026 state extracts, Copernicus
GLO-30 elevation, 20 m contours, hillshade and a local WGS 84 / UTM grid.

| Edition | Garmin family |
| --- | --- |
| Yosemite | 4855 |
| Great Smoky Mountains | 4856 |
| Zion | 4857 |
| Yellowstone & Grand Teton | 4858 |
| Grand Canyon | 4859 |
| Rocky Mountain | 4860 |
| Acadia | 4861 |
| Olympic | 4862 |
| Glacier | 4863 |

Build using the installed regional Python dependencies. Pass `--regions` to
build selected editions or `--prepare-only` to verify the park boundaries.

```sh
PYTHONPATH=work/python python3 scripts/build_us_national_parks.py --source-date 2026-11-20
```

Once all nine editions pass validation, stage iOS, Android and Garmin
downloads, the website, the browser previews and the BareGPS Worldwide
catalogue.

```sh
PYTHONPATH=work/python python3 scripts/stage_us_national_parks.py
```

The output is in `work/us-national-parks-release/`. This original nine-edition
staging workflow produces legacy collection downloads of about 1.60 GB for
iOS, 1.60 GB for Android and 286 MB for Garmin.

The public US National Parks map set is a normal, expandable collection rather
than that fixed legacy package. It currently combines all 19 published US
national-park map editions. Its membership and independent `packageVersion`
are declared in `scripts/map_sets.py`. After adding or updating a member,
increment that set's version and rebuild all three complete aggregate packages.
The partial build updates the US record while preserving every other set in the
tracked manifest. Version 1.1.0 is about 2.25 GB for iOS, 2.25 GB for Android
and 442 MB for Garmin.

```sh
PYTHONPATH=scripts python3 scripts/build_map_set_packages.py \
  --sets us-national-parks --upload
```

Publish from a network-enabled terminal with the production R2 remote
configured in rclone. The command checks public download hashes and preview
byte ranges, merges the nine releases into the live catalogues and refreshes
regional preview navigation. Successful readbacks are recorded in
`public-verification.json` so an interrupted upload can resume.

```sh
PYTHONPATH=work/python python3 scripts/stage_us_national_parks.py --publish-assets
```

After the upload command succeeds, deploy
`work/us-national-parks-release/appsbyonzy-us-national-parks.zip` to the
production Cloudflare Pages project. Verify the homepage and the US National
Parks links on the live site. Commit the updated homepage in the
[website repository](https://github.com/davidowens1513/AppsByOnzy-Website),
the release files in OpenBareMap, and the verified `worldwide-catalog-v1.json`
in the `Distribution/` directory of BareGPS Worldwide.

## Alps editions

The Alpine series uses five display names. **Alps - Dolomites** reuses the
existing Dolomites map, with its original region ID, package URLs and Garmin
family. The four new editions are built as a batch.

| Edition | Main coverage | Garmin family |
| --- | --- | --- |
| Alps - West | Mediterranean approaches, Mercantour, Écrins, Vanoise, Gran Paradiso and the Tour du Mont Blanc | 4851 |
| Alps - Central | Valais, Bernese Oberland, Ticino, Graubünden, Liechtenstein and adjoining valleys | 4852 |
| Alps - Tyrol & Bavaria | Arlberg, Innsbruck, the Bavarian Alps and Hohe Tauern | 4853 |
| Alps - East | Eastern Austrian Alps, Julian Alps and Karawanks | 4854 |

The new editions share a dated Geofabrik Alps extract, 20 m contours and one
aligned Copernicus GLO-30 terrain mosaic. The regions overlap at Mont Blanc,
Arlberg and Katschberg. Verify the transition to the existing Dolomites map
around Brenta, Brenner and Lienz. Each profile records destination points for
tile coverage checks. The bounds are build envelopes. Detailed OSM coverage
within them follows the Geofabrik extract.

From the repository on a machine with access to Geofabrik and Copernicus:

```sh
PYTHONPATH=work/python:scripts python3 scripts/build_alps.py
```

The batch builds and validates iOS, Android and Garmin outputs for each new
edition, then stages integration ZIPs and a local catalogue in
`work/alps-app-bundles-v1/` and browser previews in `work/alps-web-2.0.0/`.
The local previews use port 8768 and require an HTTP server that supports
byte-range requests. Production website and Worldwide catalogue entries are
released after the four sets of downloads and previews are verified.

## Norway editions

The coverage plan is recorded in `config/norway-editions.json`. It defines three
independent downloads for mainland Norway and its coastal islands, excluding
Svalbard and Jan Mayen. The 13 November 2026 OSM snapshot, Copernicus GLO-30
elevation and Garmin DEM padding have been acquired for all three editions.
All three local map builds, iOS and Android integration kits, Garmin images and
browser previews are complete and validated. All three editions are published,
phone and Garmin public downloads have passed complete checksum verification,
and the production website has been checked live.

| Edition | Latitude range | Main coverage |
| --- | --- | --- |
| Southern Norway | 57.8–63.5°N | Oslo, Stavanger, Bergen, Jotunheimen and Trondheim |
| Central Norway | 63.0–67.5°N | Trondheim, Helgeland and Bodø |
| Northern Norway | 67.0–71.5°N | Bodø, Lofoten, Tromsø, Finnmark and Kirkenes |

Adjacent editions overlap by 0.5° latitude, approximately 56 km, around Trondheim
and Bodø. Both maps must retain full detail throughout each shared strip, with
the same source snapshot, contours and cartography. The configured rectangles
select from Norwegian source coverage. They do not imply full coverage of Sweden
or Finland. Verify the complete Norwegian coastal outline before building.

The three editions use a shared ETRS89 / UTM 33N grid and aligned 30 m terrain
pixels. Their native Garmin families are 4839 (south), 4840 (central) and 4841
(north). Source locks, outputs and mobile packages remain independent under
`regions/norway-south/`, `regions/norway-central/` and `regions/norway-north/`.
Each complete build uses `scripts/run_full_region.py --region <edition>`.

After acquiring the sources and padding for all three sections, run
`scripts/prepare_norway_shared_terrain.py` before building topography. It derives
each HGT cell once from the union of the verified COGs at a fixed, aligned angular
resolution, then installs identical shared cells in neighbouring source locks.
The GDAL VRT default average resolution differs with the selected latitude range
and must not be used to derive independent Norway overlap cells. Original DEM
files and pre-alignment locks are retained locally for comparison.

For an offline browser export, use `scripts/build_web_previews.py` with
`--cached-preview work/faroe-islands-web-2.0.0`. This reuses the existing preview's
PMTiles 4.5.0 library only after checking its version and release checksum, and
copies its licence alongside the new export. The Norway preview's shared origin
is `https://downloads.appsbyonzy.dev/OpenBareMap/norway/2.0.0/preview`.

`scripts/prepare_norway_publication.py` checks every completed edition and stages
its delivery files. Norway's source extracts, elevation pixels, generated Garmin
geometry, databases and split database payloads are excluded from Git and LFS.
Source references, configuration, checksums and small build records remain in Git
as provenance of the published release. The local bulk files are retained, and
future builds may use a fresh source snapshot rather than reconstructing the exact
historical release. Historical selections and checksum records do not mean that
the corresponding bulk payloads are present in a fresh checkout. Public integration
ZIPs and Garmin images remain available through their R2 download manifests.

From a Terminal with network access and the existing rclone configuration, run:

```sh
PYTHONPATH=work/python python3 scripts/publish_norway_release.py --publish --website
```

The publisher uploads map assets, verifies complete public download checksums,
then publishes preview navigation. Without `--publish`, it only prints the
prepared plan. Publication verification is recorded in
`web-preview/verification/norway-publication.json`.

Update the homepage links in [AppsByOnzy-Website](https://github.com/davidowens1513/AppsByOnzy-Website)
after verifying the public downloads. To stage the committed site alongside
the Norway release, pass `--website-repo /absolute/path/to/AppsByOnzy-Website`
to `scripts/prepare_norway_publication.py`. This produces
`work/norway-website-20261114.zip` for manual upload to the existing
`appsbyonzy` Pages project. The publisher's optional `--website` flag deploys
that same archive after the map checks and requires Wrangler or Node.js/npx
with Cloudflare Pages access.

OpenBareMap uses one repository and shared cartography for Ireland, England/Wales, Scotland and Sierra Nevada. Each edition selects its own source snapshots, coordinate grid, map databases and platform packages. A regional release does not replace another edition's resources or require it to be released at the same time.

Ireland remains the default for existing build, viewer and packaging commands. Its selected map stays in the root `active-map.json`. The accepted Ireland inputs and outputs are recorded in `regions/ireland/preservation-baseline.json`; regional validation verifies every retained file. Large `build/` intermediates deliberately removed during storage cleanup remain recorded by checksum but are reported as archived rather than being required for unrelated regional releases.

## England/Wales scope

The edition uses the three complete Geofabrik England, Wales and Isle of Man extracts, merged by OSM object identity/version. It includes the Isle of Man, Isles of Scilly, Anglesey and other offshore islands. It is not a pilot or a sample. Terrain acquisition covers every one-degree cell in longitude −7 to +3 and latitude 49 to 56. Surrounding coastal land/terrain is context; the OSM coverage follows the source extracts.

It shares the Ireland edition's colours, symbols, transport passes, hillshade processing, 20 m contours, 100 m index contours and bounded geometry smoothing. In the England/Wales overview, rivers and canals remain visible while smaller waterways appear from zoom 10; all source features remain in the databases. Surrounding coastlines extend beyond the country coverage so the map has no rectangular land cutoffs. Welsh `name:cy` values replace the Ireland-specific Irish-language fallback in this edition's processing/style. Source `name` and English names are retained. The transport schema also retains OSM designation, horse/bicycle/foot access, trail visibility and hiking difficulty for inspection; these tags do not certify a legal right of way.

The generated British National Grid uses EPSG:27700, with 1 km/10 km lines and projected metre-coordinate labels. Its exact transformation, library version and stated accuracy are recorded in `grid-provenance.json` in the geometry build. It is a cartographic overlay. Empty multipolygon assemblies in the OSM source are recorded explicitly in the geometry report; missing locations or failed nonempty geometry remain build errors. The grid overlay is included in the browser and mobile packages; the Garmin export does not embed grid lines. Ireland retains its pinned Irish Grid and townland points; neither is included in England/Wales packages.

## Scotland scope

Scotland uses the complete Geofabrik extract dated 31 October 2026, with its own
source lock. Coverage includes the Hebrides, Orkney, Shetland, St Kilda and Rockall.
The profile bounds contain the entire upstream coverage outline. Terrain cells
span longitude −15 to +1 and latitude 54 to 62, with an additional Garmin DEM
padding ring. The large ocean extent is intentional to include Rockall.

Scottish Gaelic `name:gd` is retained alongside source and English names. The
British National Grid overlay extends through Shetland and uses negative projected
eastings in the far west; it is a cartographic overlay, not a survey guarantee.
Scotland uses the same 20 m contours, land-cover smoothing and overview waterway
rules as England/Wales. Ireland's townland data is not included.

All Scotland-specific paths follow the England/Wales layout with `scotland` in
place of `england-wales`: `regions/scotland/`, `data/regions/scotland/`,
`releases/scotland/2.0.0/` and temporary `build/scotland-*` stages. Its Garmin family
is **4834**, product 1, with tiles reserved from **48340001 to 48349999**. Family
4832 remains reserved for the private personal-track layer.

Run `PYTHONPATH=work/python python3 scripts/run_full_region.py --region scotland`
for a complete build. The standalone `regions/scotland/ios/` and
`regions/scotland/android/` exports are built without modifying BareGPS app projects.
Use `scripts/serve.py --region scotland --port 8767` for the local viewer.

## Paths and release independence

| Resource | Ireland | England/Wales |
| --- | --- | --- |
| Edition settings | `regions/ireland/region.json` | `regions/england-wales/region.json` |
| Active selection | `active-map.json` | `regions/england-wales/active-map.json` |
| OSM and terrain locks | Root lock files | `regions/england-wales/*-sources.lock.json` and `sources.lock.json` |
| Build outputs | Existing `build/` selections | `build/england-wales-*` |
| iOS resources | `ios/package/` | `regions/england-wales/ios/` |
| Android import package | `android/package/` | `regions/england-wales/android/` |
| Garmin | Family 4831 | Family 4833, tiles starting 48330001 |
| Release records | `releases/2.0.0/` | `releases/england-wales/2.0.1/` |

The Garmin family and tile identifiers differ, allowing both images to coexist. England/Wales Garmin intermediates use a local temporary build cache (override with `OPENBAREMAP_BUILD_ROOT`) so cloud storage cannot offload files during compilation. Accepted maps remain in the repository release folders. Both Garmin editions are display-only. The Android resource loader installs map packages by manifest hash and preserves older versions. Consuming applications choose which map to load; this map build does not modify BareGPS applications. The iOS resources use the same loader, with an edition-specific bundle identifier; a host app decides which bundle or installed resource directory to load.

## Complete build

The current source date is selected explicitly in the edition profile. Downloads are verified against upstream MD5 and then recorded with SHA-256. England, Wales and Isle of Man must have identical replication timestamps. A locked source is never silently refreshed.

Install the additional Python packages into the ignored local runtime:

```sh
python3 -m pip install --target work/python -r scripts/requirements-regions.txt
```

The existing Tilemaker, QGIS/GDAL and Garmin Java toolchain locks still apply. The regional requirements include the shared legend generator’s pinned Pillow version. The build uses the existing downloaded Garmin archives and Android Studio Java when available.

Run every stage for the complete edition:

```sh
PYTHONPATH=work/python python3 scripts/run_full_region.py --region england-wales
```

This acquires and locks full inputs, builds the basemap/terrain, smooths complete source geometry, generates the grid, selects display detail, packages iOS/Android resources, compiles Garmin and validates outputs. Existing completed stages are reused only where their recorded checks pass. Incomplete stages are errors; inspect their records before choosing a new destination or removing an unsuccessful generated directory. Accepted outputs are not silently overwritten.

Individual stages remain available:

```sh
PYTHONPATH=work/python python3 scripts/fetch_region.py --region england-wales
python3 scripts/build_topography.py england-wales-topography --region england-wales
PYTHONPATH=work/python python3 scripts/build_region.py --region england-wales
PYTHONPATH=work/python python3 scripts/build_region_garmin.py --region england-wales
python3 scripts/validate_region.py --region england-wales
```

Platform packaging can be repeated into fresh destinations with `--region england-wales --output /absolute/new/directory`. Default Ireland commands retain their existing meaning.

For future data updates, retain the prior release manifest and locked inputs. Select a new snapshot/release and fresh build/output names rather than replacing a released database in place. The first England/Wales orchestration uses fixed, edition-specific stage names; subsequent source releases must use new names before starting. Shared styling or software changes can be made once, then packaged and released for either edition independently.

## Local viewing

```sh
python3 scripts/serve.py --region england-wales --port 8766
python3 scripts/serve.py --port 8765
```

Accepted regional databases are copied into the versioned release directory; intermediate stages remain under `build/`.

The first command serves England/Wales; the second serves Ireland. Both use local assets and checksum-verified selected map databases. The viewer's destinations and initial extent follow the edition.

## Acceptance records

`releases/england-wales/2.0.0/validation.json` checks detailed coverage around geographically distributed anchors, all contour intervals, selected boundaries, SQLite integrity, package checksums and Ireland preservation. The Garmin inspector requires the distinct family configuration, contours, DEM, TYP, summit/bog features, city labels and absence of routing sections. Release manifests pin exact artifact hashes.

Automated checks do not establish geographic completeness of OpenStreetMap, legal access, or native-device appearance. Browser visual review and mobile/Garmin device testing have separate records. No hardware installation is performed by the build.

Scotland retains the small build records under `releases/scotland/2.0.0/build-records/`. Accepted-release validation can read its archived geometry report after redundant raw intermediates are removed. The selected map databases, source locks, native resources and Garmin image remain separate from those temporary stages.

The 2.0.1 England/Wales extension preserves every prior mainland vector feature and retains the accepted terrain, contours, hillshade and grid byte-for-byte. `scripts/verify_isle_of_man.py` verifies the island anchors and semantic preservation of features in changed tiles. Source and baseline records are under `releases/england-wales/2.0.1/build-records/isle-of-man/`. The full native image is recompiled from the three-extract union and extended coverage polygon, with shared 4-pixel hiking strokes at resolution 24.

A rectangular photographic patch can come from separately enabled BirdsEye imagery. The Sierra Nevada public image was checked against the affected installation; the map checksum and source elevation data were intact. Its conflicting satellite layer was disabled with an inactive backup retained. No clean Sierra map data was changed for that device-layer fault.

## Pyrenees scope

The Pyrenees edition covers longitude −2.2 to +3.4 and latitude 41.9 to 43.9,
including Bayonne with northern margin, both coastal ends, the French and Spanish
slopes and Andorra. Dated 31 October 2026 Geofabrik Aquitaine, Midi-Pyrénées,
Languedoc-Roussillon, Catalonia, Aragon, Navarra, Basque Country and Andorra inputs
are checksum-verified and must share a replication timestamp. Complete edge ways,
relations and their backward references are extracted before duplicate objects
are merged by version. The original extracts and extraction checkpoints are retained.

Terrain uses the same Terrain Tiles composite DEM, 30 m projected processing,
20 m contours, 100 m index contours, bounded smoothing, multidirectional hillshade
and warm transparent shading as the accepted editions. The map shares the existing
transport colours, line weights, symbols and visibility rules. ETRS89 / UTM 31N
provides one continuous metre grid across the range; it is a cartographic overlay.
Source place names are retained with French fallback; no translation is inferred.

Run `PYTHONPATH=work/python python3 scripts/run_full_region.py --region pyrenees`.
The profile, source locks, active selection and exports use `regions/pyrenees/`;
selected databases use `releases/pyrenees/2.0.0/maps/`. Garmin family **4836**, tiles
**48360001–48369999**, is reserved for this edition. Native background and land
cover use the requested crop rather than entire source administrative regions.
Use `scripts/serve.py --region pyrenees --port 8769` for local viewing.

The reviewed Pyrenees map uses storage revision `2.0.0-pyrenees-r4`, with a wider
coastal land background so the initial viewport has no false straight coastline.
The context revision preserves every contour layer payload. Earlier generated
mobile resources are retained under the ignored local `work/pyrenees-resources-r3/`.
For merged cropped inputs, the Garmin splitter derives bounds from actual nodes
(`--ignore-osm-bounds=true`) before applying the requested coverage polygon. A
split-plan check requires every destination anchor before native compilation;
this prevents a primary input's inherited PBF header bounds truncating the union.


## Dolomites scope

The Dolomites edition uses the approved rectangle 10.65–13.10°E, 45.70–47.00°N.
The dated 4 November 2026 Nord-Est, Nord-Ovest and Austria Geofabrik extracts
are verified against upstream checksums and a shared replication timestamp.
Complete features and their references are retained at the crop before merging.
Nord-Ovest supplies the small southwest corner of the rectangle.

It uses the shared 20 m contours, 100 m index contours, multidirectional warm
hillshade, transport colours, line weights and visibility rules. The metre grid
is ETRS89 / UTM 32N. Original place names use Italian fallback.

Run `PYTHONPATH=work/python python3 scripts/run_full_region.py --region dolomites`.
Regional resources and locks use `regions/dolomites/`, selected databases use
`releases/dolomites/2.0.0/maps/`, and native family 4837 reserves tile IDs
48370001–48379999. Native backgrounds use the approved rectangular crop.
All public previews share the shared edition catalog in `config/preview-regions.json`;
Region changes edition and Explore selects a destination within that edition.


## Faroe Islands scope

The Faroe Islands edition covers the whole archipelago, including all 18 main
islands and outlying coast features, within 7.85–6.10°W and 61.30–62.50°N.
The complete 4 November 2026 Geofabrik Faroe Islands extract is retained and
verified against its upstream checksum. Faroese names and character glyphs are
retained. ETRS89 / UTM 29N supplies the metre grid. Native family 4838 reserves
map tile IDs 48380001–48389999.

The elevation source is Copernicus DEM GLO-30 Public from the pinned AWS 2021
release, using orthometric EGM2008 heights. Original COGs and conversion records
are retained. HGT conversion provides point-aligned signed integer degree cells;
missing ocean cells are zero, based on the pinned official public tile inventory.
The shared 30 m projected processing, 20 m contours, bounded smoothing and warm
multidirectional hillshade are preserved. The usual composite source was rejected
for this edition after its summit sample was about 90 m below the source summit
height. The selected DEM samples approximately 874 m at the 880 m summit.

All 18 main islands have independent detailed land checks; major island interiors
are also checked at overview zooms. There are no station or bog-tagged features
in the locked source; their absence is recorded rather than inventing features.
The regional terrain notice and full Copernicus licence are included in exports.
Use `scripts/run_full_region.py --region faroe-islands` for the complete build.

Faroe native land checks cover all 18 islands at every native detail level. At resolutions 18 and 16, a half-grid-cell tolerance accounts for coarse coordinate quantization; finer levels require the actual interior point to be inside the compiled land polygon.

## Mediterranean island editions

The Balearic Islands, Corsica, Sardinia and Sicily are four independently
buildable maps. Sardinia and Sicily each crop the shared Geofabrik Isole
extract. The Balearic Islands and Corsica use their respective Geofabrik
extracts. All four use the 17 November 2026 OSM snapshots, Copernicus GLO-30
and 20 m contours. Sicily uses the source outline for its transparent Garmin
background along the Strait of Messina.

Build each edition with scripts/run_full_region.py --region REGION. Validate
the selected datasets and native packages before assembling the integration
kits and exporting PMTiles with the shared browser preview. All editions use
the same region selector and map-key layout.

As with Norway, source extracts, elevation tiles and working databases are
rebuildable local data. Git carries configurations, source locks, validation
records and public download manifests. Cloudflare R2 serves the finished
integration kits, Garmin images and browser previews. The R2 delivery inventory
records the exact sizes and checksums of the downloadable kits and images.

### Crete, Cyprus and Malta

Crete uses the 17 November 2026 Geofabrik Greece extract clipped to the
island group, including Gavdos. Cyprus and Malta use their own Geofabrik
extracts from the same date. Cyprus covers the whole island and Malta covers
Malta, Gozo and Comino in a single edition. The offline glyph range for
Greek labels is recorded in the viewer asset lock.

These editions use the same 20 m contours, Copernicus GLO-30, storage rules,
app integration kits and regional preview format as the other Mediterranean
island maps. Garmin family IDs are 4846, 4847 and 4848 respectively.

## Canary Islands and Madeira

The Canaries are a single edition covering all eight islands, plus Lobos and
smaller islets. Geofabrik supplies a dedicated extract. Madeira is a separate
edition covering Madeira, Porto Santo, the Desertas and the Selvagens.
Its OpenStreetMap data comes from the clipped Portugal extract. Both use
the 17 November 2026 snapshots, Copernicus GLO-30 and 20 m contours.
The Canaries use REGCAN95 / UTM 28N and Madeira uses PTRA08 / UTM 28N.
Garmin family IDs are 4849 and 4850 respectively.

The storage and publication workflows follow the existing island editions.
Git keeps configuration, verification and provenance. Rebuildable inputs
and working databases stay local. Cloudflare R2 serves the integration kits,
Garmin images and browser previews.

## Pilgrimage routes and December area maps

This batch adds five route-corridor walking maps and four geographic area maps.
The route maps include only published linework and use a 10 km buffer; no straight
connectors are invented between disconnected tracks. The area maps deliberately
do not present a single highlighted walk.

| Edition | Type | Displayed route | Coverage | Garmin family |
| --- | --- | ---: | ---: | ---: |
| Via Podiensis | Walk | 785.28 km | 11,934.7 km² | 5006 |
| Via Tolosana & Camino Aragonés | Walk | 1,032.74 km | 14,691.8 km² | 5007 |
| Via di Francesco | Walk | 585.61 km | 6,913.6 km² | 5008 |
| Camino Ignaciano | Walk | 680.55 km | 11,296.1 km² | 5009 |
| Fátima Ways | Walk | 661.54 km | 9,919.7 km² | 5010 |
| Quebrada de Humahuaca | Area | — | rectangular area profile | 5011 |
| Mount Kenya | Area | — | rectangular area profile | 5012 |
| Mount Fuji & Five Lakes | Area | — | rectangular area profile | 5013 |
| Tiger Leaping Gorge | Area | — | rectangular area profile | 5014 |

The OSM and terrain builds use the common 4 December 2026 Geofabrik snapshot.
Via Podiensis, Via Tolosana/Camino Aragonés and Via di Francesco are derived from
pinned OpenStreetMap route relations. Camino Ignaciano uses all 27 official stage
tracks plus the official stage 25B variant. Fátima Ways includes the four routes
for which the route authority publishes complete downloadable GPX tracks: Tagus,
Nazaré, North and Candeeiros. Raw downloads remain ignored under `data/regions`;
the committed route overlays, checksums and source URLs are recorded in each
edition's `boundary-source.json`.

```sh
export PYTHONPATH=work/python
python3 scripts/prepare_pilgrimage_and_area_maps.py
python3 scripts/build_pilgrimage_and_area_maps.py --sources-only
python3 scripts/build_pilgrimage_and_area_maps.py
```

The preview catalogue groups the five walks under Western Europe and places the
four areas under South America, Africa and Asia respectively.

## UK and Ireland National Parks

This collection adds all 15 National Parks in the United Kingdom and the eight
National Parks in the Republic of Ireland as individual offline editions. Each
map includes the park and a buffered approach area, a visible park outline,
Copernicus GLO-30 terrain, 20 m contours, hillshade and a national projected
grid. UK editions use British National Grid; Irish editions use Irish
Transverse Mercator.

| Country | Editions | Garmin family IDs |
| --- | --- | --- |
| England | Lake District; Peak District; Yorkshire Dales; North York Moors; Northumberland; Dartmoor; Exmoor; New Forest; South Downs; The Broads | 5015–5024 |
| Wales | Eryri; Bannau Brycheiniog; Pembrokeshire Coast | 5025–5027 |
| Scotland | Cairngorms; Loch Lomond & The Trossachs | 5028–5029 |
| Ireland | Burren; Connemara; Glenveagh; Killarney; Wicklow Mountains; Wild Nephin; Dowth & Brú na Bóinne; Páirc Náisiúnta na Mara, Ciarraí | 5030–5037 |

The established parks use pinned OpenStreetMap protected-area or national-park
relation geometry and the 5 December 2026 Geofabrik extracts. At publication,
official digital statutory boundary data was not available for the two newest
Irish parks. Dowth & Brú na Bóinne therefore uses an illustrative focus area
around Dowth, while Páirc Náisiúnta na Mara, Ciarraí uses an illustrative union
of the component locations published by the National Parks and Wildlife
Service. Their `boundary-source.json` records explicitly state that these are
not statutory boundaries.

```sh
export PYTHONPATH=work/python
python3 scripts/prepare_uk_ireland_national_parks.py
python3 scripts/build_uk_ireland_national_parks.py --sources-only
python3 scripts/build_uk_ireland_national_parks.py
python3 scripts/stage_uk_ireland_national_parks.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide
```

Publication uses the shared collection release workflow to upload and verify
the previews, mobile bundles and Garmin images, update the Worldwide catalogue,
regenerate the OpenBareMap home page, maps index, National Parks page and
sitemap, deploy both Pages sites, and record the release in all three Git
repositories. The resulting catalogue contains 206 maps, including 84 maps on
the National Parks page.

## UK and Ireland long-distance trails

Five route-corridor editions cover the complete South West Coast Path, West
Highland Way, Kerry Way, Dingle Way and Wicklow Way. Each map follows the
complete pinned OpenStreetMap hiking relation, including mapped alternatives,
and clips the map to a 10 km corridor around that linework. No straight
connectors are inserted across gaps or between alternatives.

The source snapshot is the 5 December 2026 Geofabrik release. The measured
display linework is 1,064.9 km for the South West Coast Path, 153.6 km for the
West Highland Way, 221.4 km for the Kerry Way, 163.2 km for the Dingle Way and
128.5 km for the Wicklow Way. These figures measure every distinct way in the
pinned relations, so they can be longer than a published end-to-end distance
where an OpenStreetMap relation contains alternatives.

UK maps use British National Grid; Irish maps use Irish Transverse Mercator.
All five editions use Copernicus GLO-30 terrain, 20 m contours, mobile build
`r3`, Garmin package `2.0.0-r1` and Garmin family IDs 5038–5042. They appear in
the Long-distance walks collection under United Kingdom & Ireland, increasing
the complete catalogue to 211 maps.

```sh
export PYTHONPATH=scripts:work/python
python3 scripts/prepare_uk_ireland_trails.py
python3 scripts/build_uk_ireland_trails.py --sources-only
python3 scripts/build_uk_ireland_trails.py
python3 scripts/stage_uk_ireland_trails.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide
```

## British long-distance routes

This batch adds six formally mapped British long-distance routes in nine
route-corridor editions: Hadrian’s Wall Path and Great Glen Way as individual
maps; the complete Coast to Coast Path as one map; and Pennine Way, Offa’s Dyke
Path and Southern Upland Way as two-map sets. Numbered titles use the established
`Route 1/X Section` convention, and every set has combined iOS, Android and
Garmin downloads as well as its individual map pages.

The route overlays expand pinned OpenStreetMap walking relations from the 5
December 2026 Geofabrik extracts. Each map is clipped to a 10 km corridor around
the actual linework; no straight connectors are invented. The route relations,
source checksums, measured length and coverage checksum are recorded in each
edition’s `boundary-source.json`. All maps use British National Grid,
Copernicus GLO-30 terrain, 20 m contours, mobile build `r3`, Garmin package
`2.0.0-r1` and dedicated Garmin family IDs in the 5079–5089 range.

```sh
export PYTHONPATH=scripts:work/python
python3 scripts/prepare_british_long_routes.py
python3 scripts/build_british_long_routes.py --sources-only
python3 scripts/build_british_long_routes.py
python3 scripts/stage_british_long_routes.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide
python3 scripts/build_map_set_packages.py \
  --sets pennine-way offas-dyke-path southern-upland-way \
  --catalog work/british-long-routes-publication/app-bundles-catalog.json \
  --garmin-manifests work/british-long-routes-publication/garmin-manifests --upload
```

The shared collection publisher must regenerate and verify the Worldwide app
catalogue, canonical regional grouping, Explore pages, map-set pages and
packages, OpenBareMap sitemap, download statistics, Pages deployments and all
three Git repositories. These are required release outputs.

## Ireland and UK priority trail tranche

Nine route-corridor editions add North Downs Way, Speyside Way, Burren Way,
Sheep’s Head Way, Glyndŵr’s Way, Peddars Way & Norfolk Coast Path, the Galway
and Mayo sections of the Western Way, and Causeway Coast Way. Western Way is a
two-map route set with combined iOS, Android and Garmin downloads. Every map
uses a 10 km corridor around the complete formally mapped linework and leaves
real source gaps unconnected.

The British, Northern Irish and Western Way Galway routes expand recursively
pinned OpenStreetMap relation families. Burren Way, Sheep’s Head Way and
Western Way Mayo use Sport Ireland’s official CC BY 4.0 trail geometry. Current
official closure or reroute notices are recorded in route provenance; the
offline map does not replace live safety information.

All nine maps enable permanent-ice processing and require a locked-source audit
that records glacier and permanent-snow counts independently, including zero
results. A named-summit audit records every named peak and volcano inside each
map; the Garmin gate requires rendered summit points except on the deliberately
flat Peddars Way & Norfolk Coast Path and Causeway Coast Way editions.

```sh
export PYTHONPATH=scripts:work/python
python3 scripts/build_ireland_uk_trail_tranche.py --sources-only --jobs 2
python3 scripts/build_ireland_uk_trail_tranche.py --resume --jobs 2
python3 scripts/stage_ireland_uk_trail_tranche.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
python3 scripts/build_map_set_packages.py \
  --sets western-way \
  --catalog work/ireland-uk-trail-tranche-publication/app-bundles-catalog.json \
  --garmin-manifests work/ireland-uk-trail-tranche-publication/garmin-manifests \
  --upload
```

The coordinated publication pass must upload and read back all map assets and
the Western Way set packages, rebuild both app catalogues, refresh the Ireland
& British Isles Explore group, coverage previews, sitemap and download stats,
deploy both Pages sites, push all three repositories, and remove temporary
build inputs only after verification.

## Further UK and Ireland long-distance trails

Eight route-corridor editions add Yorkshire Wolds Way, Pennine Bridleway, John
Muir Way, Fife Coastal Path, Rob Roy Way, St Cuthbert’s Way, Mourne Way and the
National Famine Way. Pennine Bridleway is explicitly described as a multi-use
National Trail for walkers, cyclists and horse riders and retains its main line,
Mary Towneley Loop and Settle Loop. St Cuthbert’s Way is built from both the
England and Scotland extracts. Every edition is listed individually in the
Long-distance walks collection.

The seven British and Northern Irish routes expand pinned OpenStreetMap
relation families. National Famine Way uses Sport Ireland’s official CC BY 4.0
TrailID 1400 geometry. Formally mapped alternatives on Fife Coastal Path and
Rob Roy Way are retained; real gaps are left unconnected. Each map uses a 10 km
corridor around all retained linework and records route sources, checksums and
measured length in `boundary-source.json`.

All eight maps enable permanent-ice processing and require a locked-source
audit that separately records glacier and permanent-snow counts, including
explicit zero results. Named peaks and volcanoes inside each coverage polygon
are audited and rendered; only the deliberately low-level National Famine Way
waives the named-summit requirement. Tidal, diversion and mountain-navigation
warnings remain attached to the relevant map metadata.

```sh
export PYTHONPATH=scripts:work/python
python3 scripts/build_uk_ireland_next_trails.py --sources-only --jobs 2
python3 scripts/build_uk_ireland_next_trails.py --resume --jobs 2
python3 scripts/stage_uk_ireland_next_trails.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
```

The coordinated publication pass must upload and read back all 24 platform
assets, rebuild both catalogues and the Long-distance walks collection, refresh
the Ireland & British Isles group, coverage previews, sitemap and download
statistics, deploy both Pages sites, push all three repositories, and clean
temporary release inputs only after live verification.

## Scotland and Ireland route expansion

Ten standalone route-corridor editions implement the 20 December 2026 route
audit: Kintyre Way, Arran Coastal Way, Loch Lomond & Cowal Way, Borders Abbeys
Way, Romans and Reivers Route, Barrow Way, Royal Canal Way, Sligo Way, South
Leinster Way and Blackwater Way. Each is a complete named route in one map and
publishes one canonical GPX. All ten appear under Ireland & British Isles and
Long Distance Walks. None belongs to Caminos, Islands or National Parks.

The maps intentionally stand alone rather than forming a route set. In
particular, the three western Scotland routes are useful neighbours but require
ferry or road transfers and are not one formal continuous walk. Blackwater Way
is retained as its formal parent route, recursively expanding the Avondhu and
Duhallow relation members rather than inventing a connecting line.

The route overlays use pinned OpenStreetMap relation families and the 9
December 2026 Scotland and all-island Geofabrik extracts. Each map is clipped
to a 10 km corridor around the mapped linework. The source record preserves
relation versions, checksums, measured length, official scope and current
warnings. South Leinster Way includes Sport Ireland's current closure notice
for the Carrick-on-Suir–Piltown section; coastal, canal and river routes carry
their relevant tide or temporary-diversion advice.

Every edition enables glacier and permanent-snow processing and records both
locked-source counts, including explicit zero results. Named mountains are
audited and retained where the corridor contains them; the deliberately flat
Barrow Way and Royal Canal Way do not require a summit feature. The standard
hiking-route, track/path, natural-line, water-name, boundary and transport
layers are included in mobile, Garmin and preview builds. Preview pages use the
shared key with the named route overlay and the 10 km coverage boundary.

```sh
export PYTHONPATH=scripts:work/python
python3 scripts/stage_uk_ireland_route_expansion.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide --preflight
python3 scripts/build_uk_ireland_route_expansion.py --sources-only --jobs 2
PYTHONPATH=work/python python3 scripts/audit_catalogue_permanent_ice.py \
  --output maintenance/permanent-ice-audit-2026-12-20.json
python3 scripts/sync_permanent_ice_policy.py
python3 scripts/build_uk_ireland_route_expansion.py --resume --jobs 2
python3 scripts/stage_uk_ireland_route_expansion.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide
python3 scripts/stage_uk_ireland_route_expansion.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide --publish-release
```

The coordinated publication pass uploads and reads back the ten mobile bundles,
ten Garmin images, previews and ten GPX files; rebuilds both catalogues, the
route manifest, area pages, sitemap and statistics routes; deploys the Pages
sites and download-statistics Worker; imports the Worldwide fallback; and
commits and pushes all three repositories.

## Iberian Camino expansion

Nine route-corridor editions extend the Camino catalogue: Camino Finisterre and
Muxía; four Vía de la Plata sections from Seville to Granja de Moreruela; three
Camino Mozárabe maps covering the Almería, Granada, Málaga, Jaén, Córdoba,
Mérida and Trujillo linework; and a combined Camino Lebaniego–Vadiniense map.
Each edition uses a 10 km corridor around the complete pinned OpenStreetMap
relation linework. Geographic clips divide the long Vía de la Plata and
Granada–Mérida relations at named map boundaries without inventing connectors.

The Finisterre map retains both destination branches and the coastal connection.
The Mozárabe maps retain the Tocón de Quéntar, Málaga, Jaén and Trujillo
branches. The distinct Camino Lebaniego Castellano is deliberately excluded
from the requested Lebaniego–Vadiniense connection and recorded as such in
provenance. Garmin family IDs 4997–5005 are reserved for these maps.

Prepare the route files and registries with
`PYTHONPATH=scripts:work/python python3 scripts/prepare_iberian_camino_expansion.py`.
Lock inputs with `scripts/build_iberian_camino_expansion.py --sources-only`, then
run the same command without that option to build all nine editions. Stage or
publish with `scripts/stage_iberian_camino_expansion.py`, using current clean
Website and Worldwide checkouts and the shared collection release procedure.

## Nordic and Atlantic walking editions

Central Kungsleden extends the existing Northern Kungsleden at Saltoluokta. It runs via Kvikkjokk and Jäkkvik to Ammarnäs, where Southern Kungsleden continues to Hemavan. The two downloads use the same checked Swedish OpenStreetMap snapshot. The route audit checks the summer stage relations, including the mapped crossings within those relations.

Sarek & Padjelanta covers the Padjelantaleden between Ritsem and Kvikkjokk and the backcountry of both parks. The marked route overlay in the coverage graphic represents the Padjelantaleden. Sarek coverage includes off-trail mountain terrain. Oulanka & Karhunkierros covers the full trail to the Saarua trailhead in eastern Ruka and the shorter walks from Juuma.

East Iceland & Víknaslóðir and Iceland – Tröllaskagi are grouped with the existing Iceland editions under Western Europe. Greenland – Arctic Circle Trail is filed under Atlantic Islands and covers the main Kangerlussuaq–Sisimiut route. The coverage graphic follows the overland route through the new Itinneq bridge. It omits the canoe crossing, ford, old bridge and parallel ATV detours from the highlight.

Run `PYTHONPATH=work/python python3 -u scripts/build_nordic_atlantic_walking.py` to acquire inputs and build, or add `--sources-only` to lock sources and audit the trail relations. Stage with `scripts/stage_nordic_atlantic_walking.py` and the current website and Worldwide release checkouts. Review the coverage graphics, Garmin background, ice and the staged release before publishing.

## Australia and New Zealand trails

This batch adds 24 maps under the canonical Oceania group. Three long routes
are numbered map sets using the established `Route 1/X Section` convention:
Bibbulmun Track 1/4–4/4, Australian Alps Walking Track 1/3–3/3 and Te Araroa
1/11–11/11. Great Ocean Walk, Cape to Cape Track, Paparoa Track, Lake
Waikaremoana Track and Queen Charlotte Track are individual route-corridor
maps. Rakiura / Stewart Island is a broader walking-area map with the Rakiura
Track separately outlined.

Te Araroa uses the official 2026–27 GPS release from Te Araroa Trust. The other
routes use pinned OpenStreetMap hiking relation geometry and record the relation
and checksum in `boundary-source.json`. Route editions use a 10 km coverage
buffer. Garmin family IDs 5055–5078 are reserved consecutively.

```sh
export PYTHONPATH=scripts:work/python
python3 scripts/prepare_oceania_trails.py
python3 scripts/build_oceania_trails.py --sources-only
python3 scripts/build_oceania_trails.py
python3 scripts/stage_oceania_trails.py \
  --website-repo /path/to/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide
python3 scripts/build_map_set_packages.py \
  --sets bibbulmun-track australian-alps-walking-track te-araroa \
  --catalog work/oceania-trails-publication/app-bundles-catalog.json \
  --garmin-manifests work/oceania-trails-publication/garmin-manifests --upload
```

Before publication, verify the `1/X` member names in the app catalogue and set
pages, all three complete-set packages, individual downloads, Explore cards,
the 258-map count, the canonical Oceania grouping, the OpenBareMap sitemap and
the download-statistics catalogue. The shared collection publisher performs
the catalogue merge, coverage pages, sitemap and statistics updates; these are
required release outputs rather than optional website follow-up.

## December 2026 polyline trails

The December 2026 polyline batch adds 62 new public map IDs and converts the
existing Abel Tasman edition to a route corridor, bringing the website and
both live BareGPS Worldwide catalogues to 318 maps. The catalogue expansion
was published after BareGPS Worldwide 2.0.2 reached the App Store on 8 December
2026.
The batch contains the Continental Divide Trail, GR20, Via Alpina, Wales Coast
Path, Arizona Trail, Pacific Northwest Trail, Tour du Mont Blanc, the ten
walking New Zealand Great Walks, St Olav Ways, Laugavegur & Fimmvörðuháls,
Heysen Trail and MacLehose Trail. Jeju Olle remains held because the available
ODbL geometry does not yet contain the complete official course network.

Via Alpina and St Olav overlays use pinned OpenStreetMap relation families.
The earlier Via Alpina GPX and St Olav KML references are not redistributed.
Every public route edition has a formal polyline and 10 km route corridor.

```sh
export PYTHONPATH=scripts
.venv/bin/python scripts/prepare_pending_polyline_trails.py
.venv/bin/python scripts/promote_pending_polyline_trails.py
.venv/bin/python scripts/build_pending_polyline_trails.py --jobs 2
.venv/bin/python scripts/stage_pending_polyline_trails.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
.venv/bin/python scripts/build_map_set_packages.py \
  --sets continental-divide-trail via-alpina-red-trail wales-coast-path \
    arizona-trail pacific-northwest-trail new-zealand-great-walks \
    st-olav-ways heysen-trail \
  --catalog work/pending-polyline-trails-publication/app-bundles-catalog.json \
  --garmin-manifests work/pending-polyline-trails-publication/garmin-manifests \
  --upload
.venv/bin/python scripts/stage_pending_polyline_trails.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide \
  --publish-web-only
```

`--defer-app-catalogues` makes each new area page state that its in-app listing
is pending while retaining the direct Garmin and developer bundle downloads.
`--publish-web-only` uploads and verifies the individual downloads and previews;
regenerates the Explore pages, map directory, statistics and sitemap; deploys
both Pages sites; and commits the OpenBareMap and website repositories. Build
and upload the complete map-set packages with the preceding command before
publication. The web-only publisher snapshots both live app catalogues and
verifies that they remain byte-for-byte unchanged. Do not copy the expanded
staged catalogues into either app repository until the compatible iOS release
is live.

## German trails and combined Pyrenees crossings

Eight German long-distance trails are published as independent maps: Rheinsteig,
Moselsteig, Eifelsteig, Goldsteig, Westweg, Malerweg, Harzer Hexenstieg and
Rennsteig. They are not a map set and must not receive numbering or a combined
download. Goldsteig retains its northern and southern main routes, Westweg its
official principal variants, and Harzer Hexenstieg its Brocken alternative.
The official Eifelsteig relation briefly crosses Belgium, Goldsteig reaches
Austria, and Westweg reaches Switzerland; their route extraction, basemap
sources and catalogue country labels must retain those cross-border sections.

GR10 and GR11 share one standalone Pyrenees download. The overlay contains two
separately named features, while the map footprint is the union of their 10 km
corridors rather than the rectangular footprint of the broad Pyrenees area map.
All nine maps use pinned OpenStreetMap relation geometry and Garmin family IDs
5153–5161.

```sh
export PYTHONPATH=scripts:work/python
.venv/bin/python scripts/prepare_german_pyrenees_trails.py
.venv/bin/python scripts/build_german_pyrenees_trails.py --sources-only
.venv/bin/python scripts/build_german_pyrenees_trails.py
.venv/bin/python scripts/stage_german_pyrenees_trails.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide
```

Every individual map belonging to either a route set or a map collection must
show `<Set title> Main Page` below the primary map actions, with only `Main
Page` linked to the set landing page. The shared website staging code generates
these backlinks for new pages and updates every existing set-member page. A new
map workflow must still decide explicitly whether the map is independent or a
member of an existing or new set; German trail geography alone does not imply a
set.

## French GR routes

GR34 is a seven-map route set because its formal 2,000 km-plus Sentier des
Douaniers alignment is too large for one practical offline map. Its member
labels must remain in this exact sortable form: `GR34 1/7 Mont
Saint-Michel–Erquy` through `GR34 7/7 Le Tour-du-Parc–Saint-Nazaire`. The split
uses the ordered child relations of OSM superroute 7790332; do not make
distance-only cuts or include approach and alternative roles as extra stages.
The set page supplies complete iOS, Android and Garmin packages, and every
member page links back to `GR34 Main Page`.

GR70 Stevenson, GR367 Sentier Cathare, GR21 Littoral de la Normandie and GR400
Tour du Volcan Cantalien each fit one standalone map. GR70 excludes approach
members, GR367 retains its formal alternative, and GR400 retains all five
formal loops. A multi-branch or loop network must use meaningful named
endpoints or loop-group labels in its coverage graphic; do not describe it with
an invented linear start, midpoint and finish. Low coastal corridors may set
`requireSummitFeatures` to false, but mountain routes retain the Garmin summit
feature check.

The batch uses the dated 7 December 2026 Geofabrik extracts, a 10 km route
corridor and reserved Garmin family IDs 5162–5172:

```sh
export PYTHONPATH=scripts:work/python
.venv/bin/python scripts/prepare_french_grs.py
.venv/bin/python scripts/build_french_grs.py --sources-only
.venv/bin/python scripts/build_french_grs.py
.venv/bin/python scripts/stage_french_grs.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo /path/to/BareGPS-Worldwide
```

## Priority GR routes in France, Spain, Portugal and Andorra

The next ten formal route-corridor maps are GR54 Tour de l’Oisans et des
Écrins, GR58 Tour du Queyras, GR52 Traversée du Mercantour, GR738 Haute
Traversée de Belledonne, GR30 Tour des Volcans et Lacs d’Auvergne, GR15
Sendero Prepirenaico, GR107 Camí dels Bons Homes, GR13 Via Algarviana, GR50
Peneda-Gerês and GRP Volta a Andorra. Each currently fits one practical map,
so all ten are standalone editions rather than map sets.

Every route uses pinned OpenStreetMap relation geometry and a 10 km corridor.

```sh
export PYTHONPATH=scripts:work/python
.venv/bin/python scripts/prepare_gr_priority_routes.py
.venv/bin/python scripts/build_gr_priority_routes.py --sources-only
.venv/bin/python scripts/build_gr_priority_routes.py
.venv/bin/python scripts/stage_gr_priority_routes.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
```

## GR5 and the Canary and Spanish GR routes

This batch adds 16 formal route-corridor maps. The Alpine GR5 from
Saint-Gingolph to Nice is a five-map route set. GR131 is a seven-map route set,
with one numbered member for each implemented Canary Island route: Lanzarote,
Fuerteventura, Gran Canaria, Tenerife, La Gomera, La Palma and El Hierro.
GR130, GR132, GR141 and GR93 each fit one standalone map.

The route-set member labels must retain the sortable forms `GR5 1/5
Saint-Gingolph–Les Houches` through `GR5 5/5
Saint-Étienne-de-Tinée–Nice`, and `GR131 1/7 Órzola–Playa Blanca` through
`GR131 7/7 Tamaduste–Orchilla`. GR5 is grouped under European Alps; GR130,
GR131 and GR132 under Atlantic Islands; and GR141 and GR93 under Western
Europe. All remain classified as long-distance trails because every edition
has a formal route polyline.

The dated French, Swiss, north-west Italian, Spanish and Canary Geofabrik
extracts and seven exact GR5 relation snapshots are pinned build inputs. The
neighbouring-country extracts keep the full 10 km Alpine corridor intact at
national borders. The GR5 Tignes–Briançon relation currently contains
disconnected mapped components; the release preserves those formal components
and does not invent straight connectors across gaps. Every map uses a 10 km
route corridor and Garmin family IDs 5194–5209.

```sh
export PYTHONPATH=scripts:work/python
.venv/bin/python scripts/build_next_gr_routes.py --sources-only
.venv/bin/python scripts/build_next_gr_routes.py
.venv/bin/python scripts/stage_next_gr_routes.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
.venv/bin/python scripts/build_map_set_packages.py \
  --sets gr5 gr131 \
  --catalog work/next-gr-routes-publication/app-bundles-catalog.json \
  --garmin-manifests work/next-gr-routes-publication/garmin-manifests \
  --upload
.venv/bin/python scripts/stage_next_gr_routes.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
```

The second staging pass records the uploaded complete-set package manifests
before publication. Final checks must cover all 16 individual pages and
downloads, the two set pages and all three aggregate packages per set, both app
catalogues, the canonical Explore groups, sitemap, statistics and all three Git
repositories.

## Alta Via 1, Alta Via 2, Via degli Dei and the Pyrenees HRP update

Alta Via 1, Alta Via 2 and Via degli Dei are independent Italian
long-distance-trail maps, not a map set. Alta Via 1 and 2 are grouped under
European Alps; Via degli Dei is grouped under Western Europe. Their route
overlays use only the principal OpenStreetMap relation members: optional
branches are excluded unless they form part of the defined route scope. Via
degli Dei is assembled from its six principal stage relations, with no invented
connectors.

The existing stable map ID `gr10-gr11-pyrenees` is retained and advanced to map
version 2.0.1 and Garmin revision 2.0.1-r1. Its name becomes `GR10, GR11 & HRP
Pyrenees`, and its overlay contains three separately labelled lines. The HRP
uses the principal `HRP Principale` super-route; the separate alternative
network is excluded. Its outer map bounds remain effectively unchanged.

```sh
export PYTHONPATH=scripts:work/python
.venv/bin/python scripts/build_alta_via_via_degli_dei_hrp.py --sources-only
.venv/bin/python scripts/build_alta_via_via_degli_dei_hrp.py
.venv/bin/python scripts/stage_alta_via_via_degli_dei_hrp.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
```

For any versioned map update, do not accept an existing active map, mobile
package, Garmin report or preview work directory merely because it exists.
Check that `mapVersion`, `storageRevision`, `garminPackageRevision` and preview
`dataOrigin` match the new profile. Move stale derived outputs aside and rebuild
them. Preview origins must be generated from `profile(region)['mapVersion']`,
never from a hard-coded version. Final staging must update the unique catalogue
count, sitemap, website statistics catalogue and all affected download URLs.

## Sentiero Italia CAI

Sentiero Italia is one 21-map route set. Its member labels use the exact sortable
form `Sentiero Italia N/21 From–To`; the number follows the common route name and
no square brackets are used. The complete iOS, Android and Garmin packages must
contain all 21 members in walking order. The first two maps are catalogued under
Western Europe with maps 3–21, so the complete route remains together in every
catalogue and Explore view. The Long-distance Walks page presents one regional
entry that links to the complete set page. Never split a route set across
canonical website areas or divide its aggregate downloads to match the terrain
crossed by individual stages.

The route overlay is assembled from the 499 distinct stage geometries published
on the [official CAI stage sheets](https://sentieroitalia.cai.it/en/the-trail/stage-sheets/).
Keep every official line and genuine gap exactly as published. Do not invent
connectors between disconnected components. Split an oversized official letter
group only at an official stage boundary, and verify that every acquired stage
is assigned exactly once. Place catalogue and preview centres on an actual route
component; a polygon or multi-line centroid can fall in the sea or between
disconnected variants. Add a contextual detailed-coverage specification for
every new route member before website staging.

Every member receives the normal permanent-ice audit, including explicit zero
results. The current reviewed policy retains Calderone and Alpine glaciers and
permanent snow, while recording researched false-positive OSM IDs in the region
profile. Re-run the audit whenever the locked OpenStreetMap source changes.

```sh
export PYTHONPATH=scripts:work/python
python3 scripts/prepare_sentiero_italia.py
python3 scripts/build_sentiero_italia.py --sources-only
python3 scripts/build_sentiero_italia.py
python3 scripts/stage_sentiero_italia.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
python3 scripts/stage_sentiero_italia.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide \
  --publish-release
```

The normal staging and publication gates still apply: validate the 21 individual
pages and downloads, the single complete map-set page and its three aggregate
packages, both app catalogues, all regional Explore entries, the 399-map sitemap
and statistics catalogue, and all three Git repositories. After live readback,
remove acquired HTML, raw source extracts, build databases and temporary
publication folders while retaining the committed official route geometry,
source locks, checksums, manifests and reproducibility records.

## Next European long-distance routes

This batch adds 42 formal route-corridor editions. Ten are independent maps:
GR53 Vosges du Nord, GR68 Tour du Mont Lozère, GR91 Traversée du Vercors,
Lechweg, Beara Way, Cotswold Way, Cleveland Way, Thames Path, The Ridgeway and
South Downs Way. The remaining 32 editions form eight complete numbered route
sets: Pieterpad (2), Slovenian Mountain Trail (3), Main Beskid Trail (3), GR99
Camino Natural del Ebro (4), GR4 (5), GR6 (6), GR7 France (5) and GR9 (4).
Independent routes must not receive batch numbering or a combined batch
download. Each route set must have complete iOS, Android and Garmin aggregate
packages and a set-page backlink on every member page.

The route overlays are pinned OpenStreetMap relation families and preserve
formal alternatives and genuine gaps without invented connectors. Each edition
uses the strict `Route name N/X From–To` form when it belongs to a multi-map
route. The German, Austrian, Irish, British, Dutch, Slovenian, Polish, Spanish,
Andorran and French source extracts needed by each corridor are listed
explicitly in its profile. French routes use the intersecting regional
Geofabrik extracts rather than the whole-country archive.

Glacier and permanent-snow handling is a mandatory release gate for all 42
editions, including routes that appear low or non-mountainous. Keep
`permanentIce` enabled, run the catalogue audit against the locked source, and
record both positive and zero counts. Research every detected feature before
publication; a false positive must be identified explicitly in
`permanentIceExcludedOSMIds` with a source note. Do not stage or publish while
an audit finding is unresolved.

```sh
export PYTHONPATH=scripts:work/python
.venv/bin/python scripts/prepare_next_european_routes.py
.venv/bin/python scripts/build_next_european_routes.py --sources-only --resume --jobs 2
.venv/bin/python scripts/build_next_european_routes.py --resume --jobs 2
regions=$(.venv/bin/python -c \
  'from regions import NEXT_EUROPEAN_ROUTES; print(" ".join(NEXT_EUROPEAN_ROUTES))')
.venv/bin/python scripts/audit_catalogue_permanent_ice.py \
  --regions $regions \
  --output maintenance/permanent-ice-audit-YYYY-MM-DD.json
.venv/bin/python scripts/stage_next_european_routes.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
```

Before publication, validate all 42 pages and packages, the eight set pages and
all 24 aggregate set downloads, both app catalogues, Explore groups, sitemap,
statistics catalogue, responsive layouts and all three Git repositories. The
coordinated `--publish-release` pass must upload and read back the release,
deploy the sites and statistics Worker, sync the Worldwide fallback, commit and
push all three repositories, and finish with the normal R2, Git LFS and local
intermediate-file cleanup.

## European route wave and Torres del Paine W & O

This release adds 24 independent route-corridor editions. Five long European
routes are split at defensible route locations and published as complete
numbered sets: Baltic Coastal Hiking (6), Via Czechia North (4), Main Sudetes
Trail (2), Bohusleden (2) and the currently mapped Via Dinarica White Trail
(5). Sörmlandsleden, Rothaarsteig and Camino del Salvador each fit one map.

Torres del Paine receives two new, separately downloadable maps: **Torres del
Paine W Trek** and **Torres del Paine O Circuit**. Each is generated from its
own pinned route relation and has 10 km of topographic coverage on each side of
that trail. They are unnumbered because they are overlapping alternatives, not
successive sections. Their `Torres del Paine W & O Treks` collection page
provides complete iOS, Android and Garmin packages containing both route maps.
The existing broad `patagonia-torres-del-paine` park edition remains available
as a separate whole-park download and is not substituted into the collection.

Every ordered member uses the exact `Route name N/X From–To` form. Its set page
offers one complete package for each supported platform, and its individual
page provides Main Page, Start, Previous, Next and End navigation. The W and O
member pages link to their shared collection main page but do not claim a
previous/next sequence.

Pinned OpenStreetMap relation roots are 12635615, 9645842 and 9645763 for the
three national parts of Baltic Coastal Hiking; 16828381 for Via Czechia North;
951694 for the Main Sudetes Trail; 280016 for Bohusleden; 197845 for
Sörmlandsleden; 2018275 for Rothaarsteig; 2661682 for Camino del Salvador;
7388026 for the Via Dinarica White Trail; 2203617 for the W Trek; and 7705906
for the O Circuit. Genuine gaps and branches are preserved. The Lithuanian E9
and the Via Dinarica parent relation are described according to their verified
mapped scope; no line is invented to satisfy a broader promotional itinerary.

All 24 editions enable glacier and permanent-snow processing and require
explicit locked-source audit results, including zeros. Mountain routes retain
the named-summit and Garmin summit-feature gates. Low coastal and lowland
networks can disable the summit requirement only through their reviewed
profile. Local labels, Romanised glyph coverage, paths, tracks, trailheads,
access points, coverage graphics and previews are checked before staging.

```sh
export PYTHONPATH=scripts:work/python
python3 scripts/stage_next_route_wave.py --preflight \
  --website-repo /Users/davidowens/Documents/ChatGPT/appsbyonzy.dev/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
python3 scripts/prepare_next_route_wave.py
python3 scripts/build_next_route_wave.py --sources-only --resume --jobs 2
python3 scripts/build_next_route_wave.py --resume --jobs 2
python3 scripts/audit_catalogue_permanent_ice.py \
  --regions $(python3 -c 'from regions import NEXT_ROUTE_WAVE; print(" ".join(NEXT_ROUTE_WAVE))') \
  --output maintenance/permanent-ice-audit-2026-12-21.json
python3 scripts/stage_next_route_wave.py \
  --website-repo /Users/davidowens/Documents/ChatGPT/appsbyonzy.dev/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
```

After the individual packages are staged, build and upload the six aggregate
packages (five ordered route sets and the W/O collection), then stage again so
the set manifests and page sizes are recorded. The reviewed
`--publish-release` pass must publish and read back R2 assets and both
catalogues, deploy both Pages sites and the statistics Worker, sync the
Worldwide fallback, push all three repositories and verify every live map,
set, preview, GPX, sitemap and package URL.

## Seven global gap projects

This release adds eight editions across seven projects: Camino de Costa Rica,
Shikoku Henro, Otter Trail, Dientes de Navarino, Hebridean Way, separate Simien
and Rwenzori Mountains National Park maps, and a central Cordillera Real map for
Condoriri and Huayna Potosí. The five route editions use 10 km corridors. The
three mountain-area editions use protected-area or explicitly documented focus
footprints with buffered approaches.

Shikoku, Hebridean Way, Otter Trail and Dientes de Navarino use recursively
pinned OpenStreetMap relation families. Camino de Costa Rica uses the official
Asociación Mar a Mar GPX. Its Parismina boat transfer remains a separate line
part; it must never be converted into a walkable straight connector. Simien and
Rwenzori use pinned protected-area relation geometries. The Cordillera Real
footprint is explicitly described as an illustrative named-mountain focus area,
not a statutory boundary.

All eight maps keep permanent-ice rendering enabled. The locked-source audit
must record glacier and permanent-snow counts independently, including explicit
zero results, and every detected polygon must be reviewed before the policy is
accepted. Rwenzori and Cordillera Real are expected to require special scrutiny
because their current glaciation is both important and rapidly changing. Every
edition also receives a named-summit source audit and a rendered Garmin summit
gate so mountains are not published as anonymous points.

```sh
export PYTHONPATH=scripts:work/python
python3 scripts/prepare_global_gap_maps.py
python3 scripts/build_global_gap_maps.py --sources-only --resume --jobs 2
python3 scripts/build_global_gap_maps.py --resume --jobs 2
python3 scripts/stage_global_gap_maps.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide
```

Staging must refresh the eight detailed coverage graphics, both app catalogues,
the Caminos, Long-distance Walks and National Parks Explore pages, map counts,
statistics and the sitemap. Stop after local staging for review; upload and
deployment require the separate coordinated `--publish-release` pass.
## Worldwide famous-trail tranche

The December 2026 worldwide tranche adds the Colorado Trail, Great Divide
Trail, Bruce Trail, East Coast Trail, Walker’s Haute Route, Nordkalottleden,
Alpe-Adria Trail and Trans Bhutan Trail as twenty route-corridor editions.
Long trails are divided only on formal section or stage boundaries and are also
published as complete iOS, Android and Garmin route sets. The pinned OSM
relation families retain formal alternatives (including both Colorado
Collegiate routes and both Nordkalottleden southern branches), while the Bruce
Trail maps intentionally contain the nine main-trail relations and not the
side-trail network.

All twenty maps use 10 km corridors, Copernicus GLO-30 terrain, named-summit
audits and mandatory glacier/permanent-snow audits. Prepare, source-audit,
build and publish them with:

```sh
PYTHONPATH=scripts .venv/bin/python scripts/prepare_worldwide_famous_trails.py
PYTHONPATH=scripts .venv/bin/python scripts/build_worldwide_famous_trails.py --sources-only --jobs 2
PYTHONPATH=scripts .venv/bin/python scripts/build_worldwide_famous_trails.py --resume --jobs 2
PYTHONPATH=scripts .venv/bin/python scripts/stage_worldwide_famous_trails.py --publish-release
```

## North Country, Superior Hiking and original International Appalachian Trail

The 21 December 2026 North American route wave adds 19 route-corridor editions. North Country Trail is an ordered 13-map set from North Dakota to Vermont, Superior Hiking Trail is a two-map set along Minnesota’s North Shore, and the original connected International Appalachian Trail is a four-map set through Maine, New Brunswick and Québec to Cap Gaspé. All member names carry their route position, and each set has a main page, complete platform packages, combined GPX and Main page / Start / Previous / Next / End navigation.

The displayed lines expand pinned OpenStreetMap route relations under ODbL and are checked against the relevant route bodies. The New Brunswick IAT relation’s bundled Maine approach is separated at the international boundary; Québec is divided between the formal inland and coastal relation groups. Mapped gaps and alternatives are retained, and no straight connectors are invented. Every edition receives a 10 km corridor, named-summit and explicit glacier/permanent-snow audits, detailed route narrative, contextual preview and GPX download. See `docs/north-american-route-wave-2026-12-21.md` for the release audit and source links.

