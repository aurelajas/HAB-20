# HAB 20 · interactive 3D property platform

Working files for the HAB 20 sales and leasing platform: a mixed-use building (mall, shops, 231 homes, storage, parking) presented as an interactive 3D website.

Status: test builds. Unit statuses on the web pages are sample data.

## What is here

| Folder | Contents |
|---|---|
| `data/` | Unit lists derived from the model and drawings: 231 homes, 62 shops, 239 storage rooms, 494 parking stalls (`units.json` is what the web pages load). |
| `web/floor-explorer/` | Whole-building explorer: every unit, level by level, with the exterior shell. |
| `web/apartment-live/` | Live 3D view of one apartment (block 1, level +10 m) with lighting baked in Blender: dollhouse and inside views. |
| `web/apartment-render-test/` | Stills and a 360° view of the same apartment, with render times. |
| `blender/` | Blender scenes, extracted geometry and renders per apartment. |
| `pipeline/extract/` | Python: IFC geometry to unit outlines, plan matching, web model export. |
| `pipeline/ifc-subset/` | Python/awk: cutting storeys and single apartments out of the 1.8 GB IFC and 8.5 GB OBJ on a machine with little memory. |
| `pipeline/blender/` | Blender-side helpers (unwrap, bake, denoise, compose). |
| `source/` | Architect's files (see `source/README.md` for what is kept outside the repo). |
| `reference/` | Look and feel references: exterior renders, interior mood, sales plans. |
| `docs/` | Start with `HANDOVER.md` (current state and next steps), then `PIPELINE.md` and `OPEN-QUESTIONS.md`. |

## Running the web pages

Each folder under `web/` is a static page. Serve it with any static server, for example `python -m http.server` inside the folder, and open `index.html`.

## Tools

Python 3 with IfcOpenShell, trimesh, shapely, OpenCV, PyMuPDF; Blender 5.2 (Cycles); three.js 0.160 from a CDN.
