#!/usr/bin/env python3
"""Build the legacy five-file BareGPS Ireland pack from the current Ireland map."""

from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "work/python")]

from audit import fields
from build_cartography_2 import encode, layers
from build_isle_of_man_extension import merge_layer
from openbaremap import digest, inspect_tiles, write
from optimize_storage import packed, value


MAP_VERSION = "2.0.2"
PACK_VERSION = "2.0.2-storage-r4"
PACK_ID = "ie.appsbyonzy.baregps.ireland.openbaremap"
PUBLIC_ROOT = "https://downloads.appsbyonzy.dev/baregps-ireland"
BOUNDS = [-16.30824, 47.96052, 0, 56.86553]
MAP_FILES = (
    ("basemap", "basemap.mbtiles"),
    ("topography", "topography.mbtiles"),
    ("hillshade", "hillshade.mbtiles"),
    ("irish-grid", "grid.mbtiles"),
    ("coast", "coast.mbtiles"),
)


def route_names(path: Path) -> set[str]:
    data = json.loads(path.read_text())
    return {feature["properties"]["name"] for feature in data["features"]}


def prepare_routes(source: Path, target: Path) -> set[str]:
    data = json.loads(source.read_text())
    features = data.get("features", [])
    names = [feature["properties"]["name"] for feature in features]
    if len(features) != 55 or len(set(names)) != 55:
        raise ValueError("The accepted National Trails source must contain 55 unique routes")
    compatible = []
    for feature in features:
        properties = feature["properties"]
        compatible.append({
            "type": "Feature",
            "properties": {
                "name": properties["name"],
                "network": "nwn",
                "operator": properties.get("management", ""),
                "class": "national_trail",
                "colour": "#743b83",
                "ref": str(properties.get("trail_id", properties.get("osm_relations", [""])[0])),
            },
            "geometry": feature["geometry"],
        })
    write(target, {"type": "FeatureCollection", "features": compatible})
    return set(names)


def feature_properties(raw: bytes):
    layer_fields = list(fields(raw))
    keys = [item.decode() for number, wire, item in layer_fields if (number, wire) == (3, 2)]
    values = [value(item) for number, wire, item in layer_fields if (number, wire) == (4, 2)]
    for number, wire, feature in layer_fields:
        if (number, wire) != (2, 2):
            continue
        tags = next((packed(item) for n, w, item in fields(feature) if (n, w) == (2, 2)), [])
        yield {keys[key]: values[item] for key, item in zip(tags[::2], tags[1::2])}


def verify_route_names(path: Path, expected: set[str]) -> dict[str, object]:
    by_zoom: dict[int, set[str]] = collections.defaultdict(set)
    instances = collections.Counter()
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as database:
        for zoom, payload in database.execute("SELECT zoom_level,tile_data FROM tiles"):
            for name, raw in layers(payload):
                if name != "hiking_route":
                    continue
                for properties in feature_properties(raw):
                    if properties.get("class") != "national_trail":
                        continue
                    route = properties.get("name")
                    if isinstance(route, str):
                        by_zoom[zoom].add(route)
                        instances[zoom] += 1
    for zoom in range(11, 15):
        if by_zoom[zoom] != expected:
            missing = sorted(expected - by_zoom[zoom])
            raise ValueError(f"Zoom {zoom} is missing National Trails: {missing}")
    return {
        "expectedRoutes": len(expected),
        "routeNamesByZoom": {str(zoom): sorted(names) for zoom, names in sorted(by_zoom.items())},
        "featureInstancesByZoom": {str(zoom): count for zoom, count in sorted(instances.items())},
    }


def build_overlay(work: Path, source: Path) -> tuple[Path, set[str], list[str]]:
    routes = work / "national-trails-compatible.geojson"
    expected_names = prepare_routes(source, routes)
    config = {
        "layers": {
            "hiking_route": {
                "minzoom": 7,
                "maxzoom": 14,
                "source": str(routes),
                "source_columns": ["name", "network", "operator", "class", "colour", "ref"],
                "simplify_below": 14,
                "simplify_level": 0.000005,
            }
        },
        "settings": {
            "minzoom": 7,
            "maxzoom": 14,
            "basezoom": 14,
            "bounding_box": BOUNDS,
            "include_ids": False,
            "compress": "gzip",
            "name": "BareGPS Ireland National Trails compatibility overlay",
            "description": "The complete suite of 55 National Trails and Ways",
            "version": MAP_VERSION,
        },
    }
    config_path = work / "tilemaker.json"
    process_path = work / "empty.lua"
    write(config_path, config)
    process_path.write_text("node_keys={}\nway_keys={}\nfunction node_function() end\nfunction way_function() end\n")
    tool = shutil.which("tilemaker")
    if not tool:
        raise ValueError("Tilemaker is not installed")
    locked = json.loads((ROOT / "toolchain.lock.json").read_text())["tilemaker"]["sha256"]
    if digest(Path(tool)) != locked:
        raise ValueError("Tilemaker differs from the locked build tool")
    overlay = work / "national-trails.mbtiles"
    command = [tool, "--output", str(overlay), "--config", str(config_path),
               "--process", str(process_path), "--threads", "1"]
    with (work / "tilemaker.log").open("w") as log:
        subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    return overlay, expected_names, command


def merge_overlay(base: Path, overlay: Path, target: Path) -> dict[str, object]:
    shutil.copyfile(base, target)
    changed_coordinates: set[tuple[int, int, int]] = set()
    added_instances = 0
    preserved_instances = 0
    with sqlite3.connect(target) as database, sqlite3.connect(overlay.as_uri() + "?mode=ro", uri=True) as incoming:
        for zoom, column, row, payload in incoming.execute(
                "SELECT zoom_level,tile_column,tile_row,tile_data FROM tiles ORDER BY 1,2,3"):
            incoming_layers = [(name, raw) for name, raw in layers(payload) if name == "hiking_route"]
            if not incoming_layers:
                continue
            coordinate = (zoom, column, row)
            existing = database.execute(
                "SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?", coordinate
            ).fetchone()
            result = layers(existing[0]) if existing else []
            position = next((index for index, (name, _) in enumerate(result) if name == "hiking_route"), None)
            for _, raw in incoming_layers:
                if position is None:
                    result.append(("hiking_route", raw))
                    position = len(result) - 1
                    added_instances += sum(1 for _ in feature_properties(raw))
                else:
                    before = sum(1 for _ in feature_properties(result[position][1]))
                    merged, added = merge_layer(result[position][1], raw)
                    result[position] = ("hiking_route", merged)
                    preserved_instances += before
                    added_instances += added
            database.execute("INSERT OR REPLACE INTO tiles VALUES (?,?,?,?)", (*coordinate, encode(result)))
            changed_coordinates.add(coordinate)

        metadata = dict(database.execute("SELECT name,value FROM metadata"))
        metadata.update({
            "version": MAP_VERSION,
            "description": "OpenBareMap Ireland 2.0.2; 55 National Trails and Ways; BareGPS Ireland compatibility edition",
            "attribution": "Sport Ireland CC BY 4.0; OpenStreetMap contributors ODbL 1.0",
            "openbaremap_storage_revision": PACK_VERSION,
        })
        database.execute("DELETE FROM metadata")
        database.executemany("INSERT INTO metadata VALUES (?,?)", sorted(metadata.items()))
        database.commit()
        if database.execute("PRAGMA quick_check").fetchone() != ("ok",):
            raise ValueError("Merged basemap failed SQLite quick_check")

    unchanged_tiles = 0
    with sqlite3.connect(base.as_uri() + "?mode=ro", uri=True) as old, \
            sqlite3.connect(target.as_uri() + "?mode=ro", uri=True) as new:
        for zoom, column, row, payload in old.execute(
                "SELECT zoom_level,tile_column,tile_row,tile_data FROM tiles"):
            if (zoom, column, row) in changed_coordinates:
                continue
            current = new.execute(
                "SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?",
                (zoom, column, row),
            ).fetchone()
            if not current or current[0] != payload:
                raise ValueError("An unrelated basemap tile changed")
            unchanged_tiles += 1
    return {
        "changedTiles": len(changed_coordinates),
        "unchangedTilesByteIdentical": unchanged_tiles,
        "preExistingHikingFeatureInstancesRetainedInChangedTiles": preserved_instances,
        "nationalTrailFeatureInstancesAdded": added_instances,
    }


def validate_mbtiles(path: Path) -> None:
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as database:
        if database.execute("PRAGMA quick_check").fetchone() != ("ok",):
            raise ValueError(f"SQLite quick_check failed for {path.name}")
        tables = {row[0] for row in database.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"metadata", "tiles"}.issubset(tables):
            raise ValueError(f"Invalid MBTiles database: {path.name}")


def make_manifest(maps: Path, published_at: str) -> dict[str, object]:
    records = []
    for source_id, filename in MAP_FILES:
        path = maps / filename
        validate_mbtiles(path)
        records.append({
            "sourceID": source_id,
            "relativePath": f"maps/{filename}",
            "url": f"{PUBLIC_ROOT}/{PACK_VERSION}/maps/{filename}",
            "bytes": path.stat().st_size,
            "sha256": digest(path),
        })
    total = sum(record["bytes"] for record in records)
    if total > 2_000_000_000:
        raise ValueError("Compatibility pack exceeds the released app's two-gigabyte limit")
    return {
        "schemaVersion": 1,
        "packID": PACK_ID,
        "packVersion": PACK_VERSION,
        "mapVersion": MAP_VERSION,
        "minimumAppVersion": "2.0.0",
        "displayName": "Ireland Offline Map",
        "totalBytes": total,
        "publishedAt": published_at,
        "files": records,
    }


def build(published_at: str) -> Path:
    source = ROOT / "national-trails.geojson"
    source_record = json.loads((ROOT / "national-trails-sources.json").read_text())["output"]
    if source_record["sha256"] != digest(source) or source_record["bytes"] != source.stat().st_size:
        raise ValueError("The National Trails source differs from its accepted source record")

    bundle = ROOT / "ios/package/OpenBareMap.bundle/maps"
    active = json.loads((ROOT / "active-map.json").read_text())
    if active["mapVersion"] != MAP_VERSION:
        raise ValueError("The selected Ireland map is not version 2.0.2")
    for key, filename in (("basemap", "basemap.mbtiles"), ("topography", "topography.mbtiles"),
                          ("hillshade", "hillshade.mbtiles"), ("grid", "grid.mbtiles")):
        if digest(bundle / filename) != active["datasets"][key]["sha256"]:
            raise ValueError(f"Packaged {filename} differs from the selected Ireland map")

    work = ROOT / "work" / f"baregps-ireland-{PACK_VERSION}"
    release = ROOT / "releases/baregps-ireland" / PACK_VERSION
    if work.exists() or release.exists():
        raise FileExistsError("Compatibility build output already exists")
    work.mkdir(parents=True)
    maps = release / "maps"
    maps.mkdir(parents=True)

    overlay, expected_names, command = build_overlay(work, source)
    merge_report = merge_overlay(bundle / "basemap.mbtiles", overlay, maps / "basemap.mbtiles")
    route_report = verify_route_names(maps / "basemap.mbtiles", expected_names)
    for _, filename in MAP_FILES[1:]:
        shutil.copyfile(bundle / filename, maps / filename)

    manifest = make_manifest(maps, published_at)
    write(release / "manifest-v1.json", manifest)
    write(release / "build-report.json", {
        "status": "built and structurally verified; publication pending",
        "mapVersion": MAP_VERSION,
        "packVersion": PACK_VERSION,
        "source": {"path": str(source.relative_to(ROOT)), "sha256": digest(source), "features": 55},
        "tilemakerCommand": command,
        "tilemakerSHA256": digest(Path(command[0])),
        "overlaySHA256": digest(overlay),
        "merge": merge_report,
        "routes": route_report,
        "files": {record["relativePath"]: {
            "bytes": record["bytes"], "sha256": record["sha256"]
        } for record in manifest["files"]},
        "manifestSHA256": digest(release / "manifest-v1.json"),
    })
    print(json.dumps({
        "release": str(release),
        "manifest": manifest,
        "merge": merge_report,
        "routeFeatureInstancesByZoom": route_report["featureInstancesByZoom"],
    }, indent=2))
    return release


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published-at", required=True, help="UTC ISO-8601 publication time")
    arguments = parser.parse_args()
    build(arguments.published_at)


if __name__ == "__main__":
    main()
