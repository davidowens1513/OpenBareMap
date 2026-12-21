"""Preflight and finish a staged collection from a network-enabled Terminal."""

import json
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

from openbaremap import ROOT, digest
from explore_pages import EXPLORE_ROUTES
from map_sets import MAP_SETS, MAP_SET_URLS
from stage_us_national_parks import CATALOGUES, PUBLIC, REMOTE


SITES = {'openbaremap': 'openbaremap.com', 'appsbyonzy': 'appsbyonzy.dev'}
MAP_SET_MEMBER_PAGES = tuple(sorted({
    f'openbaremap/maps/{region}/index.html'
    for item in MAP_SETS for region in item['members']
}))


def capture(*command):
    return subprocess.check_output(list(map(str, command)))


def git(repository, *args):
    return capture('git', '-C', repository, *args).decode().strip()


def remote_main(repository):
    return git(repository, 'ls-remote', '--exit-code', 'origin', 'refs/heads/main').split()[0]


def check_git(repository):
    remote = remote_main(repository)
    result = subprocess.run(['git', '-C', str(repository), 'merge-base', '--is-ancestor', remote, 'HEAD'])
    if result.returncode:
        raise ValueError(f'{repository}: release checkout must include current origin/main ({remote})')


def pages_projects(rows):
    projects = {}
    for project, domain in SITES.items():
        matches = [row['Project Name'] for row in rows
                   if domain in re.split(r'[\s,]+', row.get('Project Domains', ''))]
        if not matches:
            matches = [row['Project Name'] for row in rows if row.get('Project Name') == project]
        if len(matches) != 1:
            raise ValueError(f'Wrangler could not identify one existing Pages project for {domain}')
        projects[project] = matches[0]
    if len(set(projects.values())) != len(SITES):
        raise ValueError('The two public domains must deploy to different Pages projects')
    return projects


def phase(message, action, *args):
    print(message, flush=True)
    try:
        return action(*args)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        raise RuntimeError(f'{message} failed: {error}') from error


def public_bytes(url):
    return capture('curl', '--fail', '--silent', '--show-error', '--location', '--max-time', '45', url)


def undo_cloudflare_email_protection(content):
    """Restore only Cloudflare's deterministic email-obfuscation rewrite.

    Cloudflare applies this managed transformation at the custom-domain edge,
    after Pages has served the reviewed file.  Decode it before byte comparison
    so a real content difference still fails publication.
    """
    pattern = re.compile(
        rb'<a href="/cdn-cgi/l/email-protection#[0-9a-fA-F]+">'
        rb'<span class="__cf_email__" data-cfemail="([0-9a-fA-F]+)">'
        rb'\[email&#160;protected\]</span></a>'
    )

    def restore(match):
        encoded = bytes.fromhex(match.group(1).decode())
        if len(encoded) < 2:
            raise ValueError('Cloudflare email-protection payload is empty')
        address = bytes(value ^ encoded[0] for value in encoded[1:])
        return b'<a href="mailto:' + address + b'">' + address + b'</a>'

    content = pattern.sub(restore, content)
    return re.sub(
        rb'<script data-cfasync="false" src="/cdn-cgi/scripts/[^"<>]+/'
        rb'cloudflare-static/email-decode\.min\.js"></script>',
        b'', content,
    )


def preflight(website, worldwide, *, sources):
    if sources:
        check_geofabrik()
    for repository in (ROOT, website, worldwide):
        phase(f'Check GitHub main for {repository}', check_git, repository)
    return check_cloudflare()


def check_geofabrik():
    phase('Check Geofabrik', public_bytes, 'https://download.geofabrik.de/')


def check_cloudflare(wrangler=None):
    phase('Check authenticated Cloudflare R2 read', capture, 'rclone', 'cat',
          REMOTE + CATALOGUES[1][1], '--s3-no-check-bucket')
    if wrangler is None:
        if shutil.which('wrangler'):
            wrangler = ['wrangler']
        elif shutil.which('npx'):
            wrangler = ['npx', '--yes', 'wrangler']
        else:
            raise ValueError('Install Wrangler or Node.js/npx and log in to Cloudflare before publishing')

    def lookup():
        return pages_projects(json.loads(capture(*wrangler, 'pages', 'project', 'list', '--json')))

    projects = phase('Check authenticated Cloudflare Pages projects', lookup)
    print(f'Cloudflare Pages targets: {projects}', flush=True)
    return wrangler, projects


def verify_catalogues(output):
    for filename, key in CATALOGUES:
        path = output / filename
        url = PUBLIC + key + '?sha256=' + digest(path)
        if public_bytes(url) != path.read_bytes():
            raise ValueError(f'Public catalogue differs from the staged file: {url}')


def verify_catalogues_unchanged(output):
    backups = sorted((output / 'previous-catalogues').glob('*'))
    if not backups:
        raise ValueError('No pre-publication catalogue snapshot is available')
    latest = backups[-1]
    for filename, key in CATALOGUES:
        expected = (latest / filename).read_bytes()
        actual = public_bytes(PUBLIC + key + '?deferred=' + digest(latest / filename))
        if actual != expected:
            raise ValueError(f'Live app catalogue changed during deferred publication: {key}')


def publish_download_stats(website):
    stats = website / 'cloudflare/download-stats'
    subprocess.run([
        sys.executable, stats / 'build-catalog.py', '--source', website,
        '--output', stats / 'catalog.json',
    ], check=True)
    subprocess.run([
        'bash', website / 'cloudflare/publish.sh', 'maps', '--source', website,
    ], cwd=website, check=True)


def assets_already_published(output):
    receipt_path = output / 'public-verification.json'
    if not receipt_path.is_file():
        return False
    receipts = json.loads(receipt_path.read_text())
    plan = json.loads((output / 'release-plan.json').read_text())
    if any(receipts.get(item['key'], {}).get('sha256') != item['sha256'] for item in plan['assets']):
        return False
    if any(receipts.get(key, {}).get('sha256') != digest(output / filename) for filename, key in CATALOGUES):
        return False
    records = [
        (ROOT / 'distribution/app-bundles-v1/catalog.json', output / CATALOGUES[0][0]),
        (ROOT / 'config/preview-regions.json', output / 'preview-regions.json'),
    ]
    for region in plan['regions']:
        records.extend([
            (ROOT / f'web-preview/{region}-manifest.json', output.parent / f'{region}-release/preview/manifest.json'),
            (ROOT / f'distribution/app-bundles-v1/garmin/{region}/manifest.json',
             output / f'garmin-manifests/{region}/manifest.json'),
        ])
    return all(local.is_file() and staged.is_file() and digest(local) == digest(staged)
               for local, staged in records)


def web_assets_already_published(output):
    receipt_path = output / 'public-verification.json'
    if not receipt_path.is_file():
        return False
    receipts = json.loads(receipt_path.read_text())
    plan = json.loads((output / 'release-plan.json').read_text())
    return all(receipts.get(item['key'], {}).get('sha256') == item['sha256']
               for item in plan['assets'])


def verify_site(site, website, output, count, revision):
    origin = 'https://' + SITES[site]

    def read(path):
        return public_bytes(f'{origin}{path}?release={revision}')

    home = read('/')
    markers = (['Explore over 600 maps with'] if site == 'openbaremap' else
               ['Explore over 600 offline hiking maps with'])
    if any(marker.encode() not in home for marker in markers):
        raise ValueError(f'Expected the over 600 maps wording in the homepage at {origin}/')
    if site == 'appsbyonzy':
        from stage_map_collection import PageLinks
        for link in PageLinks(website / 'site/index.html').links:
            href = link.get('href', '')
            if href.startswith('https://openbaremap.com/maps/') and href.encode() not in home:
                raise ValueError(f'Missing map area link at {origin}/: {href}')
    if site == 'openbaremap':
        published = {}
        for path in ('/sitemap.xml', *(f'/explore/{route}/' for route in EXPLORE_ROUTES),
                     *MAP_SET_URLS):
            published[path] = read(path)
            source = website / site / path.lstrip('/')
            if source.is_dir():
                source /= 'index.html'
            if undo_cloudflare_email_protection(published[path]) != source.read_bytes():
                raise ValueError(f'Public page differs from the staged site: {origin}{path}')
        sitemap = published['/sitemap.xml']
        plan = json.loads((output / 'release-plan.json').read_text())
        previews = {entry['id']: entry['url'] for entry in json.loads((output / 'preview-regions.json').read_text())}
        for region in plan['regions']:
            path = f'/maps/{region}/'
            if (origin + path).encode() not in sitemap:
                raise ValueError(f'Missing sitemap entry for {origin}{path}')
            if previews[region].encode() not in read(path):
                raise ValueError(f'Missing interactive preview at {origin}{path}')
            graphic = path + 'coverage.svg'
            if read(graphic) != (website / site / graphic.lstrip('/')).read_bytes():
                raise ValueError(f'Public coverage graphic differs: {origin}{graphic}')


def deploy_sites(output, website, wrangler, projects):
    count = len(json.loads((output / CATALOGUES[0][0]).read_text())['regions'])
    for site, project in projects.items():
        archive_path = output / (site + '-pages.zip')
        revision = digest(archive_path)[:16]
        try:
            verify_site(site, website, output, count, revision)
        except (ValueError, subprocess.CalledProcessError):
            print(f'Deploy {SITES[site]} to Pages project {project}', flush=True)
            # Outside the Git checkout, Wrangler defaults to the project's configured production branch.
            with TemporaryDirectory(prefix='openbaremap-pages-') as directory:
                with ZipFile(archive_path) as archive:
                    archive.extractall(directory)
                subprocess.run([*wrangler, 'pages', 'deploy', '.', '--project-name', project],
                               cwd=directory, check=True)
            for attempt in range(8):
                try:
                    # Do not reuse the pre-deployment cache-buster. A Pages
                    # Worker can briefly retain that response while the new
                    # production deployment is propagating.
                    verify_site(site, website, output, count, f'{revision}-{attempt + 1}')
                    break
                except (ValueError, subprocess.CalledProcessError):
                    if attempt == 7:
                        raise
                    time.sleep(min(2 ** attempt, 10))
        print(f'Verified live Pages site {SITES[site]}', flush=True)


def record_worldwide(output, worldwide):
    distribution = worldwide / 'Distribution/worldwide-catalog-v1.json'
    shutil.copyfile(output / CATALOGUES[1][0], distribution)
    subprocess.run([sys.executable, worldwide / 'Scripts/import_worldwide_catalog.py'], check=True)


def record_and_push(output, website, worldwide, regions, project_paths=()):
    record_worldwide(output, worldwide)
    jobs = (
        (ROOT, 'Record published map collection', [
            'distribution/app-bundles-v1/catalog.json', 'distribution/r2-assets.json', 'config/preview-regions.json',
            *(f'distribution/app-bundles-v1/garmin/{region}/manifest.json' for region in regions),
            *(f'web-preview/{region}-manifest.json' for region in regions),
            *project_paths,
        ]),
        (website, 'Publish OpenBareMap collection pages', [
            'README.md',
            'cloudflare/download-stats/catalog.json',
            'openbaremap/index.html', 'openbaremap/home.css', 'openbaremap/catalogue.js',
            'openbaremap/explore.css', 'openbaremap/maps/index.html',
            'openbaremap/maps/area.css',
            'openbaremap/sitemap.xml', 'site/index.html',
            *(f'openbaremap/explore/{route}/index.html' for route in EXPLORE_ROUTES),
            *(f'openbaremap/{route.lstrip("/")}index.html' for route in MAP_SET_URLS),
            *MAP_SET_MEMBER_PAGES,
            *(f'openbaremap/maps/{region}/{filename}' for region in regions for filename in ('index.html', 'coverage.svg')),
        ]),
        (worldwide, 'Sync published OpenBareMap catalogue', [
            'Distribution/worldwide-catalog-v1.json', 'MapHills/Core/OfflineMaps/WorldwideMapCatalog.json',
        ]),
    )
    for repository, message, paths in jobs:
        git(repository, 'add', '--', *paths)
        if git(repository, 'diff', '--cached', '--name-only', '--', *paths):
            git(repository, 'commit', '--only', '-m', message, '--', *paths)
        git(repository, 'push', 'origin', 'HEAD:refs/heads/main')
        head = git(repository, 'rev-parse', 'HEAD')
        if remote_main(repository) != head:
            raise ValueError(f'{repository}: GitHub main does not match {head}')
        print(f'Verified GitHub main for {repository} at {head}', flush=True)


def record_and_push_web_only(output, website, regions, project_paths=()):
    """Record public downloads and pages without changing either app catalogue."""
    jobs = (
        (ROOT, 'Publish maps with app catalogue deferred', [
            'distribution/r2-assets.json', 'config/preview-regions.json',
            *(f'distribution/app-bundles-v1/garmin/{region}/manifest.json' for region in regions),
            *(f'web-preview/{region}-manifest.json' for region in regions),
            *project_paths,
        ]),
        (website, 'Publish OpenBareMap maps with app catalogue deferred', [
            'cloudflare/download-stats/catalog.json',
            'openbaremap/index.html', 'openbaremap/home.css', 'openbaremap/catalogue.js',
            'openbaremap/explore.css', 'openbaremap/maps/index.html',
            'openbaremap/maps/area.css',
            'openbaremap/sitemap.xml', 'site/index.html',
            *(f'openbaremap/explore/{route}/index.html' for route in EXPLORE_ROUTES),
            *(f'openbaremap/{route.lstrip("/")}index.html' for route in MAP_SET_URLS),
            *MAP_SET_MEMBER_PAGES,
            *(f'openbaremap/maps/{region}/{filename}' for region in regions
              for filename in ('index.html', 'coverage.svg')),
        ]),
    )
    for repository, message, paths in jobs:
        git(repository, 'add', '--', *paths)
        if git(repository, 'diff', '--cached', '--name-only', '--', *paths):
            git(repository, 'commit', '--only', '-m', message, '--', *paths)
        git(repository, 'push', 'origin', 'HEAD:refs/heads/main')
        head = git(repository, 'rev-parse', 'HEAD')
        if remote_main(repository) != head:
            raise ValueError(f'{repository}: GitHub main does not match {head}')
        print(f'Verified GitHub main for {repository} at {head}', flush=True)
