#!/usr/bin/env python3
"""Audit glacier and permanent-snow coverage for every published edition."""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path

import osmium

from build_region_geometry import permanent_ice_class
from openbaremap import ROOT, digest, write
from regions import profile


CATALOGUE = ROOT / "distribution/app-bundles-v1/catalog.json"
HISTORICAL_AUDITS = ROOT / "maintenance"

# These editions had already had their raw extracts removed under the documented
# post-publication cleanup policy.  They were reviewed separately because none
# covers a present-day glacier or perennial snowfield.  Keeping the decision
# explicit prevents a missing source from being mistaken for a passed scan.
REVIEWED_ZERO_WITHOUT_SOURCE = {
    'ireland', 'england-wales', 'scotland', 'sierra-nevada', 'faroe-islands',
    'azores', 'cape-peninsula', 'northern-drakensberg',
    'jordan-trail-dana-petra-wadi-rum', 'vancouver-island-west-coast-trail',
    'white-mountains', 'gr130-la-palma', 'gr131-1-lanzarote',
    'gr131-2-fuerteventura', 'gr131-3-gran-canaria',
    'gr131-4-tenerife', 'gr131-5-la-gomera', 'gr131-6-la-palma',
    'gr131-7-el-hierro', 'gr132-la-gomera', 'gr141-serrania-de-ronda',
    'gr93-sierras-de-la-rioja',
}


def _reviewed_zero(slug: str, reason: str) -> dict:
    return {
        'region': slug, 'status': 'reviewed-zero-without-source',
        'enabled': False, 'deliveredCounts': {'glacier': 0, 'permanent_snow': 0},
        'review': (
            'The raw extract was unavailable after documented cleanup; a '
            'catalogue geography review found no present-day glacier or '
            'perennial snowfield in this map footprint.'),
        'sourceAvailability': reason,
    }


def _accepted_build_review(slug: str, settings: dict, source_record: dict, reason: str):
    validation = ROOT / 'releases' / slug / settings['mapVersion'] / 'validation.json'
    counts = (json.loads(validation.read_text()).get('permanentIceSourceCounts')
              if validation.is_file() else None)
    count_source = 'release validation'
    if set(counts or {}) != {'glacier', 'permanent_snow'}:
        update = validation.parent / 'permanent-ice-update.json'
        extraction = (json.loads(update.read_text()).get('iceExtraction', {})
                      if update.is_file() else {})
        candidate = extraction.get('permanentIce')
        if (extraction.get('sourceSHA256') == source_record.get('sha256') and
                set(candidate or {}) == {'glacier', 'permanent_snow'}):
            counts = candidate
            count_source = 'permanent-ice update record'
    if set(counts or {}) != {'glacier', 'permanent_snow'}:
        return None
    return {
        'region': slug, 'status': 'reviewed-accepted-build',
        'enabled': bool(settings.get('permanentIce')),
        'deliveredCounts': counts, 'source': source_record,
        'review': (
            'The raw extract was removed after publication; the accepted '
            f'{count_source} retains the exact permanent-ice counts tied '
            'to the locked source SHA-256.'),
        'sourceAvailability': reason,
    }


def _accepted_historical_review(slug: str, settings: dict, source_record: dict,
                                reason: str):
    """Recover reviewed counts after the matching raw extract was cleaned.

    The dated catalogue audits are release evidence, not a geographical
    shortcut: a record is accepted only when it was reviewed from a present
    source and its recorded OSM checksum exactly matches the current lock.
    """
    expected = source_record.get('sha256')
    if not expected:
        return None
    pattern = 'permanent-ice-audit-*.json'
    for path in sorted(HISTORICAL_AUDITS.glob(pattern), reverse=True):
        try:
            record = json.loads(path.read_text()).get('regions', {}).get(slug, {})
        except (OSError, ValueError):
            continue
        counts = record.get('deliveredCounts')
        if (record.get('status') != 'reviewed' or
                record.get('osm', {}).get('sha256') != expected or
                set(counts or {}) != {'glacier', 'permanent_snow'}):
            continue
        return {
            'region': slug, 'status': 'reviewed-accepted-audit',
            'enabled': bool(settings.get('permanentIce')),
            'deliveredCounts': counts, 'source': source_record,
            'review': (
                'The raw extract was removed after publication; the dated '
                f'audit {path.name} retains reviewed permanent-ice counts tied '
                'to the identical locked source SHA-256.'),
            'sourceAvailability': reason,
            'acceptedAudit': str(path.relative_to(ROOT)),
        }
    return None


def _official_counts(lock: dict) -> tuple[dict[str, int], dict | None]:
    record = lock.get("permanentIce")
    if not record:
        return {}, None
    source = ROOT / record["path"]
    if not source.exists():
        raise FileNotFoundError(source)
    if digest(source) != record["sha256"]:
        raise ValueError(f"Official permanent-ice source changed: {source}")
    counts = {"glacier": 0, "permanent_snow": 0}
    collection = json.loads(source.read_text())
    for feature in collection["features"]:
        kind = feature.get("properties", {}).get("class")
        if kind in counts:
            counts[kind] += 1
    return counts, {
        "path": record["path"],
        "sha256": record["sha256"],
        "classes": record.get("classes", []),
        "counts": counts,
    }


def audit_region(slug: str) -> dict:
    directory = ROOT / "regions" / slug
    settings = profile(slug)
    lock_path = directory / "sources.lock.json"
    if not lock_path.exists():
        if slug in REVIEWED_ZERO_WITHOUT_SOURCE:
            return _reviewed_zero(slug, 'missing-source-lock')
        return {"region": slug, "status": "missing-source-lock"}
    lock = json.loads(lock_path.read_text())
    source_record = lock.get("osm", {})
    source = ROOT / source_record.get("path", "")
    if not source_record.get("path") or not source.exists():
        if slug in REVIEWED_ZERO_WITHOUT_SOURCE:
            return _reviewed_zero(slug, 'cleaned-raw-source')
        accepted = _accepted_build_review(slug, settings, source_record, 'cleaned-raw-source')
        if accepted:
            return accepted
        accepted = _accepted_historical_review(
            slug, settings, source_record, 'cleaned-raw-source')
        if accepted:
            return accepted
        return {
            "region": slug,
            "status": "missing-osm-source",
            "source": source_record,
            "enabled": bool(settings.get("permanentIce")),
        }
    actual_sha256 = digest(source)
    if actual_sha256 != source_record["sha256"]:
        if slug in REVIEWED_ZERO_WITHOUT_SOURCE:
            return _reviewed_zero(slug, 'local-source-hash-mismatch')
        return {
            "region": slug,
            "status": "source-hash-mismatch",
            "source": source_record,
            "actualSHA256": actual_sha256,
            "enabled": bool(settings.get("permanentIce")),
        }

    class IceHandler(osmium.SimpleHandler):
        def __init__(self) -> None:
            super().__init__()
            self.counts = {"glacier": 0, "permanent_snow": 0}

        def count(self, obj) -> None:
            kind = permanent_ice_class(
                obj.tags,
                glaciers_as_snowfields=bool(settings.get("glaciersAsSnowfields")),
            )
            if kind and obj.id in settings.get("permanentIceExcludedOSMIds", []):
                kind = None
            if kind:
                self.counts[kind] += 1

        def way(self, way) -> None:
            self.count(way)

        def relation(self, relation) -> None:
            self.count(relation)

    handler = IceHandler()
    handler.apply_file(str(source))
    osm_counts = handler.counts
    counts = dict(osm_counts)
    official_counts, official = _official_counts(lock)
    if official:
        for kind in official["classes"]:
            counts[kind] = official_counts[kind]

    enabled = bool(settings.get("permanentIce"))
    has_ice = any(counts.values())
    return {
        "region": slug,
        "status": "needs-rebuild" if has_ice and not enabled else "reviewed",
        "enabled": enabled,
        "sourceDate": settings.get("sourceDate"),
        "osm": {
            "path": source_record["path"],
            "sha256": source_record["sha256"],
            "counts": osm_counts,
            "countMethod": "tagged closed ways and multipolygon relations in locked source",
        },
        "official": official,
        "deliveredCounts": counts,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--regions", nargs="*")
    args = parser.parse_args()

    catalogue = json.loads(CATALOGUE.read_text())["regions"]
    slugs = args.regions or sorted(catalogue)
    records: dict[str, dict] = {}
    with ProcessPoolExecutor(max_workers=args.jobs) as executor:
        futures = {executor.submit(audit_region, slug): slug for slug in slugs}
        for index, future in enumerate(as_completed(futures), 1):
            slug = futures[future]
            try:
                records[slug] = future.result()
            except Exception as error:
                records[slug] = {
                    "region": slug,
                    "status": "audit-error",
                    "error": f"{type(error).__name__}: {error}",
                }
            record = records[slug]
            counts = record.get("deliveredCounts", {})
            print(
                f"{index}/{len(slugs)} {slug}: {record['status']} "
                f"glacier={counts.get('glacier', '-')} "
                f"snow={counts.get('permanent_snow', '-')}",
                flush=True,
            )

    ordered = {slug: records[slug] for slug in sorted(records)}
    summary = {
        "publishedEditions": len(slugs),
        "reviewed": sum(row["status"].startswith("reviewed") for row in ordered.values()),
        "needsRebuild": sum(row["status"] == "needs-rebuild" for row in ordered.values()),
        "sourceProblems": sum(row["status"] in {
            "missing-source-lock", "missing-osm-source", "source-hash-mismatch",
            "audit-error",
        } for row in ordered.values()),
    }
    report = {
        "format": "openbaremap-permanent-ice-audit-v1",
        "createdUTC": datetime.now(timezone.utc).isoformat(),
        "catalogueSHA256": digest(CATALOGUE),
        "summary": summary,
        "regions": ordered,
    }
    write(args.output, report)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
