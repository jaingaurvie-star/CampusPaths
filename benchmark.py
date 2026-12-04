"""Reproduce all supplied experiment results with `python benchmark.py`."""

import argparse
from csv import DictWriter
import json
from pathlib import Path

from routing import Campus, Landmark, Pathway, load_campus, shortest_route


SCENARIOS = (
    ('Shortest route to Library', 'gate', 'library', False, ()),
    ('Step-free route to Library', 'gate', 'library', True, ()),
    ('Library ramp closed', 'gate', 'library', True, ('library-ramp',)),
    ('Roof Terrace step-free', 'gate', 'roof', True, ()),
    ('Roof Terrace unrestricted', 'gate', 'roof', False, ()),
    ('Start equals destination', 'gate', 'gate', True, ()),
    ('East sports walkway closed', 'east', 'sports', True, ('east-sports',)),
)


def make_grid(side):
    """An orthogonal grid with deterministic extra distance and barrier assignments."""
    landmarks, edges = [], []
    for row in range(side):
        for col in range(side):
            here = f'{row},{col}'
            landmarks.append(Landmark(here, here, 10 * col, 10 * row))
            for direction, there in [('east', (row, col + 1)), ('south', (row + 1, col))]:
                if max(there) >= side:
                    continue
                offset = 7 if direction == 'east' else 3
                key = 31 * row + 19 * col + offset
                metres = 10 + key % 4
                kind = 'stairs' if key % 17 == 0 else 'ramp' if key % 13 == 0 else 'walk'
                grade = {'stairs': None, 'ramp': 10, 'walk': 2}[kind]
                edges.append(Pathway(f'{here}-{direction}', here, f'{there[0]},{there[1]}', metres, kind, grade))
    return Campus(f'{side} by {side}', landmarks, edges)


def campus_trials(campus):
    rows = []
    for name, origin, destination, step_free, closed in SCENARIOS:
        astar = shortest_route(campus, origin, destination, step_free=step_free, closed=closed)
        dijkstra = shortest_route(campus, origin, destination, step_free=step_free, closed=closed, algorithm='dijkstra')
        assert astar.metres == dijkstra.metres
        rows.append({'scenario': name, 'distance_m': astar.metres, 'astar_expanded': len(astar.visited),
                     'dijkstra_expanded': len(dijkstra.visited),
                     'route': ' > '.join(campus.landmarks[node].name for node in astar.landmarks),
                     'path_ids': [path.id for path in astar.paths]})
    return rows


def grid_trials():
    rows = []
    for side in (20, 40, 80):
        grid = make_grid(side)
        last, mid = side - 1, side // 2
        queries = [(f'0,0', f'{mid},{last}'), (f'{mid},0', f'{mid},{last}'),
                   (f'{last},0', f'0,{mid}'), (f'{last},{mid}', f'0,{mid}'),
                   (f'{mid},{last}', f'{mid},0')]
        for origin, destination in queries:
            a = shortest_route(grid, origin, destination)
            d = shortest_route(grid, origin, destination, algorithm='dijkstra')
            assert a.metres is not None and a.metres == d.metres
            rows.append({'grid_side': side, 'nodes': len(grid.landmarks), 'edges': len(grid.paths),
                         'origin': origin, 'destination': destination, 'distance_m': a.metres,
                         'astar_expanded': len(a.visited), 'dijkstra_expanded': len(d.visited)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent / 'results')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    campus = load_campus()
    trials = campus_trials(campus)
    grids = grid_trials()
    with (args.output / 'grid_queries.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = DictWriter(handle, fieldnames=list(grids[0]))
        writer.writeheader()
        writer.writerows(grids)
    summary = []
    for side in (20, 40, 80):
        group = [row for row in grids if row['grid_side'] == side]
        a = sum(row['astar_expanded'] for row in group)
        d = sum(row['dijkstra_expanded'] for row in group)
        summary.append({'side': side, 'queries': len(group), 'nodes': group[0]['nodes'], 'edges': group[0]['edges'],
                        'mean_astar_expanded': a / len(group), 'mean_dijkstra_expanded': d / len(group),
                        'astar_reduction_pct': 100 * (d - a) / d})
    metadata = {'landmarks': len(campus.landmarks), 'paths': len(campus.paths),
                'path_types': {kind: sum(edge.kind == kind for edge in campus.paths.values())
                               for kind in ('walk', 'ramp', 'stairs')},
                'marked_closures': sum(bool(edge.closure_label) for edge in campus.paths.values()),
                'campus_scenarios': trials, 'grid_summary': summary}
    (args.output / 'experiments.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    print('Scenario distances:', ', '.join(f"{row['scenario']}: {row['distance_m']}" for row in trials))
    for row in summary:
        print(f"{row['side']}×{row['side']}: {row['astar_reduction_pct']:.1f}% fewer expanded nodes with A*")


if __name__ == '__main__':
    main()
