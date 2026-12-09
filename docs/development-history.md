# Development history and build workflow

This document records the development of OpenBareMap and the structure of its build pipeline. The [main README](../README.md) describes the available map and platform packages.

## 9 December 2026 · Catalogue-wide permanent-ice repair

Audited all 378 published editions against their locked sources and exact map
footprints. Twenty-eight maps omitted permanent ice despite containing mapped
glaciers or permanent snowfields. Their iOS, Android and Garmin editions were
rebuilt without changing accepted terrain or unrelated basemap layers. The
repair also refreshes the GR5, Pacific Crest Trail and Pacific Northwest Trail
complete-download sets.

Permanent-ice handling is now fail-closed: source geometry is counted on every
build, validation rejects an ice-disabled map with detected features, and each
edition records a machine-readable ice review. High Atlas glacier-tagged
features are deliberately rendered as permanent snowfields; two El Neverón
false positives are explicitly excluded by source ID. See the
[audit and workflow record](regional-editions.md#9-december-2026-catalogue-wide-permanent-ice-audit).

## 23 November 2026 · Nepal trekking maps

Everest & Khumbu adds the Lukla approaches, Everest Base Camp, Gokyo and the
Three Passes circuit. Annapurna adds the Circuit and Base Camp as a separate
edition. Both use 20 m contours, hillshade, mapped glaciers and permanent
snowfields. The Nepal build preserves original OSM place names in the
source extract and prepares Latin-script cartographic labels for the
Garmin, app and web outputs. See the [Nepal trekking guide](regional-editions.md#nepal-trekking).

## 23 November 2026 · Iceland and Patagonia

Built and structurally validated Southern Highlands, Torres del Paine and El
Chaltén & Los Glaciares for iOS, Android, Garmin and PMTiles previews. All
three have 20 m contours, hillshade, local glyphs and separate map-key
symbols for glaciers and permanent snowfields. The locked OSM extracts yielded
28, 94 and 204 glacier polygons respectively, and no separately tagged
permanent snowfield polygons. The website and 40-edition catalogues were staged
for publication. See the [regional release guide](regional-editions.md#iceland-and-patagonia).

## 22 November 2026 · Glacier and snowfield review

Glacier and permanent snowfield screening covered all 37 published editions.
Pyrenees 2.0.2 was verified on R2 for iOS, Android and Garmin. High Tatras
2.0.1 shows 14 mapped perennial snow and ice patches using the permanent
snowfield symbol. Picos de Europa stayed on 2.0.0 after a review of the
El Neverón outline. See the [regional release guide](regional-editions.md#permanent-ice-updates).

## US National Parks

Nine editions cover ten parks. Each combines a dated Geofabrik OSM extract,
the National Park Service boundary and a buffer for trailheads and road
approaches. Copernicus GLO-30 elevation supplies 20 m contours, hillshade and
Garmin DEM data. The park boundary and offline coverage boundary appear as
separate overlays. The preview and BareGPS Worldwide catalogue use each
edition's actual coverage polygon.

The [US National Parks release workflow](regional-editions.md#us-national-parks)
records the source date, reserved Garmin identities and steps to stage and
verify the downloads, previews and catalogues.

## Alps editions

Four new editions extend the range from the Maritime Alps and Mont Blanc to
the Julian Alps and Austria's eastern ranges. Alps - Dolomites is the existing
edition under its new display name. The four new maps share the Geofabrik
snapshot of 16 November 2026, an aligned Copernicus terrain mosaic and 20 m
contours.

The build passed automated checks for iOS, Android and Garmin. The release
includes four browser previews, regional platform instructions and a
23-region BareGPS Worldwide catalogue. The [regional build and storage
reference](regional-editions.md#alps-editions) covers reproducible inputs.
The [preview manifest](../web-preview/alps-manifest.json) identifies the exported
tile archives.

## Cartography and shared data

The project uses OpenBareMap 1.1 as its cartographic reference. Selected colours, terrain textures, typography resources, townland labels and Irish Grid assets are retained under recorded checksums. Reference material is in `assets/legacy-1.1/`; copied resources and their provenance are listed in `legacy-assets.lock.json`. The townland dataset contains 50,380 label points. Original generation recipes for some inherited resources are incomplete.

The basemap pipeline processes a full Ireland and Northern Ireland OpenStreetMap snapshot dated 24 October 2026. Coastline inputs and composite elevation grids have independent source locks. Contours use a 10-metre interval from the shared elevation data, with separate hillshade and grid resources. `active-map.json` selects the databases consumed by the viewer and platform packagers.

Cartographic development covered land-cover colours and patterns, progressive contours and label density, settlement and summit visibility, dashed paths and tracks, transport links, bridge/tunnel ordering, text sizes and legend consistency. Text halos were omitted. Parking uses a conventional white P on blue; summit and outdoor features use dots and text. The active style and transport configuration are the authority for current presentation values, rather than the sequence of historical adjustments.

The browser viewer uses vendored MapLibre GL JS and local resources. Its legend derives samples from the active style. Build reports, source locks and screenshots provide records of the selected map datasets and presentation.

## iOS and Android packaging

The iOS resource bundle packages the selected databases, a zoom-capped coast archive, townland points, fonts, sprites, legend and notices. The Swift loader resolves local resource URLs for MapLibre Native. Resources and loader code are kept under `ios/`.

The Android implementation includes a Kotlin loader, Android Studio reference app and offline import package. The app imports its map separately from the APK. It verifies and stages the package in app-private storage before making it available. Android and iOS share the coast-capping helper in `scripts/package_resources.py`; Android packaging does not depend on the iOS bundle.

Platform validation records distinguish resource, loader and build checks from actual renderer and device acceptance.

## Garmin export and device checks

The Garmin edition uses mkgmap and splitter to compile a native, non-routing IMG map. It combines the shared OSM snapshot with contours, coast geometry and townland points. A custom TYP supplies colours, line patterns, dots, parking symbols and terrain textures. Native DEM data supports device terrain rendering. Additional neighbouring elevation grids provide interpolation padding.

The Garmin format has its own font and detail-level rules, so its presentation differs from MapLibre. The map contains 70 detail tiles with DEM and custom TYP data and has no NET/NOD routing sections. `garmin/build-report.json` records binary inspection and repeat-build comparison. Repeated compiles differ beyond creation timestamps, including a 76-byte difference in RGN payload sizes; strict binary reproducibility is an open build issue.

The map was installed on a Montana 750i and GPSMAP 67i, with transferred files read back or hashed for verification. The Montana's point-text controls initially hid mountain names; enabling point text made mountain names and parking visible. The GPSMAP 67i exposes storage through MTP on macOS, and its satellite imagery has separate layer controls. Installation verification does not constitute comprehensive geographic or performance acceptance.

A separate local personal-track overlay contains 355 tracks selected from the user's 557-track MountainViews/Onzy archive. Tracks extending outside the shared Ireland extent were excluded as whole tracks. The transparent overlay preserves GPX segment breaks and displays purple lines and green start markers without names. The personal track files are separate from the published basemap; this documentation update does not publish those files.

## Version 2.0 cartography and release

Version 2.0 introduces a bounded source-geometry smoothing pass before tile clipping. Contours use a 4 m maximum corner cut and land-cover boundaries use 6 m. Open contour endpoints are retained. Land-cover candidates must pass GEOS validity and a 2% area-change limit; otherwise the source geometry is retained. The pass preserves the 10 m contour interval and feature attributes.

The source pass contains 246,999 contour features and 476,073 land-cover features. Of the land-cover features, 447,217 pass the smoothing guard and 28,856 retain their original geometry. The vector build replaces only contour and land-cover layers, checking exact payload hashes for all other layers. Source snapshots, reports and the cross-platform release manifest are under `releases/2.0.0/`.

The MapLibre style has a distinct 50 m contour class, fine overview contour strokes and reduced cliff line/teeth weight. Browser, app and Garmin legends reflect their respective styles. Garmin uses native overview-only contour types with light, single-pixel strokes; close-detail contour types retain native metric-display behaviour. All Garmin overview contour labels are suppressed to keep the wider views clear.

The release includes refreshed iOS and Android resource packages, the Android reference APK and the Garmin IMG. The release manifest identifies the code revision, shared data/style hashes, platform profiles, artifact hashes and validation scope. Git tag `v2.0.0` identifies the complete release snapshot. The previous map inputs and package versions remain accessible through Git history; `releases/0.4.0/` records the earlier active-map selection and original contour source.

## Maintenance commands

Run commands from the repository root unless a platform guide specifies otherwise. Git LFS must restore the actual large-file contents before validation or packaging.

```sh
git lfs pull
python3 -m unittest discover -s tests -v
```

### Shared map

Use fresh build names; build commands refuse to overwrite existing output directories.

```sh
python3 scripts/openbaremap.py build ireland-custom-a
python3 scripts/openbaremap.py build ireland-custom-b
python3 scripts/openbaremap.py compare ireland-custom-a ireland-custom-b
```

Build records capture input checksums, processor configuration and the Tilemaker binary. Version 2.0 source preparation and tile assembly use `scripts/prepare_cartography_2.py` and `scripts/build_cartography_2.py`; the smoothing library is `scripts/smooth_geometry.py`. The source preparation requires Python with osmium and the recorded QGIS GEOS library. It verifies source checksums, and writes fresh output directories. Terrain generation is implemented in `scripts/build_topography.py` and `scripts/build_hillshade.py`. Their source locks and reports retain the independent elevation provenance.

Transport drawing passes are generated from `config/transport-style.json`:

```sh
python3 scripts/style_transport.py
```

Sprite generation uses the dependencies in `assets/requirements.txt`:

```sh
python3 scripts/build_sprites.py
```

`assets/sprites.lock.json` records output hashes and the Pillow version.

### Platform packages

- [Garmin guide](../garmin/README.md): native style, source preparation, pinned tools, compilation and binary inspection.
- [Android guide](../android/README.md): Android Studio/Gradle, loader integration, map ZIP export and validation.
- [iOS guide](../ios/README.md): bundle assembly, Xcode integration and Swift loader checks.

Use new package/build destinations where the platform builder requires them. Keep source/tool locks, output checksums and validation records consistent with any published package.


### Garmin 2.0 townland label adaptation — 27 October 2026

Townlands use the standard region-text point category `0x1e00`, NormalFont and muted grey-brown `#817b70`, without a marker. A font-only change to the previous custom category did not expose the labels on the Montana 750i. The standard category produced larger labels with mixed-case appearance; this result was accepted for Garmin 2.0. The input names remain uppercase, but displayed capitalisation follows the handheld. The same revision was subsequently installed on the GPSMAP 67i and GPSMAP H1, with full read-back verification. Their on-screen appearance remains to be reviewed. The shared map, iOS and Android remain unchanged. The distribution and checksum manifest contain the accepted IMG; the existing `v2.0.0` Git tag preserves the original release, while the Garmin-only revision is recorded in subsequent repository history.


### Shared map storage revision — 28 October 2026

The `2.0.0-storage-r1` pass rewrites the selected basemap and topography databases into compact files. It omits minor roads below zoom 11, all roads below zoom 7, local boundaries below zoom 10, county boundaries below zoom 6, and non-100 m contours below zoom 11, matching the current style. Retained features preserve geometry and attributes; all tile coordinates and detailed payloads at zooms 11–14 are retained. Unused overview attribute-table entries are pruned after filtering. No further geometric simplification is applied.

The mobile coast packager retains only land-layer payloads through zoom 12, including explicit empty tiles to preserve fallback behaviour. Both native resource packages are reassembled and verified, without changing the Garmin IMG or the separate BareGPS Android application repository. Run `python3 scripts/optimize_storage.py` only with fresh output paths; `config/storage-2.0.json` pins baseline inputs and the style. The script refuses changed inputs/styles or pre-existing outputs.


### Selected 20 m detail — 28 October 2026

The shared browser/iOS/Android map retains national and county borders and omits local border lines. Contour features are selected at elevations divisible by 20, with 100 m index lines; the separate 50 m contour treatment is removed. Names are retained. The source 10 m geometry is preserved for regeneration and the independent Garmin profile. `config/map-detail-2.0.json` pins inputs; `scripts/build_map_detail.py` applies the selection without modifying retained coordinates or attributes. Every selected tile is checked against this rule and unaffected layer bytes are compared. New native resource packages and legends share this selection. No device app installation or Garmin rebuild is performed.

### Contour tile padding — 28 October 2026

Storage revision `2.0.0-storage-r3` removes contour segments wholly outside each tile plus a quarter-tile buffer. Crossing segments retain their original endpoints and coordinates. This avoids approximate curve simplification and leaves land cover unchanged. The full-island reduction is 275,853,312 bytes, with all tile positions and unrelated layer payloads retained. The main databases total 986,509,312 bytes; mobile resources are approximately 1.01 GB each. The pinned builder, configuration and contour-padding report describe the operation. Browser comparison was performed in Kerry at zoom 14; native hardware has not been retested. Garmin and the separate BareGPS Android application repository are unchanged.

### Shared cliff pattern — 28 October 2026

The inherited 48-pixel-wide cliff cell is replaced by a generated periodic cell, 64 pixels wide at pixel ratio 4 and 128 pixels wide at pixel ratio 8. Both represent a 16 × 6 logical-pixel cell containing four teeth. Rendering beyond the cell before cropping keeps antialiasing periodic. The other sprite entries retain their pixels and metadata. Cliff opacity, line width, source geometry and zoom thresholds are unchanged. The shared browser, iOS and Android resources and app legend use the same pattern; installed apps require resource updates, and matching native-device visual acceptance is pending.

### Legend emphasis — 28 October 2026

The shared app legend uses bold 17 px labels, line samples scaled 2.2× with minimum 2.2 px width and 0.9 opacity, stronger point markers and outlined landscape swatches enhanced to 1.3× saturation and 1.12× contrast. Both platform resource sets carry the same exports. These are legend-only presentation adjustments, noted in its footer and manifest; map rendering is unchanged.

### Garmin 20 m edition — 28 October 2026

The Garmin profile selects 20 m contours from the pinned smoothed 10 m inputs, retains 100 m index progression, removes 50 m-specific styling and omits local administrative boundaries. The full-island source is merged, split and compiled with the pinned toolchain and existing townland/summit label treatment. Garmin-native DEM and TYP patterns remain separate from MapLibre. The generated IMG is structurally inspected before device installation; each device receives full read-back verification. Exact output hashes identify this build; byte-identical recompilation is not claimed.

### Path and track contrast — 29 October 2026

The shared MapLibre path/footway colour is #006f32 and track colour #aa4209. Base line-width stop values are multiplied by approximately 1.40; generated bridge passes retain their 0.5 px increment and tunnel opacity is unchanged. All 117 affected rendering passes preserve dash arrays, filters and visibility thresholds. Other layers and databases are unchanged. Browser and app legends and iOS/Android resource packages are refreshed. Garmin and installed app copies are unchanged by this style-only revision.

## 18 November 2026 · Mediterranean islands

Built four independent editions for the Balearic Islands, Corsica, Sardinia
and Sicily. The mobile resource bundles and Garmin images passed automated
validation. The browser previews share the existing regional viewer and
navigation. The Sicily Garmin background uses the OSM source outline to avoid
covering adjacent mainland Italy. This release follows the regional rebuild
policy for bulky inputs and intermediate datasets.

## 18 November 2026 · Crete, Cyprus and Malta

Built three further independent editions. Crete includes Gavdos and nearby
islands. Cyprus covers the whole island. Malta combines Malta, Gozo and Comino.
iOS, Android and Garmin builds passed automated validation. The Crete and
Cyprus packages include Greek glyphs for offline labels.

## 18 November 2026 · Canary Islands and Madeira

Built one Canary Islands edition and a separate Madeira edition. Both passed
automated mobile, Garmin and coastline checks. The browser previews use the
shared region selector and map-key format.

## 6 December 2026 · Ireland 2.0.2 and National Trails

Rebuilt the full-island Ireland edition with the complete suite of 55 National
Trails / Ways present in the basemap's `hiking_route` layer. The iOS and Android
integration bundles were published as map version 2.0.2 and verified by full
public SHA-256 readback. The Garmin image was rebuilt as package revision
`2.0.2-national-trails-r1`, installed on the attached device and checked by
readback. Release inputs, hashes, sizes and validation records are pinned in
`releases/2.0.2/manifest.json`.

BareGPS Ireland requires its historical five-MBTiles download schema rather
than an OpenBareMap integration ZIP. A separate compatibility pack,
`2.0.2-storage-r4`, was therefore generated from the same released data and
published behind `baregps-ireland/manifest-v1.json`. All five public objects,
totalling 1,000,681,472 bytes, passed complete checksum verification. The
superseded `2.0.0-storage-r3` objects were removed after the new pack and fixed
manifest passed full public readback.
