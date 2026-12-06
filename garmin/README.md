# OpenBareMap for Garmin

OpenBareMap supplies display-only Garmin maps for Ireland, England & Wales, Scotland, Sierra Nevada (Spain), the Pyrenees, the Dolomites, the Faroe Islands, Southern Norway, Central Norway and Northern Norway. Ireland's current Garmin package is **2.0.2-national-trails-r1**. The [root download table](../README.md#downloads-and-incorporation-instructions) links every current image and its regional installation instructions. Regional Garmin publication records in [distribution](../distribution/app-bundles-v1/garmin/) record downloads and checksums. Finished Garmin images are hosted on Cloudflare R2, outside Git; see [storage and restoration](../README.md#file-storage-and-restoration).

## Native cartography

Green paths, brown tracks (including farm and forest access tracks) and red walking routes use equal **4-pixel dashed strokes**, transparent gaps and no white backing. Walking-route sections on roads use one red stroke. Ordinary roads remain visible before route markings appear. Tracks and paths describe mapped features; they do not establish public access rights.

Bridleways, cycleways, steps and cycling-route markings also use resolution 24. All these ordinary path and track categories share the same resolution-24 threshold, two stored detail steps beyond resolution 22. Ireland's 55 National Trails / Ways use a dedicated solid crimson 6-pixel line from resolution 20 through 24, so they remain identifiable at useful overview scales. Buildings are limited to resolution 24. Garmin firmware, map themes, detail settings and screen characteristics determine the actual display scale; stored resolutions are not fixed metre-scale cutoffs.

| Native level | Resolution | Contours | Hiking lines | Buildings |
| --- | --- | --- | --- | --- |
| 0 | 24 | 20 m and 100 m | Ordinary hiking lines + National Trails / Ways | Yes |
| 1 | 23 | 20 m and 100 m | National Trails / Ways | No |
| 2 | 22 | 100 m | National Trails / Ways | No |
| 3 | 20 | 100 m overview | National Trails / Ways | No |
| 4 | 18 | None | No | No |
| 5 | 16 | None | No | No |

Native DEM supports Garmin relief shading. Colours match in day and night mode. Fonts, labels, symbols and terrain rendering differ from the mobile/web maps. Contours retain their 20 m spacing; Garmin close-detail elevation attributes use feet, so select metric elevation units when needed. Irish Grid lines and MapLibre raster hillshade are not exported. No turn-by-turn routing is included.

The editions have separate map family, tile and appearance-file identities. Every native section is transparent at priority 25, with generated sea, land and land cover clipped to its locked regional drawing footprint. Automatic rectangular background filler is omitted, allowing neighbouring editions to remain enabled together. Coast and land polygons remain present at overview levels. Sierra Nevada uses the exact park-plus-25-km footprint for its background and includes both boundary lines; rectangular tiles can retain additional source features outside that footprint.

## Sources and rebuilding

The locked OSM extracts, contour/land-cover inputs and elevation grids are authoritative. `config.json`, `style/`, `cartography.json` and `generate_typ.py` define the Ireland profile; other regional styles and configurations are in `regions/<region>/garmin/`. `map-identities.json` reserves disjoint identifiers. Each edition’s `render-coverage.lock.json` pins its drawing outline and source geometry. mkgmap r4924 and splitter r654 archives are pinned in `toolchain.lock.json`.

Restore sources with Git LFS before building. Use Java 21 and Python with the locked project's osmium dependency. The regional release builder verifies source and elevation checksums, creates complete source sections where needed, compiles the selected style, and inspects the native geometry, elevation, labels and hiking thresholds. Completed build checkpoints are verified before reuse.

```sh
export JAVA_HOME=/path/to/java-21
export OPENBAREMAP_BUILD_ROOT=/absolute/path/outside-cloud-storage/new-build-cache
PYTHONPATH=work/python python3 scripts/build_garmin_hiking_release.py --region ireland
PYTHONPATH=work/python python3 scripts/build_garmin_hiking_release.py --region england-wales
PYTHONPATH=work/python python3 scripts/build_garmin_hiking_release.py --region scotland
PYTHONPATH=work/python python3 scripts/build_garmin_hiking_release.py --region sierra-nevada
```

Build intermediates are ignored. Inspection records, native-level checks, foreign-background checks and the map-set identity/land checks accompany the accepted release. Exact bytes are pinned by checksums; byte-identical recompilation is not claimed. [Installation records](device-installations.json) describe actual device copies separately from the release and from hardware visual review.
