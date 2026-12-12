"""Render the curated OpenBareMap topic pages from edition metadata."""

from html import escape
from pathlib import Path

from area_groups import area_groups, groups_by_region
from map_sets import map_set
from regions import (IRELAND_UK_TRAIL_TRANCHE, UK_IRELAND_NEXT_TRAILS,
                     UK_IRELAND_TRAILS, WESTERN_WAY, profile)
from site_rails import openbaremap_footer, openbaremap_header


EXPLORE_ROUTES = ('caminos', 'islands', 'long-distance-walks', 'national-parks')


def item(region, *, title=None, description=None):
    return {
        'regions': (region,),
        'title': title,
        'description': description,
    }


def set_entry(slug, *, regions=None, title=None, description=None):
    set_metadata = map_set(slug)
    return {
        'regions': tuple(regions or set_metadata['members']),
        'title': title or set_metadata['title'],
        'description': description or set_metadata['description'],
        'set': slug,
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
        set_entry('via-de-la-plata'),
        set_entry('camino-mozarabe'),
    )),
    ('Other pilgrimage routes', (
        set_entry('via-francigena'),
        item('via-di-francesco'),
        item('camino-ignaciano'),
        item('fatima-ways'),
        item('camino-de-costa-rica'),
        item('shikoku-henro'),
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
    ('Atlantic islands', (
        *(item(region) for region in (
            'faroe-islands', 'azores', 'madeira', 'canary-islands',
        )),
        item('gr130-la-palma'),
        set_entry('gr131'),
        item('gr132-la-gomera'),
    )),
    ('Mediterranean islands', (
        *(item(region) for region in MEDITERRANEAN_ISLANDS),
        item('gr20'),
        item('gr221-ruta-pedra-en-sec'),
        item('gr223-cami-de-cavalls'),
    )),
)
ISLANDS = canonical_topic_groups(ISLANDS)


LONG_DISTANCE_WALKS = (
    ('United Kingdom & Ireland', (
        *(item(region) for region in UK_IRELAND_TRAILS),
        *(item(region) for region in IRELAND_UK_TRAIL_TRANCHE
          if region not in WESTERN_WAY),
        set_entry('western-way'),
        *(item(region) for region in UK_IRELAND_NEXT_TRAILS),
        set_entry('wales-coast-path'),
        item('hadrians-wall-path'),
        item('coast-to-coast-path'),
        set_entry('pennine-way'),
        set_entry('offas-dyke-path'),
        item('great-glen-way'),
        set_entry('southern-upland-way'),
    )),
    ('North American long trails', (
        set_entry('appalachian-trail'),
        set_entry('pacific-crest-trail'),
        set_entry('continental-divide-trail'),
        set_entry('arizona-trail'),
        set_entry('pacific-northwest-trail'),
        item('john-muir-trail'),
        set_entry('colorado-trail'),
        set_entry('great-divide-trail'),
        set_entry('bruce-trail'),
        item('east-coast-trail-newfoundland'),
        set_entry('long-trail'),
        item('tahoe-rim-trail'),
        set_entry('florida-trail'),
        set_entry('ice-age-trail'),
    )),
    ('European routes', (
        item('gr20'),
        item('gr10-gr11-pyrenees'),
        item('rheinsteig'),
        item('moselsteig'),
        item('eifelsteig'),
        item('goldsteig'),
        item('westweg'),
        item('malerweg'),
        item('harzer-hexenstieg'),
        item('rennsteig'),
        set_entry('gr34'),
        item('gr70-stevenson'),
        item('gr367-sentier-cathare'),
        item('gr21-littoral-normandie'),
        item('gr400-volcan-cantalien'),
        set_entry('gr92'),
        item('gr221-ruta-pedra-en-sec'),
        item('gr223-cami-de-cavalls'),
        item('gr240-sulayr'),
        item('gr247-bosques-del-sur'),
        item('gr249-gran-senda-de-malaga'),
        item('gr48-sierra-morena'),
        set_entry('via-alpina-red-trail'),
        item('tour-du-mont-blanc'),
        set_entry('st-olav-ways'),
        set_entry('sentiero-italia'),
        item('laugavegur-fimmvorduhals'),
        item('lycian-way'),
        item('via-transilvanica-terra-saxonum'),
        item('walkers-haute-route'),
        set_entry('nordkalottleden'),
        set_entry('alpe-adria-trail'),
        item('tour-monte-rosa'),
        item('e5-alpine-crossing-oberstdorf-meran'),
        set_entry('via-adriatica'),
    )),
    ('Asia', (
        set_entry('jordan-trail'),
        item('maclehose-trail'),
        set_entry('transcaucasian-trail'),
        set_entry('trans-bhutan-trail'),
        set_entry('pekoe-trail'),
        set_entry('st-paul-trail'),
        set_entry('carian-trail'),
        set_entry('israel-national-trail'),
        set_entry('tokai-nature-trail'),
    )),
    ('Oceania', (
        set_entry('bibbulmun-track'),
        set_entry('australian-alps-walking-track'),
        set_entry('te-araroa'),
        set_entry('new-zealand-great-walks'),
        set_entry('heysen-trail'),
        item('great-ocean-walk'),
        item('cape-to-cape-track'),
        item('paparoa-track'),
        item('lake-waikaremoana-track'),
        item('rakiura-stewart-island'),
        item('queen-charlotte-track'),
        item('great-north-walk'),
    )),
    ('Global additions', (
        item('otter-trail'),
        item('dientes-de-navarino'),
        item('hebridean-way'),
        item('salkantay-trek'),
        item('choquequirao-trek'),
        item('ausangate-circuit'),
    )),
)
LONG_DISTANCE_WALKS = canonical_topic_groups(LONG_DISTANCE_WALKS)


# Route inclusion here is intentionally strict.  A national park must be a
# defining part of the complete route: the route is predominantly in a park,
# spends a substantial continuous section in one, or crosses several parks in
# substantial sections.  Touching a boundary, a short stage on a much longer
# route, and regional/natural/country parks do not qualify.
SUBSTANTIAL_NATIONAL_PARK_ROUTES = (
    # Ireland and the British Isles.
    item('west-highland-way'),
    item('wicklow-way'),
    item('speyside-way'),
    item('pennine-bridleway'),
    item('rob-roy-way'),
    set_entry('wales-coast-path'),
    item('hadrians-wall-path'),
    item('coast-to-coast-path'),
    set_entry('pennine-way'),

    # Continental Europe and its island routes.
    item('gr10-gr11-pyrenees'),
    item('malerweg'),
    item('harzer-hexenstieg'),
    set_entry('gr5'),
    item('gr50-peneda-geres'),
    item('gr52-traversee-du-mercantour'),
    item('gr54-oisans-ecrins'),
    item('gr70-stevenson'),
    set_entry('sentiero-italia'),
    set_entry('nordkalottleden'),
    set_entry('via-alpina-red-trail'),
    set_entry('alpe-adria-trail'),
    set_entry('via-adriatica'),
    item('lycian-way'),
    set_entry('gr131'),
    item('camino-lebaniego-vadiniense'),

    # North America.
    set_entry('appalachian-trail'),
    set_entry('pacific-crest-trail'),
    set_entry('continental-divide-trail'),
    set_entry('pacific-northwest-trail'),
    item('john-muir-trail'),
    set_entry('great-divide-trail'),

    # Africa.
    item('otter-trail'),

    # Oceania.
    set_entry('bibbulmun-track'),
    set_entry('australian-alps-walking-track'),
    set_entry('te-araroa'),
    set_entry('heysen-trail'),
    item('great-ocean-walk'),
    item('cape-to-cape-track'),
    item('great-north-walk'),
    item('tongariro-northern-circuit'),
    item('heaphy-track'),
    item('routeburn-track'),
    item('milford-track'),
    item('kepler-track'),
    item('rakiura-track'),
    item('hump-ridge-track'),
)


NATIONAL_PARKS = (
    ('United Kingdom & Ireland', (
        set_entry('uk-national-parks'), set_entry('ireland-national-parks'),
    )),
    ('United States', (
        set_entry('us-national-parks'),
    )),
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
        'nepal-everest', 'mount-fuji-five-lakes', 'simien-mountains',
        'rwenzori-mountains',
    ))),
    ('Oceania', tuple(item(region) for region in (
        'fiordland', 'aoraki-mount-cook-westland',
        'cradle-mountain-overland-track', 'tasman-peninsula-three-capes',
        'tongariro', 'abel-tasman-coast-track', 'blue-mountains',
        'larapinta-trail', 'grampians-gariwerd', 'heaphy-northwest-kahurangi',
        'paparoa-track', 'rakiura-stewart-island',
    ))),
    ('Routes with substantial national park coverage',
     SUBSTANTIAL_NATIONAL_PARK_ROUTES),
)
NATIONAL_PARKS = canonical_topic_groups(NATIONAL_PARKS)


TOPICS = {
    'caminos': {
        'title': 'Camino hiking maps',
        'eyebrow': 'Explore · Caminos',
        'description': 'Follow Camino routes across Spain, Portugal and France with free offline maps for Garmin and BareGPS Worldwide.',
        'lede': 'Camino routes to Santiago de Compostela and other pilgrim ways, grouped by walk. Multi-map routes are described once, followed by every map section.',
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
    elif entry.get('set'):
        links = (
            f'<a class="explore-map-link" href="/sets/{entry["set"]}/">'
            f'View all {len(regions)} maps in this set</a>'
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
{openbaremap_header()}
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
{openbaremap_footer()}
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
