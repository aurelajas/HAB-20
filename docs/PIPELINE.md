# Pipeline

1. **Cut the IFC by storey** (`pipeline/ifc-subset/subset*.py`). The IFC is 1.79 GB with 18.6 M entities and has no spaces or zones, so it is streamed and split into storey files that fit in memory.
2. **Geometry to units** (`pipeline/extract/`). `geom*.py` turns each storey into meshes. `pipeline.py` finds homes from walls and doors (rooms that connect through interior doors, bounded by entrance doors), then matches each to the area stamp on the PDF plans. `mallunits.py` takes shop outlines from the PDF fills and aligns them to the model. `storage.py` does storage rooms and parking stalls.
3. **Web models** (`export*.py`, `shell*.py`). Per-level models and a visibility-culled exterior shell, written as JSON with base64 buffers.
4. **Apartment interiors** (`blender/`). `objbox.awk` cuts one apartment out of the architect's OBJ with its material names. In Blender the shell gets the project's materials, finishes per room from the plan (parquet / tile), a kitchen where the plan shows it, daylight and spots. Stills and 360° views render with Cycles.
5. **Live view**. Surfaces visible from inside are kept, unwrapped and baked (lighting and colour separately, lighting denoised, then multiplied) into four atlases. The page shows them unlit, so it matches the Cycles look and runs on phones.

## Coordinates

Model metres, Z up. Web pages use X = x − cx, Y = z − z0, Z = −(y − cy). Level elevation = 10 + 3·(n − 2) for IFC storey n (2…12).

## Not scripted yet

The Blender scene for the first apartment was built step by step in a live session. The scene files are in `blender/`; the steps will be turned into a parametrised script when the second apartment type is done.
