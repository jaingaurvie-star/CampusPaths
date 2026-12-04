# Demo and viva

## Five-minute walkthrough

| Time | Show | Say |
| --- | --- | --- |
| 0:00–0:40 | Slides 1–2 | Introduce the two users and explain how a stair shortcut changes the route choice. The map is fictional. |
| 0:40–1:25 | Slides 3–4 | Explain vertices, bidirectional paths, hard constraints, and the straight-line heuristic. |
| 1:25–3:05 | Slide 5 and the app | Reset the app and show the 431 m step-free route. Select Shortest and click Find route for 296 m via stairs. Return to Step-free, close the Library ramp and find the 456 m detour. Click the Roof Terrace on the map to show the no-route state. |
| 3:05–4:00 | App or slide 6 | Reset and compare A* and Dijkstra in Step-free mode. Both return 431 m. Turn on Show explored landmarks to compare what was explored. The counts are 9 for A* and 13 for Dijkstra. |
| 4:00–5:00 | Slides 6–7 | Explain the independent all-pairs check, the grid experiment, and what would need verification before a real campus pilot. |

### Backup if the projector or app fails

Slide 5 contains a screenshot of the 456 m detour. Read the distance and segments from it, then use the report’s scenario table for the other cases. You can also run `python benchmark.py` in the extracted project folder to demonstrate the same cases in a terminal.

## Questions every member should be able to answer

**What is the objective function?** Minimize the sum of path lengths in metres over allowed edges. The step-free and closure choices determine what is allowed before costs are compared.

**Why add Dijkstra when A* already works?** Dijkstra uses no heuristic and gives a familiar baseline for cost and expansion counts. The independent Floyd–Warshall oracle provides a check that does not share the production heap loop.

**Why is A* optimal here?** The data validator requires each path length to be at least its endpoints’ straight-line separation. Together with the triangle inequality, this makes straight-line distance to the goal consistent on every usable edge. Filtering preserves that inequality. A* returns when it pops the goal.

**What happens when the source and destination are the same?** The algorithm returns one landmark, zero segments and a distance of zero. An unreachable destination returns no route and displays the number of landmarks explored.

**What counts as a landmark expanded?** Each non-stale node removed from the priority queue, including the goal if reached. An outdated queue entry is skipped. These are search-effort counts, so they are not elapsed times.

**How did you test optimality and route reconstruction?** Both solvers faced all 324 ordered campus pairs in each of six mode and closure combinations, or 3,888 algorithm results. Tests inspect the returned distance, endpoints, summed segments and edge eligibility. The independent oracle supplies expected costs.

**Why is the 8% cutoff set there?** It is a demonstration value chosen to distinguish the example’s 8% library ramp and 11% shortcut. It makes no claim about building codes or individual mobility needs.

**Does an equal path length always imply the exact same route?** No. With equal-cost alternatives, the heap order can select a different predecessor chain. Compare the total cost and check that all returned edges meet the selected constraints.

**What would a pilot need?** A surveyed graph with direction, width, surface and other relevant barriers, a way to verify closure reports, and usability evaluation with campus users. Collect travel time separately if that becomes an objective.
