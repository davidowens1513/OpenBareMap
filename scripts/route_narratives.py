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

# A few early route builds used numbered packaging anchors instead of place names.
# These public-facing highlights are taken from the linked route bodies and land managers.
ROUTE_WAYPOINTS = {
    'north-downs-way': ('Farnham', 'Guildford', 'Box Hill', 'Canterbury', 'Dover'),
    'speyside-way': ('Buckie', 'Fochabers', 'Craigellachie', 'Aviemore', 'Newtonmore'),
    'burren-way': ('Lahinch', 'Cliffs of Moher', 'Doolin', 'Ballyvaughan', 'Corofin'),
    'sheeps-head-way': ('Bantry', 'Durrus', 'Ahakista', 'Kilcrohane', 'Sheep’s Head'),
    'glyndwrs-way': ('Knighton', 'Llanidloes', 'Machynlleth', 'Lake Vyrnwy', 'Welshpool'),
    'peddars-way-norfolk-coast-path': (
        'Knettishall Heath', 'Castle Acre', 'Hunstanton', 'Wells-next-the-Sea', 'Cromer',
    ),
    'western-way-galway': ('Oughterard', 'Maam', 'Lough Inagh', 'Leenaun'),
    'western-way-mayo': ('Leenaun', 'Westport', 'Newport', 'Bellacorick', 'Ballycastle'),
    'causeway-coast-way': ('Portstewart', 'Portrush', 'Giant’s Causeway', 'Ballintoy', 'Ballycastle'),
    'yorkshire-wolds-way': ('Hessle', 'Market Weighton', 'Fridaythorpe', 'Filey'),
    'pennine-bridleway': ('Middleton Top', 'Peak District', 'Settle', 'Mary Towneley Loop', 'Ravenstonedale'),
    'john-muir-way': ('Helensburgh', 'Loch Lomond', 'Falkirk', 'Edinburgh', 'Dunbar'),
    'fife-coastal-path': ('Kincardine', 'North Queensferry', 'St Andrews', 'Newport-on-Tay', 'Newburgh'),
    'rob-roy-way': ('Drymen', 'Aberfoyle', 'Callander', 'Killin', 'Pitlochry'),
    'st-cuthberts-way': ('Melrose', 'St Boswells', 'Kirk Yetholm', 'Wooler', 'Lindisfarne'),
    'mourne-way': ('Newcastle', 'Tollymore Forest', 'Spelga', 'Rostrevor'),
    'national-famine-way': ('Strokestown', 'Clondra', 'Mullingar', 'Maynooth', 'Dublin'),
}

GENERIC_DESTINATIONS = {'island', 'start', 'finish', 'centre', 'center'}
GENERIC_DESTINATION_PATTERN = re.compile(
    r'(?:(?:route|section|stage|part|map)-?\d+|(?:gr\d+|hrp)-(?:atlantic|mediterranean))$', re.I,
)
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
    if region in ROUTE_WAYPOINTS:
        return list(ROUTE_WAYPOINTS[region][:limit])
    metadata = metadata or profile(region)
    destinations = [
        (key, value) for key, value in metadata.get('destinations', {}).items()
        if (key.lower() not in GENERIC_DESTINATIONS
            and not GENERIC_DESTINATION_PATTERN.fullmatch(key))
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


def public_opening(coverage):
    """Turn terse build coverage metadata into a natural opening sentence."""
    parts = coverage.strip().split('. ')
    first = parts[0].rstrip('.')
    first = re.sub(r',\s*(?:with|in)\s+(?:a\s+)?10 km\b.*$', '', first, flags=re.I)
    first = re.sub(r'\bcomplete mapped\b', 'complete', first, flags=re.I)
    first = re.sub(r'\bformally mapped\b', 'established', first, flags=re.I)
    numbered = re.fullmatch(r'(.+?)\s+\d+/\d+\s+(.+)', first)
    if numbered:
        route, section = numbered.groups()
        route = re.sub(r'^(?:The\s+)?complete\s+', '', route, flags=re.I)
        route = re.sub(r'^The\s+', '', route, flags=re.I)
        if section.lower().startswith('section'):
            opening = f'This map covers {section} of the {route}.'
        else:
            opening = f'This map covers the {section} section of the {route}.'
    else:
        if first.startswith('The '):
            first = first[0].lower() + first[1:]
        opening = f'This map covers {first}.'
    remainder = '. '.join(parts[1:]).strip()
    remainder = re.sub(r'\bThis edition covers\b', 'It covers', remainder)
    remainder = re.sub(r'\bThis edition follows\b', 'It follows', remainder)
    remainder = re.sub(r'\bThe highlighted (?:line|route)\b', 'The route shown', remainder)
    if remainder and not remainder.endswith('.'):
        remainder += '.'
    return f'{opening} {remainder}'.strip()


def route_narrative(region, *, family=None, section=False, metadata=None):
    """Build approximately 100 words of route-specific copy for an edition."""
    metadata = metadata or profile(region)
    sentences = [public_opening(metadata['coverage'])]
    points = route_points(region, metadata=metadata)
    if len(points) >= 3:
        sentences.append(
            f'Places shown along the way include {_join_places(points)}.'
        )
    elif len(points) == 2:
        sentences.append(
            f'The walk links {points[0]} and {points[1]}.'
        )
    sentences.append(
        'Coverage extends 10 km to either side of the route, bringing nearby paths, settlements, '
        'access points and surrounding terrain into view.'
    )
    parks = SECTION_NATIONAL_PARKS.get(region, ()) if section else ROUTE_NATIONAL_PARKS.get(region, ())
    parks_copy = park_sentence(parks, section=section)
    if parks_copy:
        sentences.append(parks_copy)
    sentences.extend((
        'The surrounding detail helps with planning approaches, finding services near the trail '
        'and understanding how the walk fits into the wider landscape.',
        'Open the preview to explore the walk in detail, then use the downloads below to save the '
        'map or GPX track for offline use.',
        'Before setting out, check the linked route website for current conditions, access advice '
        'and temporary diversions.',
    ))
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


def route_set_opening(item):
    opening = item['description'].strip()
    before, separator, after = opening.rpartition(', presented ')
    if separator and re.search(r'\b(?:maps?|editions?|sections?)\.?$', after, flags=re.I):
        opening = before + '.'
    opening = re.sub(r'\bformally mapped\b', 'established', opening, flags=re.I)
    return re.sub(r'\bcomplete mapped\b', 'complete', opening, flags=re.I)


def route_card_summary(region):
    opening = public_opening(profile(region)['coverage'])
    parks = park_sentence(SECTION_NATIONAL_PARKS.get(region, ()), section=True)
    return ' '.join(filter(None, (opening, 'The map includes a 10 km route corridor.', parks)))


def route_set_narrative(item):
    """Build a broader whole-route overview for a multi-map route page."""
    count = len(item['members'])
    sentences = [route_set_opening(item)]
    points = route_set_points(item)
    sentences.append(
        f'Together, the {count} maps cover the entire journey and keep it available for '
        'practical offline use.'
    )
    if len(points) >= 3:
        sentences.append(
            f'Places shown along the way include {_join_places(points)}.'
        )
    sentences.append(
        'The maps are arranged in route order and can be downloaded individually or as a complete set.'
    )
    sentences.append(
        'Each map includes a 10 km corridor around the route, showing nearby paths, settlements, '
        'access points and surrounding terrain.'
    )
    parks_copy = park_sentence(ROUTE_NATIONAL_PARKS.get(item['slug'], ()))
    if parks_copy:
        sentences.append(parks_copy)
    sentences.append(
        'Use the individual map pages for a closer look and section GPX files, or download the '
        'complete map set and full-route GPX here.'
    )
    sentences.append(
        'Before setting out, check the linked route website for current conditions, access advice '
        'and temporary diversions.'
    )
    return ' '.join(sentences)

