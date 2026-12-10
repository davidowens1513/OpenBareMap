#!/usr/bin/env python3
"""Lock sources, audit named summits and permanent ice, and build eight maps."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
from threading import Lock

import osmium
from shapely import make_valid
from shapely.geometry import (GeometryCollection, MultiPolygon, Point, mapping,
                              shape)

from audit_catalogue_permanent_ice import audit_region
from build_western_europe_walking import build, cache_inputs, fetch
from fetch_region import download
from openbaremap import ROOT, digest, write
from prepare_global_gap_maps import main as prepare_maps
from regions import GLOBAL_GAP_MAPS, profile, region_path


WORK = ROOT / 'work/global-gap-maps'

RWENZORI_DATA = 'https://download.pangaea.de/dataset/963210/files/'
BOLIVIA_DATA = (
    'https://zenodo.org/records/19735162/files/'
    'outlines_peru_bolivia_2016-2024.gpkg?download=1')


def normalize_ice_geometry(geometry):
    """Return a valid polygonal inventory geometry and whether it changed."""
    source = shape(geometry)
    normalized = make_valid(source)
    if isinstance(normalized, GeometryCollection):
        polygons = []
        for part in normalized.geoms:
            if part.geom_type == 'Polygon':
                polygons.append(part)
            elif part.geom_type == 'MultiPolygon':
                polygons.extend(part.geoms)
        normalized = MultiPolygon(polygons)
    if normalized.is_empty or normalized.geom_type not in {
            'Polygon', 'MultiPolygon'} or not normalized.is_valid:
        raise ValueError('Scientific permanent-ice inventory contains an '
                         'unrepairable polygon geometry')
    return mapping(normalized), not source.is_valid


def normalize_locked_ice(region, destination, lock, existing):
    """Repair any invalid locked source polygons and refresh their digest."""
    collection = json.loads(destination.read_text())
    repairs = 0
    for feature in collection['features']:
        feature['geometry'], changed = normalize_ice_geometry(
            feature['geometry'])
        repairs += changed
    if repairs:
        write(destination, collection)
        existing['sha256'] = digest(destination)
        existing['geometryRepairs'] = repairs
        write(region_path(region, 'sources.lock.json'), lock)
        print(f'{region}: deterministically repaired {repairs} invalid '
              'scientific glacier geometries', flush=True)


def acquire_official_ice(region):
    """Lock and normalize the newest open scientific ice inventory."""
    if region not in {
            'rwenzori-mountains',
            'cordillera-real-condoriri-huayna-potosi'}:
        return
    directory = ROOT / 'data/regions' / region / 'official-ice-source'
    if region == 'rwenzori-mountains':
        names = tuple(
            'Rwenzori_Glacier_Extents.' + suffix
            for suffix in ('shp', 'shx', 'dbf', 'prj'))
        assets = [download(RWENZORI_DATA + name, directory / name)
                  for name in names]
        source = directory / names[0]
        layer = None
        where = None
        citation = (
            'Hinzmann et al. (2024), Manual detection of glacier extents on '
            'Kilimanjaro, Mount Kenya, and in the Rwenzori Range in 2021/2022, '
            'PANGAEA, doi:10.1594/PANGAEA.963210')
        reference = 'https://doi.org/10.1594/PANGAEA.963210'
        inventory_year = '2021/2022'
    else:
        source = directory / 'outlines_peru_bolivia_2016-2024.gpkg'
        assets = [download(BOLIVIA_DATA, source)]
        layer = 'outlines_peru_bolivia_2016-2024'
        where = 'year = 2024'
        citation = (
            'Pacheco-Ferrada & Seehaus (2026), Multi-Temporal Glacier '
            'Inventory of the Peruvian and Bolivian Tropical Andes '
            '(2016–2024), doi:10.5281/zenodo.19735162')
        reference = 'https://doi.org/10.5281/zenodo.19735162'
        inventory_year = '2024'
    lock_path = region_path(region, 'sources.lock.json')
    lock = json.loads(lock_path.read_text())
    destination = region_path(region, 'official-permanent-ice.geojson')
    if existing := lock.get('permanentIce'):
        if digest(destination) != existing['sha256'] or any(
                digest(ROOT / item['path']) != item['sha256']
                for item in existing['sourceAssets']):
            raise ValueError(f'{region}: official permanent-ice lock changed')
        normalize_locked_ice(region, destination, lock, existing)
        return
    raw = WORK / f'{region}-official-ice-raw.geojson'
    toolchain = json.loads((ROOT / 'topography-toolchain.lock.json').read_text())
    ogr = toolchain['ogr2ogr']['path']
    if digest(ogr) != toolchain['ogr2ogr']['sha256']:
        raise ValueError('Pinned ogr2ogr changed')
    command = [ogr, '-overwrite', '-f', 'GeoJSON', str(raw), str(source)]
    if layer:
        command.append(layer)
    if where:
        command.extend(['-where', where])
    command.extend(['-t_srs', 'EPSG:4326'])
    if region == 'cordillera-real-condoriri-huayna-potosi':
        command.extend(['-spat', *map(str, profile(region)['bounds'])])
    environment = os.environ.copy()
    environment['PROJ_DATA'] = str(
        (ROOT / toolchain['proj_database']['path']).parent)
    subprocess.run(command, env=environment, check=True)
    collection = json.loads(raw.read_text())
    features = []
    for feature in collection['features']:
        properties = feature.get('properties', {})
        name = properties.get('Name') or None
        source_id = properties.get('Id') or properties.get('rgi_id')
        geometry, repaired = normalize_ice_geometry(feature['geometry'])
        output = {
            'type': 'Feature', 'geometry': geometry,
            'properties': {
                'class': 'glacier', 'name': name,
                'source': reference, 'source_id': source_id,
                'glacier_type': properties.get('Type'),
            },
        }
        features.append(output)
        if repaired:
            output['properties']['geometry_repaired'] = True
    if not features:
        raise ValueError(f'{region}: official inventory returned no glaciers')
    write(destination, {'type': 'FeatureCollection', 'features': features})
    lock['permanentIce'] = {
        'path': str(destination.relative_to(ROOT)),
        'sha256': digest(destination), 'classes': ['glacier'],
        'featureCount': len(features), 'sourceAssets': assets,
        'source': reference, 'license': 'CC BY 4.0',
        'inventoryYear': inventory_year, 'citation': citation,
        'conversion': command,
    }
    write(lock_path, lock)
    print(f'{region}: locked {len(features)} official glacier polygons '
          f'from the {inventory_year} inventory', flush=True)


def sources_ready(region):
    return all(region_path(region, name).is_file()
               for name in ('sources.lock.json', 'terrain-sources.lock.json'))


def audit_named_summits(region):
    """Record named OSM peaks/volcanoes and reject anonymous mountain maps."""
    lock = json.loads(region_path(region, 'sources.lock.json').read_text())
    source_record = lock['osm']
    source = ROOT / source_record['path']
    names = {}
    counts = {'peak': 0, 'volcano': 0}
    coverage_path = region_path(region, 'coverage.geojson')
    coverage_record = json.loads(coverage_path.read_text())
    coverage = shape(coverage_record['features'][0]['geometry'])
    west, south, east, north = coverage.bounds

    class SummitHandler(osmium.SimpleHandler):
        def node(self, node):
            kind = node.tags.get('natural')
            name = (node.tags.get('name') or node.tags.get('name:en') or
                    node.tags.get('official_name'))
            if kind not in counts or not name:
                return
            if not node.location.valid():
                return
            lon, lat = node.location.lon, node.location.lat
            if (lon < west or lon > east or lat < south or lat > north or
                    not coverage.covers(Point(lon, lat))):
                return
            counts[kind] += 1
            names[int(node.id)] = {
                'osmId': int(node.id), 'class': kind, 'name': name,
                'nameEn': node.tags.get('name:en'),
                'elevation': node.tags.get('ele'),
            }

    SummitHandler().apply_file(str(source))
    record = {
        'region': region, 'status': 'reviewed',
        'source': source_record, 'namedCounts': counts,
        'insideCoverageOnly': True,
        'coverageSHA256': digest(coverage_path),
        'namedSummits': sorted(names.values(), key=lambda row: row['name'])[:250],
        'review': ('Every retained summit has an explicit source name; the '
                   'Garmin release gate separately confirms rendered summit '
                   'point features at the highest detail level.'),
    }
    write(region_path(region, 'named-summits-audit.json'), record)
    if profile(region).get('requireSummitFeatures') and not sum(counts.values()):
        raise ValueError(f'{region}: no named OSM peaks or volcanoes in coverage')
    print(f'{region}: named summits audited '
          f'(peaks={counts["peak"]}, volcanoes={counts["volcano"]})', flush=True)


def audit_permanent_ice(region):
    """Record explicit glacier and permanent-snow counts before building."""
    record = audit_region(region)
    if record.get('status') != 'reviewed' or not record.get('enabled'):
        raise ValueError(
            f'{region}: permanent-ice audit did not pass: '
            f'{json.dumps(record, sort_keys=True)}')
    counts = record.get('deliveredCounts', {})
    if set(counts) != {'glacier', 'permanent_snow'}:
        raise ValueError(f'{region}: permanent-ice audit omitted a class count')
    write(region_path(region, 'permanent-ice-audit.json'), record)
    detected = sorted(kind for kind, count in counts.items() if count)
    required = sorted(profile(region).get('requiredPermanentIce', []))
    if detected != required:
        raise ValueError(
            f'{region}: permanent-ice policy requires {required}, but the '
            f'locked source audit detected {detected}; review every feature '
            'and update the explicit policy before building')
    print(f'{region}: permanent ice audited '
          f'(glacier={counts["glacier"]}, '
          f'snow={counts["permanent_snow"]})', flush=True)


def process(region, sources_only, source_lock):
    phase = 'sources' if sources_only else 'build'
    log_path = WORK / f'{region}-{phase}.log'
    print(f'{region}: {phase}. Log: {log_path}', flush=True)
    try:
        with log_path.open('a') as log:
            if sources_only or not sources_ready(region):
                # Shared Geofabrik and Copernicus caches are write-once.
                with source_lock:
                    fetch(region, log)
            else:
                print('Reusing the verified source and terrain locks.',
                      file=log, flush=True)
            acquire_official_ice(region)
            audit_named_summits(region)
            audit_permanent_ice(region)
            if not sources_only:
                build(region, log)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'{region}: {error}. See {log_path}', flush=True)
        return False
    print(f'{region}: {phase} checks passed', flush=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('regions', nargs='*', metavar='REGION')
    parser.add_argument('--sources-only', action='store_true')
    parser.add_argument('--jobs', type=int, choices=(1, 2), default=2)
    parser.add_argument('--resume', action='store_true',
                        help='Reuse the already-prepared map profiles')
    parser.add_argument('--check-network', action='store_true')
    args = parser.parse_args()
    regions = tuple(dict.fromkeys(args.regions or GLOBAL_GAP_MAPS))
    if unknown := set(regions) - set(GLOBAL_GAP_MAPS):
        parser.error('Unknown editions: ' + ', '.join(sorted(unknown)))
    if args.check_network:
        from collection_delivery import check_cloudflare, check_geofabrik
        check_geofabrik()
        check_cloudflare(['npx', '--yes', 'wrangler@4.169.0'])
    if not args.resume:
        prepare_maps()
    WORK.mkdir(parents=True, exist_ok=True)
    cache_inputs(regions, cache_region='global-gap-maps-inputs')
    source_lock = Lock()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(
            lambda region: process(region, args.sources_only, source_lock),
            regions))
    return not all(results)


if __name__ == '__main__':
    raise SystemExit(main())
