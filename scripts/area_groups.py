"""Canonical large-area groups shared by catalogues, websites and Explore pages."""

import json
import re

from openbaremap import ROOT
from regions import REGIONS


SOURCE = ROOT / 'config/preview-region-groups.json'


def group_id(label):
    return re.sub(r'[^a-z0-9]+', '-', label.lower().replace('ü', 'u')).strip('-')


def area_groups(*, include_empty=True):
    source = json.loads(SOURCE.read_text())
    result = []
    assigned = []
    for order, group in enumerate(source):
        regions = tuple(group['regions'])
        if regions or include_empty:
            result.append({
                'id': group_id(group['label']),
                'title': group['label'],
                'order': order,
                'regions': regions,
            })
        assigned.extend(regions)
    if len(assigned) != len(set(assigned)):
        raise ValueError('Canonical area groups contain duplicate map IDs')
    if set(assigned) != set(REGIONS):
        missing = sorted(set(REGIONS) - set(assigned))
        extra = sorted(set(assigned) - set(REGIONS))
        raise ValueError(f'Canonical area groups differ from published maps: missing={missing}, extra={extra}')
    return tuple(result)


def groups_by_region():
    return {
        region: group
        for group in area_groups(include_empty=False)
        for region in group['regions']
    }


def collection_groups(regions):
    requested = set(regions)
    groups = {}
    for group in area_groups(include_empty=False):
        selected = tuple(region for region in group['regions'] if region in requested)
        if selected:
            groups[group['id']] = (group['title'], selected)
    assigned = {region for _title, selected in groups.values() for region in selected}
    if assigned != requested:
        raise ValueError(f'Collection lacks canonical area assignments: {sorted(requested - assigned)}')
    return groups
