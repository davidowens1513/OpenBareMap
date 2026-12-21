#!/usr/bin/env python3
"""Add country flags and controlled primary classifications to app catalogue titles."""

import argparse
from html import unescape
import json
from pathlib import Path
import re

from catalogue_limits import CATALOGUE_SIZE_LABEL, MAXIMUM_CATALOGUE_BYTES
from explore_pages import TOPICS, topic_region_ids
from regions import REGIONS, profile


CLASSIFICATIONS = (
    'Long-distance trail',
    'National park',
    'Mountain area',
    'Islands',
    'Walking area',
    'Geographical region',
)

# These are deliberately narrow: a geographical region is broad coverage, not
# a convenient fallback for a smaller destination map.
GEOGRAPHICAL_REGIONS = {
    'ireland', 'england-wales', 'scotland',
    'norway-south', 'norway-central', 'norway-north',
}

# Route maps are derived from routeCorridor because that guarantees the named
# trail has a dedicated outline. National parks and the curated island maps are
# sourced from the website collections. Réunion is a whole-island edition even
# though the front-page island collection intentionally stays Mediterranean and
# Atlantic only.
NATIONAL_PARKS = topic_region_ids(TOPICS['national-parks'])
ISLANDS = topic_region_ids(TOPICS['islands']) | {'reunion'}

MOUNTAIN_AREAS = {
    'aconcagua', 'alps-central', 'alps-east', 'alps-tyrol-bavaria', 'alps-west',
    'bucegi-piatra-craiului', 'central-kungsleden', 'cordillera-huayhuash',
    'cusco-inca-trail', 'dolomites', 'east-iceland-viknaslodir',
    'fagaras-mountains', 'garibaldi-whistler', 'hornstrandir',
    'iceland-southern-highlands', 'kackar-mountains', 'manaslu-circuit',
    'menalon-trail', 'montserrat-sant-llorenc-del-munt', 'nepal-annapurna',
    'northern-drakensberg', 'northern-japan-alps', 'northern-kungsleden',
    'peaks-of-the-balkans', 'pyrenees', 'quebrada-de-humahuaca',
    'san-juan-mountains', 'serra-da-estrela', 'southern-kungsleden',
    'tiger-leaping-gorge', 'trollaskagi', 'upper-svaneti',
    'via-dinarica-bosnia', 'vosges-hautes-chaumes', 'white-mountains',
    'cordillera-real-condoriri-huayna-potosi',
}

WALKING_AREAS = {
    'amalfi-bay-of-naples',
    'chianti-via-romea-sanese',
    'greenland-arctic-circle-trail',
    'kumano-kodo',
}

COUNTRY_FALLBACKS = {
    'england-wales': 'England & Wales',
    'ireland': 'Ireland & Northern Ireland',
    'scotland': 'Scotland',
    'norway-central': 'Norway',
    'norway-north': 'Norway',
    'norway-south': 'Norway',
    'cyprus': 'Cyprus',
    'malta': 'Malta',
    'iceland-southern-highlands': 'Iceland',
}

# The first value is ordinary Unicode text, so the existing apps display it
# without new image assets or a release. The second value is the concise country
# label shown beside it.
COUNTRY_PRESENTATION = {
    'Albania': ('🇦🇱', 'Albania'),
    'Albania, Montenegro & Kosovo': ('🇦🇱 🇲🇪 🇽🇰', 'Albania / Montenegro / Kosovo'),
    'Andorra': ('🇦🇩', 'Andorra'),
    'Argentina': ('🇦🇷', 'Argentina'),
    'Argentina & Chile': ('🇦🇷 🇨🇱', 'Argentina / Chile'),
    'Armenia': ('🇦🇲', 'Armenia'),
    'Australia': ('🇦🇺', 'Australia'),
    'Austria & Germany': ('🇦🇹 🇩🇪', 'Austria / Germany'),
    'Austria & Italy': ('🇦🇹 🇮🇹', 'Austria / Italy'),
    'Austria, Slovenia & Italy': ('🇦🇹 🇸🇮 🇮🇹', 'Austria / Slovenia / Italy'),
    'Azerbaijan': ('🇦🇿', 'Azerbaijan'),
    'Bosnia and Herzegovina': ('🇧🇦', 'Bosnia and Herzegovina'),
    'Brazil': ('🇧🇷', 'Brazil'),
    'Bolivia': ('🇧🇴', 'Bolivia'),
    'Bhutan': ('🇧🇹', 'Bhutan'),
    'Bulgaria': ('🇧🇬', 'Bulgaria'),
    'Canada': ('🇨🇦', 'Canada'),
    'Chile': ('🇨🇱', 'Chile'),
    'Colombia': ('🇨🇴', 'Colombia'),
    'Czechia': ('🇨🇿', 'Czechia'),
    'China': ('🇨🇳', 'China'),
    'Croatia': ('🇭🇷', 'Croatia'),
    'Costa Rica': ('🇨🇷', 'Costa Rica'),
    'Cyprus': ('🇨🇾', 'Cyprus'),
    'Ecuador': ('🇪🇨', 'Ecuador'),
    'Ethiopia': ('🇪🇹', 'Ethiopia'),
    'England': ('🇬🇧', 'England'),
    'England & Scotland': ('🇬🇧', 'England / Scotland'),
    'England & Wales': ('🇬🇧', 'England / Wales'),
    'Finland': ('🇫🇮', 'Finland'),
    'France': ('🇫🇷', 'France'),
    'France & Andorra': ('🇫🇷 🇦🇩', 'France / Andorra'),
    'France & Italy': ('🇫🇷 🇮🇹', 'France / Italy'),
    'France, Italy & Monaco': ('🇫🇷 🇮🇹 🇲🇨', 'France / Italy / Monaco'),
    'France & Spain': ('🇫🇷 🇪🇸', 'France / Spain'),
    'France & Switzerland': ('🇫🇷 🇨🇭', 'France / Switzerland'),
    'France, Italy & Switzerland': ('🇫🇷 🇮🇹 🇨🇭', 'France / Italy / Switzerland'),
    'France, Spain & Andorra': ('🇫🇷 🇪🇸 🇦🇩', 'France / Spain / Andorra'),
    'Georgia': ('🇬🇪', 'Georgia'),
    'Germany / Czechia': ('🇩🇪 🇨🇿', 'Germany / Czechia'),
    'Germany': ('🇩🇪', 'Germany'),
    'Germany & Austria': ('🇩🇪 🇦🇹', 'Germany / Austria'),
    'Germany, Austria & Italy': ('🇩🇪 🇦🇹 🇮🇹', 'Germany / Austria / Italy'),
    'Germany & Belgium': ('🇩🇪 🇧🇪', 'Germany / Belgium'),
    'Germany & Switzerland': ('🇩🇪 🇨🇭', 'Germany / Switzerland'),
    'Germany, Austria, Liechtenstein & Switzerland': ('🇩🇪 🇦🇹 🇱🇮 🇨🇭', 'Germany / Austria / Liechtenstein / Switzerland'),
    'Hungary': ('🇭🇺', 'Hungary'),
    'Slovakia & Czechia': ('🇸🇰 🇨🇿', 'Slovakia / Czechia'),
    'Denmark': ('🇩🇰', 'Denmark'),
    'Lithuania, Latvia & Estonia': ('🇱🇹 🇱🇻 🇪🇪', 'Lithuania / Latvia / Estonia'),
    'Greece': ('🇬🇷', 'Greece'),
    'Greenland': ('🇬🇱', 'Greenland'),
    'Guatemala': ('🇬🇹', 'Guatemala'),
    'Hong Kong': ('🇭🇰', 'Hong Kong'),
    'Iceland': ('🇮🇸', 'Iceland'),
    'India': ('🇮🇳', 'India'),
    'Indonesia': ('🇮🇩', 'Indonesia'),
    'Iraq': ('🇮🇶', 'Iraq'),
    'Israel': ('🇮🇱', 'Israel'),
    'Ireland': ('🇮🇪', 'Ireland'),
    'Ireland & Northern Ireland': ('🇮🇪 🇬🇧', 'Ireland / United Kingdom'),
    'Italy': ('🇮🇹', 'Italy'),
    'Luxembourg': ('🇱🇺', 'Luxembourg'),
    'Italy & Austria': ('🇮🇹 🇦🇹', 'Italy / Austria'),
    'Italy & Slovenia': ('🇮🇹 🇸🇮', 'Italy / Slovenia'),
    'Japan': ('🇯🇵', 'Japan'),
    'Jordan': ('🇯🇴', 'Jordan'),
    'Kenya': ('🇰🇪', 'Kenya'),
    'Kenya & Uganda': ('🇰🇪 🇺🇬', 'Kenya / Uganda'),
    'Kingdom of Denmark': ('🇫🇴', 'Faroe Islands'),
    'Malta': ('🇲🇹', 'Malta'),
    'Malaysia': ('🇲🇾', 'Malaysia'),
    'Madagascar': ('🇲🇬', 'Madagascar'),
    'Mexico': ('🇲🇽', 'Mexico'),
    'Montenegro': ('🇲🇪', 'Montenegro'),
    'Morocco': ('🇲🇦', 'Morocco'),
    'Namibia': ('🇳🇦', 'Namibia'),
    'Nepal': ('🇳🇵', 'Nepal'),
    'Netherlands': ('🇳🇱', 'Netherlands'),
    'New Zealand': ('🇳🇿', 'New Zealand'),
    'Norway': ('🇳🇴', 'Norway'),
    'Norway & Sweden': ('🇳🇴 🇸🇪', 'Norway / Sweden'),
    'Norway, Sweden & Finland': ('🇳🇴 🇸🇪 🇫🇮', 'Norway / Sweden / Finland'),
    'Northern Ireland': ('🇬🇧', 'Northern Ireland'),
    'Peru': ('🇵🇪', 'Peru'),
    'Poland & Slovakia': ('🇵🇱 🇸🇰', 'Poland / Slovakia'),
    'Poland & Czechia': ('🇵🇱 🇨🇿', 'Poland / Czechia'),
    'Poland': ('🇵🇱', 'Poland'),
    'Portugal': ('🇵🇹', 'Portugal'),
    'Portugal & Spain': ('🇵🇹 🇪🇸', 'Portugal / Spain'),
    'Romania': ('🇷🇴', 'Romania'),
    'Scotland': ('🇬🇧', 'Scotland'),
    'South Africa': ('🇿🇦', 'South Africa'),
    'South Africa & Lesotho': ('🇿🇦 🇱🇸', 'South Africa / Lesotho'),
    'South Korea': ('🇰🇷', 'South Korea'),
    'Spain': ('🇪🇸', 'Spain'),
    'Spain & France': ('🇪🇸 🇫🇷', 'Spain / France'),
    'Sri Lanka': ('🇱🇰', 'Sri Lanka'),
    'Slovenia': ('🇸🇮', 'Slovenia'),
    'Slovenia, Croatia, Bosnia and Herzegovina & Montenegro': (
        '🇸🇮 🇭🇷 🇧🇦 🇲🇪',
        'Slovenia / Croatia / Bosnia and Herzegovina / Montenegro',
    ),
    'Sweden': ('🇸🇪', 'Sweden'),
    'Switzerland & Italy': ('🇨🇭 🇮🇹', 'Switzerland / Italy'),
    'Switzerland, France & Italy': ('🇨🇭 🇫🇷 🇮🇹', 'Switzerland / France / Italy'),
    'Switzerland': ('🇨🇭', 'Switzerland'),
    'Taiwan': ('🇹🇼', 'Taiwan'),
    'Switzerland, Liechtenstein & Italy': ('🇨🇭 🇱🇮 🇮🇹', 'Switzerland / Liechtenstein / Italy'),
    'Tanzania': ('🇹🇿', 'Tanzania'),
    'Türkiye': ('🇹🇷', 'Türkiye'),
    'Uganda': ('🇺🇬', 'Uganda'),
    'United Kingdom & France': ('🇬🇧 🇫🇷', 'United Kingdom / France'),
    'United States': ('🇺🇸', 'United States'),
    'United States / Canada': ('🇺🇸 🇨🇦', 'United States / Canada'),
    'USA': ('🇺🇸', 'United States'),
    'Wales': ('🇬🇧', 'Wales'),
}


def classification_for(region):
    metadata = profile(region)
    if metadata.get('routeCorridor'):
        return 'Long-distance trail'
    if region in NATIONAL_PARKS:
        return 'National park'
    if region in ISLANDS:
        return 'Islands'
    if region in GEOGRAPHICAL_REGIONS:
        return 'Geographical region'
    if region in MOUNTAIN_AREAS:
        return 'Mountain area'
    if region in WALKING_AREAS:
        return 'Walking area'
    raise ValueError(f'Choose a primary catalogue classification for {region}')


def website_countries(map_pages):
    countries = {}
    for region in REGIONS:
        page = Path(map_pages) / region / 'index.html'
        if page.is_file():
            match = re.search(r'<p class="eyebrow">OpenBareMap · (.*?)</p>', page.read_text())
            if match:
                countries[region] = unescape(match.group(1))
        if region not in countries and region in COUNTRY_FALLBACKS:
            countries[region] = COUNTRY_FALLBACKS[region]
        # Freshly prepared maps do not have website pages until staging. Keep
        # their country in the region profile so Explore, map-set and catalogue
        # generation can all run before the first publication.
        if region not in countries and profile(region).get('country'):
            countries[region] = profile(region)['country']
    return countries


def base_title(region):
    title = profile(region)['label']
    for country in sorted(COUNTRY_PRESENTATION, key=len, reverse=True):
        suffix = ' · ' + country
        if title.endswith(suffix):
            return title[:-len(suffix)]
    return title


def title_with_location(region, location):
    result = f'{base_title(region)}\n{location} · {classification_for(region)}'
    if len(result) > 160:
        raise ValueError(f'Catalogue title exceeds the app limit for {region}: {result}')
    return result


def catalogue_title(region, country):
    flags, display_country, _ = catalogue_country_metadata(region, country)
    return title_with_location(region, f'{flags} {display_country}')


def catalogue_country_metadata(region, country):
    try:
        flags, display_country = COUNTRY_PRESENTATION[country]
    except KeyError as error:
        raise ValueError(f'Add a flag presentation for {country!r} ({region})') from error
    country_codes = []
    for flag in flags.split():
        scalars = [ord(character) for character in flag]
        if len(scalars) != 2 or not all(0x1F1E6 <= value <= 0x1F1FF for value in scalars):
            raise ValueError(f'Use ISO regional-indicator flags for {country!r} ({region})')
        country_codes.append(''.join(chr(value - 0x1F1E6 + ord('A')) for value in scalars))
    return flags, display_country, country_codes


def presented_location(title):
    classifications = '|'.join(map(re.escape, CLASSIFICATIONS))
    # Accept both the original one-line presentation and the current forced
    # two-line form so a published baseline can always be regenerated.
    match = re.search(rf'(?: · |\n)(.+) · (?:{classifications})$', title)
    return match.group(1) if match else None


def apply_catalogue_presentation(path, countries, *, require_all=False):
    path = Path(path)
    document = json.loads(path.read_text())
    entries = document['regions']
    ids = {entry['id'] for entry in entries}
    unknown = ids - set(REGIONS)
    if unknown:
        raise ValueError(f'Catalogue contains unknown map IDs: {", ".join(sorted(unknown))}')
    missing = []
    for entry in entries:
        region = entry['id']
        if region in countries:
            _, display_country, country_codes = catalogue_country_metadata(region, countries[region])
            entry['title'] = catalogue_title(region, countries[region])
            entry['country'] = display_country
            entry['countryCodes'] = country_codes
            entry['classification'] = classification_for(region)
        else:
            location = presented_location(entry['title'])
            if location:
                entry['title'] = title_with_location(region, location)
            else:
                missing.append(region)
    if require_all and missing:
        raise ValueError(f'Country metadata is missing for: {", ".join(sorted(missing))}')
    encoded = json.dumps(document, ensure_ascii=False, separators=(',', ':')) + '\n'
    if len(encoded.encode()) > MAXIMUM_CATALOGUE_BYTES:
        raise ValueError(f'Presented Worldwide catalogue exceeds the {CATALOGUE_SIZE_LABEL} limit')
    path.write_text(encoded)
    return document


def validate_classifications():
    return {region: classification_for(region) for region in REGIONS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalogue', type=Path)
    parser.add_argument('--website-map-pages', type=Path, required=True)
    args = parser.parse_args()
    countries = website_countries(args.website_map_pages)
    document = apply_catalogue_presentation(args.catalogue, countries, require_all=True)
    counts = {classification: 0 for classification in CLASSIFICATIONS}
    for entry in document['regions']:
        counts[classification_for(entry['id'])] += 1
    print(f'Presented {len(document["regions"])} catalogue maps: {counts}')


if __name__ == '__main__':
    main()
