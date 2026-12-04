# CampusPaths

CampusPaths is an offline desktop planner for a fictional campus. It compares A* and Dijkstra on shortest and step-free routes. You can simulate path closures, see the resulting detour, and inspect the path segment by segment.

## Run the app

Use Python 3.10 or newer with Tkinter. The project uses the Python standard library and runs offline. On Linux, install your distribution’s Tkinter package if `python -m tkinter` cannot open its test window.

- Windows users can double-click **Start CampusPaths.cmd** after extracting the ZIP.
- On any supported desktop, open a terminal in the extracted `CampusPaths` folder and run `python app.py` (or `python3 app.py` if that is your Python command).

## Reproduce the results

```sh
python -m unittest discover -s tests -v
python benchmark.py
```

The desktop tests need a graphical session. The remaining tests and benchmark can run headless. Benchmark output goes to `results/`. To keep the supplied results beside a separate run, use `python benchmark.py --output results_check`.

## Project files

| File | Use |
| --- | --- |
| `app.py` | Tkinter controls, map, search overlay and route directions |
| `routing.py` | Data validation, edge filtering, and A* and Dijkstra search |
| `data/campus.json` | Synthetic landmarks and bidirectional paths |
| `benchmark.py`, `results/` | Seven campus scenarios and fifteen queries on three deterministic grids |
| `tests/` | Solver tests, independent shortest-path oracle and desktop tests |
| `docs/CampusPaths_Report.pdf` | Final mini-project report |
| `docs/CampusPaths_Presentation.pptx` | Presentation with speaker notes |
| `docs/Demo_and_Viva.md` | Demo steps and questions for the viva |
| `docs/Team_Contribution.md` | Record of real team contributions to complete before submission |

## What the demo should show

| Main Gate to Library | Expected distance |
| --- | ---: |
| Shortest, no closure | 296 m |
| Step-free, no closure | 431 m |
| Step-free, Library ramp closed | 456 m |

Select the Roof Terrace in step-free mode to see an unreachable destination. For this fictional graph, step-free mode excludes stairs, unknown grades and grades above 8%. Both modes exclude a closed path. The threshold and mapped conditions are demonstration assumptions. The app is for coursework and does not provide real navigation information.
