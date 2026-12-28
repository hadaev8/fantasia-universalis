"""Shared input for the gallery, the offline sheet and the probe builder."""
from copy import deepcopy
from pathlib import Path

import yaml
from special_cards import RULES

DATA = Path(__file__).resolve().parents[2] / 'data'
TABLE = yaml.safe_load((DATA / 'portraits.yaml').read_text(encoding='utf-8'))


def pilot(table, excluded=()):
    """Keep race membership and gallery subjects even when the art is withdrawn."""
    result = deepcopy(table)
    skip = set(excluded)
    unknown = skip.difference(*table['builds'].values())
    if unknown:
        raise ValueError(f'Unknown races: {sorted(unknown)}')
    for race in skip:
        result['whole'].pop(race, None)
        result['special'].pop(race, None)
    layered = set()
    for build, kit in list(result['kits'].items()):
        for race in skip:
            kit['heads'].pop(race, None)
        if not kit['heads']:
            del result['kits'][build]
        layered.update((race, kit['sex']) for race in kit['heads'])
    for row in result['gallery']:
        race, female, _, _ = row
        available = race in result['whole'] or (race, 'f' if female == 'yes' else 'm') in layered
        row[3] = 'card' if available else '3D'
    return result


def sources(table):
    yield from table['whole'].values()
    for variants in table['special'].values():
        yield from variants.values()
    for kit in table['kits'].values():
        yield kit['bare']
        for coats in kit['coats'].values():
            yield from coats
        for head in kit['heads'].values():
            yield from head['faces']
            yield from head.get('foreground', [])


def validate(table, folder=None):
    builds = table['builds']
    races = yaml.safe_load((DATA / 'races.yaml').read_text(encoding='utf-8'))['races']
    grouped = [race for group in builds.values() for race in group]
    if sorted(grouped) != sorted(races):
        bad = [r for r in sorted(set(grouped) | races.keys()) if r not in races or grouped.count(r) != 1]
        raise ValueError(f'Expected exactly one build per race: {bad}')
    if not table['whole'].keys() <= set(builds['whole']):
        raise ValueError('Whole cards must belong to the whole build')
    for race, variants in table['special'].items():
        if race not in races or not variants or not variants.keys() <= RULES.keys():
            raise ValueError(f'Invalid special cards for {race}')
    groups = set()
    for build, kit in table['kits'].items():
        if build == 'whole' or not kit['heads'].keys() <= set(builds[build]):
            raise ValueError(f'Heads do not match build: {build}')
        if kit['coat_group'] in groups or kit['sex'] not in ('m', 'f'):
            raise ValueError(f'Invalid sex or repeated coat group: {build}')
        groups.add(kit['coat_group'])
        if not kit['coats'] or not all(kit['coats'].values()) or not kit['coats'].keys() <= table['layers'].keys():
            raise ValueError(f'Missing coats or unknown layer: {build}')
        for race, head in kit['heads'].items():
            if not head['faces'] or not head['ramp']:
                raise ValueError(f'Missing faces or ramp: {race}')
    for mode in (table, table['placeholders']):
        for race, female, ruler, _ in mode['gallery']:
            if race not in races or {female, ruler} - {'yes', 'no'}:
                raise ValueError(f'Invalid gallery entry: {race}, {female}, {ruler}')
    if folder is not None:
        missing = sorted({f'{n}.png' for n in sources(table) if not (folder / f'{n}.png').is_file()})
        if missing:
            raise FileNotFoundError(f'{folder}: missing {", ".join(missing)}')
