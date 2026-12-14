"""Narrative copy and authoritative links for route-edition pages."""

from functools import lru_cache
import json
import re

from national_park_routes import ROUTE_NATIONAL_PARKS, SECTION_NATIONAL_PARKS, park_sentence
from openbaremap import ROOT
from regions import profile, region_path, route_overlay_id


# These fill the small number of route families whose original build records predate
# boundary-source references.  Links point to the route body, land manager or public
# agency responsible for the current route information.
ROUTE_LINKS = {
    'camino-frances': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-portugues': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-del-norte': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-primitivo': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-ingles': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-de-invierno': 'https://santiago.es/en/camino-de-santiago/routes',
    'camino-sanabres': 'https://santiago.es/en/camino-de-santiago/routes',
    'rota-vicentina': 'https://rotavicentina.com/en/walking/',
    'lycian-way': 'https://cultureroutesinturkey.com/the-lycian-way/books-maps-apps/',
    'via-transilvanica-terra-saxonum': 'https://www.viatransilvanica.com/en/',
    'john-muir-trail': 'https://www.nps.gov/yose/planyourvisit/jmt.htm',
    'gr20': 'https://www.visit-corsica.com/en/Explore-Corsica/Our-inspirations/Sports-inspiration/Hiking-and-the-mountains',
    'tour-du-mont-blanc': 'https://www.montourdumontblanc.com/en/the-route',
    'laugavegur-fimmvorduhals': 'https://www.fi.is/en/hiking-trails/trails/laugavegur',
    'maclehose-trail': 'https://www.discoverhongkong.com/eng/explore/great-outdoor/wellness/maclehose-trail.html',
}

FAMILY_LINKS = {
    'via-francigena': 'https://www.viefrancigene.org/en/',
    'appalachian-trail': 'https://appalachiantrail.org/explore/hike-the-a-t/',
    'pacific-crest-trail': 'https://www.pcta.org/discover-the-trail/',
    'continental-divide-trail': 'https://cdtcoalition.org/explore-the-trail/',
    'via-alpina-red-trail': 'https://www.via-alpina.org/via-alpina/',
    'wales-coast-path': 'https://www.walescoastpath.gov.uk/plan-your-visit/interactive-coast-path-map/?lang=en',
    'arizona-trail': 'https://aztrail.org/explore/',
    'pacific-northwest-trail': 'https://www.pnt.org/pnta/know-before-you-go/',
    'new-zealand-great-walks': 'https://www.doc.govt.nz/parks-and-recreation/things-to-do/walking-and-tramping/great-walks/',
    'st-olav-ways': 'https://www.pilegrimsleden.no/en',
    'heysen-trail': 'https://heysentrail.asn.au/heysen-trail/',
    'jordan-trail': 'https://www.jordantrail.org/',
}

GENERIC_DESTINATIONS = {'island', 'start', 'finish', 'centre', 'center'}
WORD = re.compile(r"[\wÀ-ÖØ-öø-ÿĀ-ž’'-]+", re.UNICODE)


def _boundary_reference(region):
    path = ROOT / 'regions' / region / 'boundary-source.json'
    if not path.is_file():
        return None
    reference = json.loads(path.read_text()).get('reference') or {}
    return reference.get('url')


def route_link(region, family=None):
    """Return the best maintained route-information page available."""
    return (_boundary_reference(region) or ROUTE_LINKS.get(region)
            or FAMILY_LINKS.get(family))


def _display_destination(value):
    replacements = {
        'st': 'St', 'us': 'US', 'uk': 'UK', 'nz': 'NZ', 'gr': 'GR',
        'la': 'La', 'le': 'Le', 'de': 'de', 'del': 'del', 'da': 'da',
        'di': 'di', 'du': 'du', 'van': 'van', 'von': 'von',
    }
    words = value.replace('_', '-').split('-')
    rendered = []
    for word in words:
        if word.isdigit():
            rendered.append(word)
        else:
            rendered.append(replacements.get(word.lower(), word.capitalize()))
    return ' '.join(rendered)


def _join_places(values):
    if len(values) == 1:
        return values[0]
    if len(values) == 2:
        return f'{values[0]} and {values[1]}'
    return f'{", ".join(values[:-1])}, and {values[-1]}'


@lru_cache(maxsize=None)
def _route_coordinates(region):
    metadata = profile(region)
    document = json.loads(region_path(region, route_overlay_id(metadata) + '.geojson').read_text())
    coordinates = []
    for feature in document.get('features', ()):
        geometry = feature.get('geometry') or {}
        values = geometry.get('coordinates') or ()
        if geometry.get('type') == 'LineString':
            coordinates.extend(values)
        elif geometry.get('type') == 'MultiLineString':
            for line in values:
                coordinates.extend(line)
    return tuple((float(value[0]), float(value[1])) for value in coordinates)


def _route_position(region, destination):
    lon, lat = destination[:2]
    coordinates = _route_coordinates(region)
    return min(
        range(len(coordinates)),
        key=lambda index: (coordinates[index][0] - lon) ** 2 + (coordinates[index][1] - lat) ** 2,
    )


def route_points(region, limit=5, metadata=None):
    metadata = metadata or profile(region)
    destinations = [
        (key, value) for key, value in metadata.get('destinations', {}).items()
        if key.lower() not in GENERIC_DESTINATIONS
    ]
    destinations.sort(key=lambda item: _route_position(region, item[1]))
    destinations = [_display_destination(key) for key, _value in destinations]
    if len(destinations) <= limit:
        return destinations
    # Keep both ends and distribute the remaining choices across the route list.
    indexes = [round(index * (len(destinations) - 1) / (limit - 1)) for index in range(limit)]
    return [destinations[index] for index in dict.fromkeys(indexes)]


def word_count(value):
    return len(WORD.findall(value))


def route_narrative(region, *, family=None, section=False, metadata=None):
    """Build approximately 100 words of route-specific copy for an edition."""
    metadata = metadata or profile(region)
    coverage = metadata['coverage'].strip()
    sentences = [coverage]
    points = route_points(region, metadata=metadata)
    if len(points) >= 3:
        sentences.append(
            f'The mapped line takes in {_join_places(points)}, giving this edition '
            'a clear sequence of places rather than treating it as general regional coverage.'
        )
    elif len(points) == 2:
        sentences.append(
            f'The route is kept continuous between {points[0]} and {points[1]}, with its nearby '
            'paths and terrain shown in context.'
        )
    else:
        sentences.append(
            'The map follows the published route line in sequence, retaining mapped branches, '
            'connectors and gaps where they form part of the source alignment.'
        )
    if '10 km' not in coverage:
        sentences.append(
            'A 10 km corridor on either side of the route keeps nearby paths, access settlements '
            'and the surrounding topography available offline.'
        )
    parks = SECTION_NATIONAL_PARKS.get(region, ()) if section else ROUTE_NATIONAL_PARKS.get(region, ())
    parks_copy = park_sentence(parks, section=section)
    if parks_copy:
        sentences.append(parks_copy)
    additions = (
        'Use the interactive preview to inspect the alignment, junctions and local topography before downloading the offline map.',
        'Route conditions, access and temporary diversions can change, so current information from the linked route publisher remains important when planning a walk.',
        'Together, the route line and its surrounding detail make the edition useful both for advance study and for offline reference in the field.',
    )
    for addition in additions:
        if word_count(' '.join(sentences)) < 88:
            sentences.append(addition)
    return ' '.join(sentences)


def route_set_points(item, limit=8):
    values = []
    for region in item['members']:
        for value in route_points(region, limit=3):
            if value not in values:
                values.append(value)
    if len(values) <= limit:
        return values
    indexes = [round(index * (len(values) - 1) / (limit - 1)) for index in range(limit)]
    return [values[index] for index in dict.fromkeys(indexes)]


def route_set_narrative(item):
    """Build a broader whole-route overview for a multi-map route page."""
    count = len(item['members'])
    sentences = [item['description'].strip()]
    points = route_set_points(item)
    if len(points) >= 3:
        sentences.append(
            f'Across the full route, the coverage includes places such as {_join_places(points)}. '
            f'Read in order, the {count} editions use adjoining map boundaries to preserve '
            'continuity between one section and the next.'
        )
    else:
        sentences.append(
            f'Read in order, the {count} editions present the complete journey, with adjoining '
            'map boundaries preserving continuity between one section and the next.'
        )
    sentences.append(
        'Each map keeps a 10 km corridor around the route, bringing nearby paths, access '
        'settlements and useful topography into the offline coverage.'
    )
    parks_copy = park_sentence(ROUTE_NATIONAL_PARKS.get(item['slug'], ()))
    if parks_copy:
        sentences.append(parks_copy)
    sentences.append(
        'The numbered map pages give the closer section view and section-only GPX download; '
        'this page provides the complete map set and full-route GPX.'
    )
    if word_count(' '.join(sentences)) < 105:
        sentences.append(
            'Check the linked route publisher for current stage descriptions, access information '
            'and any temporary changes before setting out.'
        )
    return ' '.join(sentences)

