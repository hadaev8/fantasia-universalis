"""Keep the painter's brief in step with the race names and proposed builds."""
import re
from collections import Counter
from pathlib import Path

import yaml


HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / 'data'


def test_painter_briefs():
    races = yaml.safe_load((DATA / 'races.yaml').read_text(encoding='utf-8'))['races']
    builds = yaml.safe_load((DATA / 'portraits.yaml').read_text(encoding='utf-8'))['builds']
    text = (HERE / 'PAINTER.md').read_text(encoding='utf-8')
    seen = []
    build = None
    for section in re.split(r'(?m)(?=^##+ )', text)[1:]:
        heading, _, body = section.partition('\n')
        if heading.startswith('## '):
            build = heading[3:].lower().removesuffix(' cards')
            assert build in builds, heading
            continue
        match = re.fullmatch(r'### (.+) \(`([^`]+)`\)', heading)
        assert match, heading
        name, race = match.groups()
        assert race in builds[build], heading
        assert name == races[race]['name']['en'], heading
        assert re.fullmatch(r'[^.!?]+\.\s+[^.!?]+\.', body.strip()), heading
        seen.append(race)
    assert Counter(seen) == Counter(races.keys())
