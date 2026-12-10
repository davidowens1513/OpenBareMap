# Release storage audit — 15 November 2026

## Scope and evidence

Compared the current Git index and ignore rules with all ten active map selections,
the app-bundle catalog, the R2 restore inventory, Garmin publication manifests,
and Norway publication/readback records dated 14 November 2026.

The Cloudflare R2 dashboard was inspected in Chrome on 15 November: all three
Norway Garmin images and all six Norway integration ZIPs were present, with
rounded sizes matching the release metadata. Their instructions, manifests and
phone checksum files were also listed. The dashboard reported public access enabled.
This was an object-presence check, not a new complete public checksum readback.
Direct HTTP checks from the command environment failed at DNS resolution, and
the web retrieval service could not open the catalog or Norway preview. Yesterday's
full public checksum reports remain the integrity evidence for those releases.

This is an audit of current advertised releases and their restoration paths,
not a complete bucket inventory, historical Git LFS billing audit, or backup test.

## Findings and corrections

| Finding | Correction |
| --- | --- |
| Root README's opening, downloads, coverage and preview tables omitted Norway | Added Southern, Central and Northern Norway, platform downloads and instructions, preview/key links, source date, grid, family IDs, overlaps and sizes. |
| README said large resources were in Git LFS and active databases remained tracked | Replaced with an explicit distinction between Git, Git LFS, Cloudflare delivery files and local-only working resources. |
| Restore inventory contained 13 files, approximately 7.49 GB | Expanded to all 30 currently advertised delivery files, 38,710,347,717 bytes (38.71 GB). |
| All nine Norway delivery files were absent from the restore inventory | Added six phone bundles and three Garmin images using recorded paths, URLs, sizes and SHA-256 checksums. |
| Eight older phone bundles were also absent | Added iOS/Android kits for Ireland, England/Wales, Scotland and Sierra Nevada from the catalog. Retained their existing `work/` destinations. |
| Restore command's help still advertised the old total | Removed the fixed total from help and added a computed count/size to `--list`. |

All 20 current app kits and ten Garmin images are outside the Git index; their
URLs and checksum records remain tracked. Cloudflare hosting applies to small
regional release files too, not just files exceeding a size threshold.

## Working database availability after cloning

| Editions | Selected development databases |
| --- | --- |
| Ireland, Scotland, Sierra Nevada, Pyrenees | Active database paths are tracked in Git LFS. LFS content must be fetched. |
| England/Wales | Basemap is assembled from tracked LFS parts; other selected databases are tracked in LFS. |
| Dolomites, Faroe Islands | Basemap, grid and hillshade are tracked in LFS. The accidental ignore rules for selected `topography-context.mbtiles` have been removed so both contour databases will be included in the next Git LFS commit. |
| Southern, Central, Northern Norway | All selected databases and binary parts are excluded. Small `.parts.json` files are tracked, but their referenced payloads are not. Source/elevation bulk data is also excluded. |

The active-map JSON files identify expected database bytes and checksums.
A parts manifest's `openbaremap-lfs-map-parts-v1` format name is not evidence that
its payloads are tracked: Norway retains these manifests as build records only.
`git lfs pull` cannot recover ignored files absent from the index.

Restoring an outer phone kit downloads the published deliverable. It does not
extract or install its databases at `active-map.json` paths. Some packaged map
resources are transformed for distribution; recovery from a kit must verify the
selected database's exact size and SHA-256 before using it as a working resource.

## Contour database correction and Norway policy

The selected contour databases already existed locally and were verified against
their active-map size and SHA-256 records, SQLite `quick_check`, and tile counts:

| Edition | Selected database | Bytes | Tiles |
| --- | --- | --- | --- |
| Dolomites | `releases/dolomites/2.0.0/maps/topography-context.mbtiles` | 277,413,888 | 250,107 |
| Faroe Islands | `releases/faroe-islands/2.0.0/maps/topography-context.mbtiles` | 12,447,744 | 3,198 |

Both paths now pass the ignore rules and match the existing `*.mbtiles` Git LFS
attributes. They are ready for inclusion in the next commit. The unselected
`topography.mbtiles` intermediates remain ignored.

Norway's bulk-file exclusions are intentional: source data and working databases
can be recreated when required. Do not add these files to Git/LFS or upload them
to Cloudflare for backup. Finished delivery files and public previews remain on
Cloudflare; configuration and provenance remain in Git. Rebuilding does not
promise byte-identical historical output if upstream sources have changed.

## Recommended next improvements

1. **Prevent inventory drift.** Check the restore inventory against the app catalog
   and each Garmin manifest whenever publishing. Generate the README's link and
   size tables from those records to avoid updating several lists by hand.
2. **Preserve the agreed Norway rebuild policy.** Keep bulk sources, terrain,
   working databases and binary database parts excluded from Git/LFS and Cloudflare
   backups. Use the documented build workflow when these files are needed again.
3. **Keep restoration scope explicit.** `restore_r2_assets.py --all` restores
   finished delivery files. It does not prepare Norway development databases.
   Other editions use their selected LFS databases, including the corrected
   Dolomites/Faroe contour paths.
4. **Stabilize restore destinations over time.** Older phone kits currently use
   `work/` paths from their catalog. A future packaging change could use uniform
   `releases/<region>/<version>/app-bundles-v1/` paths, updating the catalog and
   restore inventory together rather than silently moving current paths.
5. **Treat historical LFS storage separately.** Current exclusions do not remove
   previous Git LFS versions. Review remote LFS usage and historical references
   before considering any purge; this audit made no Git history or storage changes.

No assets were uploaded, deleted, moved or downloaded in bulk during this audit.
No Git history was rewritten and no commit or push was performed.

## Follow-up on 18 November 2026

The four Mediterranean editions follow the Norway rebuild policy. Git contains
the build configuration, source locks, checksums and small release records.
Raw OSM, Copernicus inputs, derived regional databases and Garmin build inputs
stay local. The finished iOS and Android integration kits, Garmin IMG files
and browser previews are delivery assets for Cloudflare R2. The restore
inventory records the kit and IMG paths and hashes.

## Follow-up on 6 December 2026

The production R2 bucket was compared with all current mobile-catalogue URLs,
the 174 Garmin manifests and the BareGPS Ireland fixed manifest. No raw OSM,
elevation or build inputs were present. Removed 198 superseded delivery objects
totalling 57,001,339,592 bytes: 19 old mobile-bundle prefixes, the replaced
BareGPS Ireland `2.0.0-storage-r3` pack, two old Garmin revision folders and 15
obsolete top-level Garmin images. All 1,047 URLs referenced by the current
delivery records remained present after deletion. The exact targets and totals
are recorded in `maintenance/r2-cleanup-2026-12-06.json`.

Before cleanup, the current OpenBareMap revision referenced 925 Git LFS files
totalling 48,286,198,972 bytes; all retained history referenced 1,002 unique LFS
objects totalling 65,332,811,421 bytes. On 6 December, all five local branches
and both tags were rewritten from an isolated mirror, removing 1,026 paths whose
blobs used the LFS pointer format. The two existing GitHub branches and both tags
were then force-updated. Current attributes no longer enable LFS and ignore rules
prevent source, intermediate and delivery binaries from being recommitted.

GitHub retains orphaned LFS objects after a history rewrite, so the rewritten
repository alone does not release remote storage. The maintenance record and
prepared support request identify the repository and measured objects for the
required GitHub-side purge. A pre-rewrite Git bundle is retained locally until
that purge and the rewritten clones have been accepted.

## Follow-up on 10 December 2026

The Sentiero Italia publication was followed by a new production R2 inventory.
All 1,292 currently referenced ZIP, IMG and APK delivery objects were present.
No raw OSM, elevation, source, cache, build or temporary objects were found.
Seven unreferenced delivery objects were removed: the superseded BareGPS
Worldwide 2.0.1 APK and the legacy standalone iOS and Android ZIPs for England
& Wales, Scotland and Sierra Nevada. Their current app-bundle replacements were
verified first. The deletion freed 10,047,767,711 bytes; exact paths are in
`maintenance/r2-cleanup-2026-12-10.json`. A post-delete comparison found zero
missing and zero extra delivery binaries.

Current OpenBareMap, AppsByOnzy-Website and BareGPS-Worldwide branches contain
no Git LFS files. `git lfs prune --verify-remote` verified the removable local
objects against GitHub and pruned 1,023 cached files, reducing `.git/lfs/objects`
from 75 GB to 1.4 GB. The remaining all-ref pointers belong only to retained
local recovery stashes and one Codex checkpoint; they do not occur on current
branches or tags. GitHub's orphaned remote LFS storage still requires the
already-prepared support purge rather than a repository command. Details are in
`maintenance/lfs-prune-2026-12-10.json`.

After the glacier rebuild and 42-map European route release, a second
version-aware R2 audit restored the three missing current GR34 aggregate
packages, then removed 583 superseded objects totalling 17,141,224,954 bytes.
The deleted objects were seven obsolete preview-version trees and 265 small
legacy Garmin or publication sidecars. The complete current app, preview,
Garmin, map-set, statistics and BareGPS Ireland inventories were checked again:
26,233 current objects remain, with zero missing, zero extra and no raw source
or build-intermediate objects. The exact totals and repaired package hashes are
recorded in `maintenance/r2-cleanup-2026-12-10-post-release.json`.

The matching local cleanup removed 1,077 reproducible build and staging targets,
recovering approximately 890 GB. Small tracked coverage polygons and provenance
records remain because the build tests verify their recorded checksums. The
retained `work` and `data` trees total about 1.4 GB and 6.1 MB respectively, and
the post-cleanup suite passes all 235 tests (with one intentional skip). Details
are recorded in `maintenance/local-cleanup-2026-12-10.json`.
