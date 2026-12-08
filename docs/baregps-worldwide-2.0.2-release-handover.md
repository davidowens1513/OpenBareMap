# BareGPS Worldwide 2.0.2 release handover

## Release status

- Apple approved BareGPS Worldwide 2.0.2 and it appeared on the App Store on 8 December 2026.
- Version 2.0.2 accepts up to 1,024 catalogue entries and a 20 MB catalogue.
- This OpenBareMap release contains 63 completed trail editions. Abel Tasman was already present, so the catalogue changes from 256 to 318 entries (62 net additions).
- The eight multi-map sets are Continental Divide Trail, Via Alpina Red Trail, Wales Coast Path, Arizona Trail, Pacific Northwest Trail, New Zealand Great Walks, St Olav Ways and Heysen Trail.
- Jeju Olle is deliberately excluded. Do not add it until complete, licence-compatible route geometry has been acquired and reviewed.

## Publication command

Run from the OpenBareMap repository after confirming the website and Worldwide checkouts are clean and current:

```sh
.venv/bin/python scripts/stage_pending_polyline_trails.py \
  --website-repo work/AppsByOnzy-Website \
  --worldwide-repo work/release-2.0.2/BareGPS-Worldwide \
  --publish-release
```

The publication workflow uploads and range-checks the individual downloads and previews, publishes both catalogues last, deploys and verifies both Pages sites, then commits and pushes the OpenBareMap, AppsByOnzy-Website and BareGPS-Worldwide repositories.

## Live catalogue checks

Both live catalogues must contain 318 regions and must agree on every published region:

- `OpenBareMap/app-bundles-v1/catalog.json`
- `OpenBareMap/worldwide-catalog-v1.json`

The repository copies are:

- `distribution/app-bundles-v1/catalog.json`
- `work/release-2.0.2/BareGPS-Worldwide/Distribution/worldwide-catalog-v1.json`
- `work/release-2.0.2/BareGPS-Worldwide/MapHills/Core/OfflineMaps/WorldwideMapCatalog.json`

After publication, verify the catalogue counts, one iOS bundle, one Android bundle, one Garmin image, one preview and each of the eight map-set pages using public URLs. Confirm that the OpenBareMap sitemap and statistics report 318 maps.

## Recovery rule

If asset upload is interrupted, rerun the same publication command. Published objects are content-checked and skipped; catalogues are not switched until required assets pass public size and range checks. If a failure occurs after catalogue publication, do not delete the new objects: fix the failing Pages or Git phase and rerun the workflow.

## Jeju follow-up

Jeju Olle remains prepared locally only. Before a later release, obtain complete ODbL-compatible route geometry, run the normal region and device-package validation, add it to the relevant Explore classification and any intended map set, regenerate statistics and sitemap, and publish it through the standard collection workflow.
