"""Fictional campus graph, accessibility rules, and two shortest-path algorithms."""

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
import json
from math import hypot, isfinite
from pathlib import Path


DEMO_GRADE_LIMIT = 8
DEFAULT_DATA = Path(__file__).resolve().parent / 'data' / 'campus.json'


@dataclass(frozen=True)
class Landmark:
    id: str
    name: str
    x: float
    y: float
    label: str = 'top'


@dataclass(frozen=True)
class Pathway:
    id: str
    a: str
    b: str
    metres: int
    kind: str
    grade: float | None
    closure_label: str = ''


@dataclass(frozen=True)
class Route:
    landmarks: tuple[str, ...]
    paths: tuple[Pathway, ...]
    metres: int | None
    visited: tuple[str, ...]


class Campus:
    def __init__(self, name, landmarks, paths):
        self.name = name
        self.landmarks = {}
        self.paths = {}
        names = set()
        for node in landmarks:
            if (node.id in self.landmarks or node.name in names or not node.id or not node.name
                    or not isfinite(node.x) or not isfinite(node.y)
                    or node.label not in {'top', 'bottom', 'left', 'right'}):
                raise ValueError(f'Invalid or repeated landmark: {node.id}')
            self.landmarks[node.id] = node
            names.add(node.name)
        if not self.landmarks:
            raise ValueError('The campus graph is empty.')
        self.neighbors = {node_id: [] for node_id in self.landmarks}
        for path in paths:
            if (not path.id or path.id in self.paths or path.a == path.b
                    or path.a not in self.landmarks or path.b not in self.landmarks):
                raise ValueError(f'Invalid or repeated path: {path.id}')
            if (type(path.metres) is not int or path.metres <= 0
                    or path.metres < self.straight_line(path.a, path.b)):
                raise ValueError(f'Length must be a positive integer at least as long as straight-line distance: {path.id}')
            if (path.kind not in {'walk', 'ramp', 'stairs'}
                    or path.grade is not None and (not isfinite(path.grade) or path.grade < 0)):
                raise ValueError(f'Invalid path characteristics: {path.id}')
            self.paths[path.id] = path
            self.neighbors[path.a].append((path.b, path))
            self.neighbors[path.b].append((path.a, path))

    def straight_line(self, a, b):
        start, finish = self.landmarks[a], self.landmarks[b]
        return hypot(start.x - finish.x, start.y - finish.y)


def load_campus(source=DEFAULT_DATA):
    data = json.loads(Path(source).read_text(encoding='utf-8'))
    return Campus(data['name'], [Landmark(**row) for row in data['landmarks']],
                  [Pathway(**row) for row in data['paths']])


def exclusion(path, step_free, closed):
    """Return a reason for exclusion, or an empty string for a usable segment."""
    if path.id in closed:
        return 'Closed'
    if step_free:
        if path.kind == 'stairs':
            return 'Stairs'
        if path.grade is None:
            return 'Grade unknown'
        if path.grade > DEMO_GRADE_LIMIT:
            return 'Over grade limit'
    return ''


def shortest_route(campus, start, goal, *, step_free=True, algorithm='astar', closed=()):
    if start not in campus.landmarks or goal not in campus.landmarks:
        raise ValueError('Choose known start and destination landmarks.')
    if algorithm not in {'astar', 'dijkstra'}:
        raise ValueError(f'Unsupported algorithm: {algorithm}')
    closed = frozenset(closed)
    if not closed <= campus.paths.keys():
        raise ValueError('A closure refers to an unknown path.')

    def heuristic(node):
        return campus.straight_line(node, goal) if algorithm == 'astar' else 0

    tie_order = count()
    queue = [(heuristic(start), next(tie_order), 0, start)]
    distance = {start: 0}
    parent = {}
    visited = []
    while queue:
        _, _, cost, here = heappop(queue)
        if cost != distance[here]:
            continue
        visited.append(here)
        if here == goal:
            nodes, paths = [goal], []
            while nodes[-1] != start:
                previous, segment = parent[nodes[-1]]
                nodes.append(previous)
                paths.append(segment)
            return Route(tuple(reversed(nodes)), tuple(reversed(paths)), cost, tuple(visited))
        for neighbor, segment in campus.neighbors[here]:
            if exclusion(segment, step_free, closed):
                continue
            new_cost = cost + segment.metres
            if new_cost < distance.get(neighbor, float('inf')):
                distance[neighbor] = new_cost
                parent[neighbor] = here, segment
                heappush(queue, (new_cost + heuristic(neighbor), next(tie_order), new_cost, neighbor))
    return Route((), (), None, tuple(visited))
