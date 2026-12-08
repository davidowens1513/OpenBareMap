#!/usr/bin/env python3
"""Stage and publish the Picos de Europa and High Tatras editions."""

import argparse
from html import escape
import json
from pathlib import Path
import re

from shapely.geometry import mapping, shape

from build_distribution_instructions import garmin_instructions
from openbaremap import ROOT, digest, write
from regions import profile, region_path
from stage_us_national_parks import (
    PLATFORMS, PUBLIC, add_to_archive, checked, download_row, publish, stage_website_archive,
)

REGIONS = ('picos-de-europa', 'high-tatras')
ARCHIVE = 'appsbyonzy-picos-de-europa-and-high-tatras.zip'
REPO_LINK = ('<div class="region-actions map-group-repo"><a class="map-github" '
             'href="https://github.com/davidowens1513/OpenBareMap">OpenBareMap on GitHub '
             '<span aria-hidden="true">↗</span></a></div>')


def preview_prefix(region):
    return f'OpenBareMap/{region}/{profile(region)["mapVersion"]}/preview'


def preview_url(region):
    return f'{PUBLIC}{preview_prefix(region)}/{region}/index.html'


def card(region, downloads):
    p = profile(region)
    description = p['coverage']
    if p.get('glaciersAsSnowfields'):
        description += ' Includes mapped perennial snow and firn ice patches.'
    rows = ''.join(download_row(label, downloads[platform]['url'], downloads[platform]['instructionsURL'])
                   for platform, label in PLATFORMS.items())
    return (f'<article id="map-{region}"><h3>{escape(p["label"])}</h3><p>{escape(description)}</p>'
            f'<div class="region-actions"><div class="preview-action"><a href="{preview_url(region)}">'
            f'Preview <span aria-hidden="true">↗</span></a></div>{rows}</div></article>')


def render_snowfields_homepage(website, entries, _downloads, _count):
    page, changes = re.subn(r'<article id="map-high-tatras">.*?</article>',
                           lambda _: card('high-tatras', entries['high-tatras']), website.read_text(), flags=re.S)
    if changes != 1:
        raise ValueError('Expected one High Tatras card on the homepage')
    return page


def render_pyrenees_ice_review(website, entries, _downloads, _count):
    region = 'pyrenees'
    page = website.read_text()
    previous_preview = f'{PUBLIC}OpenBareMap/{region}/2.0.1/preview/{region}/index.html'
    links = [(previous_preview, preview_url(region))]
    for platform, latest in entries[region].items():
        target, guide = latest['url'], latest['instructionsURL']
        if platform == 'garmin':
            old_prefix = f'{PUBLIC}Garmin/{region}/2.0.1-glacier-r1/'
            old_target, old_guide = old_prefix + 'OpenBareMap-Pyrenees-Glaciers.img', old_prefix + 'instructions.txt'
        else:
            old_target, old_guide = (item.replace('/2.0.2/', '/2.0.1/', 1) for item in (target, guide))
        links.extend(((old_target, target), (old_guide, guide)))
    for old, new in links:
        before, after = (f'href="{escape(url, quote=True)}"' for url in (old, new))
        if '/Garmin/' in old and before not in page:
            filename = Path(new).name
            before = ('href="https://github.com/davidowens1513/OpenBareMap/releases/download/'
                      f'pyrenees-garmin-2.0.2/{filename}"')
        if page.count(before) == 1:
            page = page.replace(before, after, 1)
        elif page.count(after) != 1:
            raise ValueError(f'Missing or duplicate Pyrenees website link: {old}')
    return page


def render_homepage(website, entries, _downloads, count):

    page = website.read_text()
    page = re.sub(r'<article id="map-picos-de-europa">.*?</article>', '', page, flags=re.S)
    page = re.sub(r'<!-- Eastern Europe -->.*?<!-- End Eastern Europe -->\n', '', page, flags=re.S)
    page = page.replace('  <option value="eastern-europe">Eastern Europe</option>\n', '')
    option = '  <option value="norway">Norway</option>'
    if page.count(option) != 1:
        raise ValueError('Expected one Norway option in the map-group picker')
    page = page.replace(option, option + '\n  <option value="eastern-europe">Eastern Europe</option>')
    start = page.index('<div id="france-spain"')
    end = page.index('<div id="alps"', start)
    grid_end = page.rindex('</div></div>', start, end)
    page = page[:grid_end] + card('picos-de-europa', entries['picos-de-europa']) + page[grid_end:]
    position = page.index('<div id="mediterranean-islands"')
    eastern = ('<!-- Eastern Europe -->\n<div id="eastern-europe" style="margin-top:2rem">'
               '<h3>Eastern Europe</h3>\n' + REPO_LINK + '\n<div class="map-regions">'
               + card('high-tatras', entries['high-tatras']) + '</div></div>\n<!-- End Eastern Europe -->\n')
    page = page[:position] + eastern + page[position:]
    page, changes = re.subn(r'Currently there are \d+ maps available', f'Currently there are {count} maps available', page, count=1)
    if changes != 1:
        raise ValueError('Missing OpenBareMap map count')
    return page


def stage(output, website, *, regions=REGIONS, render=render_homepage, archive=ARCHIVE,
          products_for=None, version_garmin=False, collections_for=None):
    entries, assets, worldwide = {}, {}, []
    app_catalog = json.loads((ROOT / 'distribution/app-bundles-v1/catalog.json').read_text())
    previews = json.loads((ROOT / 'config/preview-regions.json').read_text())
    preview_entries = {record['id']: record for record in previews}

    def asset(path, key):
        assets[key] = {'key': key, 'path': str(path.relative_to(ROOT)),
                       'bytes': path.stat().st_size, 'sha256': digest(path)}
        return assets[key]

    for region in regions:
        p = profile(region)
        release = ROOT / 'releases' / region / p['mapVersion']
        garmin = ROOT / 'regions' / region / 'garmin'
        products = products_for(region) if products_for else ROOT / 'work' / (region + '-release')
        validation = json.loads((release / 'validation.json').read_text())
        if validation['region'] != region or not validation['irelandPreserved']:
            raise ValueError(f'Missing completed validation for {region}')
        preview = products / 'preview'
        manifest = json.loads((preview / 'manifest.json').read_text())
        if manifest['dataOrigin'] != PUBLIC + preview_prefix(region) or set(manifest['regions']) != {region}:
            raise ValueError(f'Preview configuration differs for {region}')
        for dataset, record in manifest['regions'][region].items():
            checked(preview / 'data' / region / f'{dataset}.pmtiles', record['sha256'])
        for path in sorted(preview.rglob('*')):
            if path.is_file():
                asset(path, preview_prefix(region) + '/' + path.relative_to(preview).as_posix())
        preview_entries[region] = {'id': region, 'label': p['label'], 'url': preview_url(region)}

        mobile = json.loads((products / 'kits' / region / 'manifest.json').read_text())
        for platform, entry in mobile.items():
            source = checked(ROOT / entry['localPath'], entry['sha256'])
            key_parts = entry['r2Key'].split('/')
            if key_parts[:3] != ['OpenBareMap', region, p['mapVersion']] or key_parts[4] != platform:
                raise ValueError(f'Unexpected app-bundle key for {region}: {entry["r2Key"]}')
            release_dir = release / key_parts[3] / platform
            release_dir.mkdir(parents=True, exist_ok=True)
            add_to_archive(release_dir, source)
            path = release_dir / source.name
            entry['localPath'] = str(path.relative_to(ROOT))
            asset(path, entry['r2Key'])
            guide = checked(source.parent / 'instructions.txt', entry['instructionsSHA256'])
            key = entry['r2Key'].rsplit('/', 1)[0]
            asset(guide, entry['instructionsURL'].removeprefix(PUBLIC))
            asset(source.parent / 'SHA256SUMS.txt', key + '/SHA256SUMS.txt')
            manifest_path = release_dir / 'manifest.json'
            write(manifest_path, entry)
            asset(manifest_path, key + '/manifest.json')
        app_catalog['regions'][region] = mobile
        app_catalog['mapVersions'][region] = p['mapVersion']

        report = json.loads((garmin / 'build-report.json').read_text())['output']
        image = checked(ROOT / report['path'], report['sha256'])
        native_prefix = f'Garmin/{region}/{p["garminPackageRevision"]}' if version_garmin else f'Garmin/{region}'
        image_key = native_prefix + '/' + image.name if version_garmin else 'Garmin/' + image.name
        guide_key = native_prefix + '/instructions.txt' if version_garmin else f'Garmin/{region}-instructions.txt'
        image_asset = asset(image, image_key)
        guide = asset(garmin / 'dist/INSTALL.txt', guide_key)
        for name in ('ATTRIBUTION.txt', 'terrain-attribution.md', 'terrain-data-sources.md', 'boundary-source.json'):
            if name == 'boundary-source.json' and not p.get('coverageBoundary'):
                continue
            asset(garmin / 'dist' / name, native_prefix + '/' + name)
        native = {'region': region, 'url': PUBLIC + image_key, 'downloadURL': PUBLIC + image_key,
                  'instructionsURL': PUBLIC + guide_key, 'instructionsSHA256': guide['sha256'],
                  'bytes': image_asset['bytes'], 'imageSHA256': image_asset['sha256'],
                  'garminPackageRevision': p['garminPackageRevision']}
        manifest_path = output / 'garmin-manifests' / region / 'manifest.json'
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        write(manifest_path, native)
        asset(manifest_path, native_prefix + '/manifest.json')
        if version_garmin:
            checksums = manifest_path.with_name('SHA256SUMS.txt')
            checksums.write_text(f'{image_asset["sha256"]}  {image.name}\n')
            asset(checksums, native_prefix + '/SHA256SUMS.txt')
        entries[region] = {**mobile, 'garmin': native}

        footprint = json.loads((garmin / 'render-coverage.geojson').read_text())['features'][0]['geometry']
        polygon = mapping(shape(footprint))
        polygons = polygon['coordinates'] if polygon['type'] == 'MultiPolygon' else [polygon['coordinates']]
        phone = mobile['ios']
        worldwide.append({'id': region, 'title': p['label'], 'version': p['mapVersion'],
                          'bounds': p['bounds'], 'coveragePolygons': polygons,
                          **{name: phone[name] for name in ('url', 'sha256', 'bytes')}})

    write(output / 'app-bundles-catalog.json', app_catalog)
    write(output / 'worldwide-catalog-v1.json', {'regions': worldwide})
    write(output / 'preview-regions.json', list(preview_entries.values()))
    collections = collections_for(entries, asset) if collections_for else {}
    write(output / 'release-plan.json', {'regions': entries, 'downloads': collections, 'assets': list(assets.values()),
                                        'websiteArchive': archive})
    if render is not None:
        homepage = output / 'index.html'
        homepage.write_text(render(website, entries, collections, len(app_catalog['regions'])))
        stage_website_archive(website, homepage, output / archive)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publish-assets', action='store_true')
    edition = parser.add_mutually_exclusive_group()
    edition.add_argument('--tatras-snowfields', action='store_true')
    edition.add_argument('--pyrenees-ice-review', action='store_true')
    args = parser.parse_args()
    output = ROOT / 'work/picos-tatras-publication'
    website = ROOT / 'work/AppsByOnzy-Website/site/index.html'
    if args.tatras_snowfields or args.pyrenees_ice_review:
        if args.pyrenees_ice_review:
            region = 'pyrenees'
            work = ROOT / 'work/pyrenees-ice-review'
            output = work / 'publication'
            render = render_pyrenees_ice_review
            release = 'pyrenees-ice-review'
        else:
            from upgrade_permanent_ice import WORK

            region = 'high-tatras'
            work = WORK
            output = work / 'high-tatras-publication'
            render = render_snowfields_homepage
            release = 'high-tatras-snowfields'
        regions = (region,)
        if args.publish_assets:
            publish(output, website, regions=regions, render_homepage=render,
                    preview_manifests={f'../{region}/preview/manifest.json': f'{release}-manifest.json'},
                    upload_workers=6)
        else:
            output.mkdir(parents=True, exist_ok=True)
            image = profile(region)['garminFilename']
            region_path(region, 'garmin/dist/INSTALL.txt').write_text(garmin_instructions(region, image))
            stage(output, website, regions=regions, render=render,
                  archive=f'appsbyonzy-{release}.zip', products_for=lambda edition: work / edition,
                  version_garmin=True)
    elif args.publish_assets:
        manifests = {f'../{region}-release/preview/manifest.json': f'{region}-manifest.json' for region in REGIONS}
        publish(output, website, regions=REGIONS, render_homepage=render_homepage, preview_manifests=manifests)
    else:
        output.mkdir(parents=True, exist_ok=True)
        stage(output, website)


if __name__ == '__main__':
    main()
