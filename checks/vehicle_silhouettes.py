"""Measure original ground vehicle designs against locally held RSI viewer references.

Run manually with the optional reference cache described in docs/BUILD.md.
The build, launcher and fleet test never require CTMs or network access.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio'))
import scan
from ground_models import DESIGNS, draft


def outlines(vertices, faces):
    # Match the baseline's 528-pixel orthographic grid and sample every other pixel.
    return scan.profiles(vertices, faces, 528)[:, 0, ::2, ::2] > -1000


def run():
    refs = json.loads((ROOT / 'studio/vehicle-references.json').read_bytes())
    assert set(refs) == set(DESIGNS)
    comparison = []
    for key, row in refs.items():
        reference = row['reference']
        source = scan.REF / 'vehicle' / (reference + '.ctm')
        if sha256(source.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError(f'Unexpected reference for {key} in {source}')
        v, f = scan.read_ctm('vehicle/' + reference)
        target = outlines(scan.align(v, 'xyz'), f)
        points, faces, levels = draft(key)
        assert np.isfinite(points).all() and len(faces) == len(levels), key
        assert faces.min() >= 0 and faces.max() < len(points), key
        projected = outlines(points, faces)
        areas = (1, 2)
        overlap = (target & projected).sum(areas) / (target | projected).sum(areas)
        before = np.mean(row['baseline'])
        after = overlap.mean()
        print(f'{key:14} {before:5.1%} -> {after:5.1%}    '
              f'top {overlap[0]:5.1%}  side {overlap[1]:5.1%}  front {overlap[2]:5.1%}')
        comparison.append((before, after))
        assert after > before, f'Check {key} against the original body'
    start, end = np.mean(comparison, axis=0)
    print(f'PASS {len(refs)} designs, mean silhouette overlap {start:.1%} -> {end:.1%}')


if __name__ == '__main__':
    run()
