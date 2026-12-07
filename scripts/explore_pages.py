"""Render the curated OpenBareMap topic pages from edition metadata."""

from html import escape
from pathlib import Path

from area_groups import area_groups, groups_by_region
from regions import (APPALACHIAN_TRAIL, PACIFIC_CREST_TRAIL, VIA_FRANCIGENA,
                     UK_IRELAND_NATIONAL_PARKS, UK_IRELAND_TRAILS, profile)


EXPLORE_ROUTES = ('caminos', 'islands', 'long-distance-walks', 'national-parks')


def item(region, *, title=None, description=None):
    return {
        'regions': (region,),
        'title': title,
        'description': description,
    }


def series(title, description, *regions):
    return {
        'regions': regions,
        'title': title,
        'description': description,
    }


def canonical_topic_groups(groups):
    """Regroup curated topic entries using the canonical large-area taxonomy."""
    canonical = area_groups(include_empty=False)
    by_region = groups_by_region()
    entries = [entry for _heading, items in groups for entry in items]
    grouped = {group['id']: [] for group in canonical}
    for entry in entries:
        area_ids = {by_region[region]['id'] for region in entry['regions']}
        if len(area_ids) != 1:
            raise ValueError(f'Explore entry crosses canonical areas: {entry["regions"]}')
        grouped[area_ids.pop()].append(entry)
    return tuple(
        (group['title'], tuple(grouped[group['id']]))
        for group in canonical if grouped[group['id']]
    )


CAMINOS = (
    ('Routes to Santiago', (
        item('camino-frances'),
        item('camino-portugues'),
        item('camino-del-norte'),
        item('camino-primitivo'),
        item('camino-ingles'),
        item('camino-de-invierno'),
        item('camino-sanabres'),
        item('camino-finisterre-muxia'),
        item('camino-lebaniego-vadiniense'),
        item('via-podiensis'),
        item('via-tolosana-camino-aragones'),
    )),
    ('Longer Camino routes', (
        series(
            'Vía de la Plata',
            'The route from Seville to Granja de Moreruela via Mérida, Cáceres, '
            'Salamanca and Zamora. From Granja de Moreruela, the Camino Sanabrés '
            'continues west to Santiago de Compostela.',
            'via-de-la-plata-1-seville-zafra',
            'via-de-la-plata-2-zafra-caceres',
            'via-de-la-plata-3-caceres-salamanca',
            'via-de-la-plata-4-salamanca-granja-de-moreruela',
        ),
        series(
            'Camino Mozárabe',
            'Routes from Almería, Granada, Málaga and Jaén converge before '
            'continuing through Córdoba to Mérida, where the Camino Mozárabe '
            'meets the Vía de la Plata.',
            'camino-mozarabe-1-almeria-granada',
            'camino-mozarabe-2-granada-malaga-jaen-cordoba',
            'camino-mozarabe-3-cordoba-merida',
        ),
    )),
    ('Other pilgrimage routes', (
        series(
            'Via Francigena',
            'The full pilgrimage route from Canterbury to Santa Maria di Leuca, '
            'via Reims, Lausanne, Rome, Benevento and Bari, divided into nine maps.',
            *VIA_FRANCIGENA,
        ),
        item('via-di-francesco'),
        item('camino-ignaciano'),
        item('fatima-ways'),
    )),
    ('Other routes', (
        item('rota-vicentina'),
    )),
)
CAMINOS = canonical_topic_groups(CAMINOS)


MEDITERRANEAN_ISLANDS = (
    'balearic-islands', 'corsica', 'sardinia', 'sicily', 'crete', 'cyprus', 'malta',
    'tuscan-archipelago', 'pontine-islands', 'tremiti-islands', 'dalmatian-islands',
    'kvarner-islands', 'ionian-islands', 'cyclades', 'dodecanese', 'evia-sporades',
    'saronic-islands', 'north-east-aegean-islands', 'kythira-antikythira',
)

ISLANDS = (
    ('Atlantic islands', tuple(item(region) for region in (
        'faroe-islands', 'azores', 'madeira', 'canary-islands',
    ))),
    ('Mediterranean islands', tuple(item(region) for region in MEDITERRANEAN_ISLANDS)),
)
ISLANDS = canonical_topic_groups(ISLANDS)


LONG_DISTANCE_WALKS = (
    ('United Kingdom & Ireland', tuple(item(region) for region in UK_IRELAND_TRAILS)),
    ('North American long trails', (
        series(
            'Appalachian Trail',
            'The complete Appalachian Trail from Springer Mountain in Georgia '
            'to Katahdin in Maine, divided into eight adjoining offline maps.',
            *APPALACHIAN_TRAIL,
        ),
        series(
            'Pacific Crest Trail',
            'The complete Pacific Crest Trail from Campo at the Mexican border '
            'to the Canadian border, divided into ten adjoining offline maps.',
            *PACIFIC_CREST_TRAIL,
        ),
        item('john-muir-trail'),
    )),
    ('European routes', (
        item('lycian-way'),
        item('via-transilvanica-terra-saxonum'),
    )),
    ('Asia', (
        item('jordan-trail-dana-petra-wadi-rum'),
    )),
)
LONG_DISTANCE_WALKS = canonical_topic_groups(LONG_DISTANCE_WALKS)


NATIONAL_PARKS = (
    ('United Kingdom & Ireland', tuple(item(region) for region in UK_IRELAND_NATIONAL_PARKS)),
    ('United States', tuple(item(region) for region in (
        'us-yosemite', 'us-great-smoky-mountains', 'us-zion',
        'us-yellowstone-grand-teton', 'us-grand-canyon', 'us-rocky-mountain',
        'us-acadia', 'us-olympic', 'us-glacier', 'mount-rainier',
        'north-cascades', 'us-sequoia-kings-canyon', 'us-shenandoah',
        'us-canyonlands-needles', 'us-capitol-reef', 'us-big-bend',
        'us-guadalupe-mountains', 'us-isle-royale', 'us-denali-park-road',
    ))),
    ('Canada', tuple(item(region) for region in (
        'canadian-rockies-banff', 'canadian-rockies-jasper',
        'canadian-rockies-kananaskis-waterton',
        'vancouver-island-west-coast-trail', 'gros-morne',
    ))),
    ('Europe', tuple(item(region) for region in (
        'sierra-nevada', 'picos-de-europa', 'cinque-terre', 'gran-sasso',
        'sarek-padjelanta', 'oulanka-karhunkierros', 'durmitor',
        'zagori-vikos-gorge', 'mount-olympus', 'rila-bulgaria',
        'velebit-paklenica', 'llogara-karaburun', 'pirin', 'high-tatras',
        'saxon-bohemian-switzerland',
    ))),
    ('Latin America', tuple(item(region) for region in (
        'patagonia-torres-del-paine', 'patagonia-el-chalten',
        'cotopaxi-quilotoa', 'cordillera-blanca', 'cerro-castillo',
        'chapada-diamantina',
    ))),
    ('Africa & Asia', tuple(item(region) for region in (
        'high-atlas-toubkal', 'kilimanjaro', 'cape-peninsula', 'mount-kenya',
        'nepal-everest', 'mount-fuji-five-lakes',
    ))),
    ('Oceania', tuple(item(region) for region in (
        'fiordland', 'aoraki-mount-cook-westland',
        'cradle-mountain-overland-track', 'tasman-peninsula-three-capes',
        'tongariro', 'abel-tasman-coast-track', 'blue-mountains',
        'larapinta-trail', 'grampians-gariwerd', 'heaphy-northwest-kahurangi',
    ))),
)
NATIONAL_PARKS = canonical_topic_groups(NATIONAL_PARKS)


TOPICS = {
    'caminos': {
        'title': 'Camino hiking maps',
        'eyebrow': 'Explore · Caminos',
        'description': 'Follow Camino routes across Spain, Portugal and France with free offline maps for Garmin and BareGPS Worldwide.',
        'lede': 'Camino routes to Santiago de Compostela and connected pilgrim ways, grouped by walk. Multi-map routes are described once, followed by every map section.',
        'groups': CAMINOS,
    },
    'islands': {
        'title': 'Island hiking maps',
        'eyebrow': 'Explore · Islands',
        'description': 'Find free offline hiking maps for islands and archipelagos across the Mediterranean and Atlantic.',
        'lede': 'Island and archipelago maps across the Mediterranean and Atlantic.',
        'groups': ISLANDS,
    },
    'long-distance-walks': {
        'title': 'Long-distance walking maps',
        'eyebrow': 'Explore · Long-distance walks',
        'description': 'Free offline hiking maps for long-distance trails, thru-hikes, circuits and Great Walks around the world.',
        'lede': 'Long trails, multi-day routes and complete walking circuits. Routes split across several maps are described once with every section linked below.',
        'groups': LONG_DISTANCE_WALKS,
    },
    'national-parks': {
        'title': 'National park hiking maps',
        'eyebrow': 'Explore · National parks',
        'description': 'Find free offline hiking maps centred on national parks around the world.',
        'lede': 'Maps where a named national park is a primary focus, grouped by continent.',
        'groups': NATIONAL_PARKS,
    },
}


def topic_region_ids(topic):
    return {
        region
        for _group, items in topic['groups']
        for entry in items
        for region in entry['regions']
    }


def country_line(regions, countries):
    # Import lazily because catalogue_presentation also uses the curated topic
    # definitions in this module when assigning primary classifications.
    from catalogue_presentation import COUNTRY_PRESENTATION

    flags = []
    names = []
    for region in regions:
        country = countries.get(region)
        if not country:
            raise ValueError(f'Explore country metadata is missing for {region}')
        try:
            country_flags, display_country = COUNTRY_PRESENTATION[country]
        except KeyError as error:
            raise ValueError(f'Add an Explore flag presentation for {country!r} ({region})') from error
        for flag in country_flags.split():
            if flag not in flags:
                flags.append(flag)
        for name in display_country.split(' / '):
            if name not in names:
                names.append(name)
    return (
        '<p class="explore-country">'
        f'<span class="country-flags" aria-hidden="true">{" ".join(flags)}</span> '
        f'{escape(" / ".join(names))}</p>'
    )


def render_entry(entry, available, countries):
    regions = tuple(region for region in entry['regions'] if region in available)
    if not regions:
        return ''
    metadata = [profile(region) for region in regions]
    title = entry['title'] or metadata[0]['label']
    if len(regions) == 1:
        country_suffix = ' · ' + countries[regions[0]]
        if title.endswith(country_suffix):
            title = title[:-len(country_suffix)]
    description = entry['description'] or metadata[0]['coverage']
    if len(regions) == 1:
        links = (
            f'<a class="explore-map-link" href="/maps/{regions[0]}/">'
            f'View {escape(metadata[0]["label"])} map details</a>'
        )
    else:
        links = '<p class="map-section-label">Map sections</p><ul class="map-section-links">' + ''.join(
            f'<li><a href="/maps/{region}/">{escape(details["label"])}</a></li>'
            for region, details in zip(regions, metadata)
        ) + '</ul>'
    return (
        '<article class="explore-card">'
        f'<h3>{escape(title)}</h3>{country_line(regions, countries)}'
        f'<p>{escape(description)}</p>{links}</article>'
    )


def render_topic(route, available, countries):
    topic = TOPICS[route]
    groups = ''
    for index, (heading, items) in enumerate(topic['groups'], 1):
        cards = ''.join(render_entry(entry, available, countries) for entry in items)
        if cards:
            groups += (
                f'<section class="explore-group" aria-labelledby="{route}-group-{index}">'
                f'<h2 id="{route}-group-{index}">{escape(heading)}</h2>'
                f'<div class="explore-grid">{cards}</div></section>'
            )
    camino_note = (
        '<p class="topic-note">Looking for a Camino? '
        '<a href="/explore/caminos/">Browse the dedicated Camino collection</a>.</p>'
        if route == 'long-distance-walks' else ''
    )
    nav = ''.join(
        f'<a href="/explore/{item}/"{(" aria-current=\"page\"" if item == route else "")}>{escape(TOPICS[item]["eyebrow"].split(" · ", 1)[1])}</a>'
        for item in EXPLORE_ROUTES
    )
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{escape(topic['description'], quote=True)}">
  <meta name="theme-color" content="#f7f8f2">
  <link rel="canonical" href="https://openbaremap.com/explore/{route}/">
  <link rel="icon" href="/assets/openbaremap.png">
  <link rel="stylesheet" href="/maps/area.css">
  <link rel="stylesheet" href="/explore.css?v=20261207-countries">
  <title>{escape(topic['title'])} | OpenBareMap</title>
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <div class="wrap topbar">
      <a class="brand" href="/"><img src="/assets/openbaremap.png" width="32" height="32" alt="">OpenBareMap</a>
      <nav aria-label="Main navigation"><a href="/maps/">All map areas</a> <a href="/install/">Installation help</a> <a href="https://baregps.com/">BareGPS apps</a></nav>
    </div>
  </header>
  <main class="wrap explore-page" id="main">
    <header class="explore-header">
      <p class="eyebrow">{escape(topic['eyebrow'])}</p>
      <h1>{escape(topic['title'])}</h1>
      <p class="lede">{escape(topic['lede'])}</p>
      {camino_note}
      <nav class="topic-nav" aria-label="Explore topics">{nav}</nav>
    </header>
    {groups}
  </main>
  <footer><div class="wrap">
    <a href="https://github.com/davidowens1513/OpenBareMap">OpenBareMap project and source</a>
    <a href="https://www.openstreetmap.org/copyright">OpenStreetMap data and licence</a>
  </div></footer>
</body>
</html>
'''


def render_explore_pages(site, available, countries=None):
    if countries is None:
        from catalogue_presentation import website_countries
        countries = website_countries(Path(site) / 'maps')
    explore = Path(site) / 'explore'
    for route in EXPLORE_ROUTES:
        destination = explore / route / 'index.html'
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(render_topic(route, set(available), countries))
    return [explore / route / 'index.html' for route in EXPLORE_ROUTES]


if __name__ == '__main__':
    import argparse
    from regions import REGIONS

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path, help='Path to the OpenBareMap site root')
    arguments = parser.parse_args()
    render_explore_pages(arguments.site, REGIONS)
