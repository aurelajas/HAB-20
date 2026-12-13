# Handover: state of the HAB 20 work on 13 Dec 2026

Read this first when continuing in a new conversation.

## What the client wants

- A premium interactive 3D website to sell and lease HAB 20 (mall, shops, 231 homes, storage, parking). "Live 3D feeling" is the priority.
- Free assets only. The one paid item allowed is Nano Banana Pro images through Figma Weave (about 11 credits per image), within a credit limit the client has **not yet stated**. Ask before every run.
- Walkthrough was postponed, but click-to-move inside the apartment is already in the live view and was welcomed.
- Look and feel comes from two reference folders on the PC (not in the repo while it is public):
  - `Downloads/wetransfer_hab-20_2026-11-24_1327/VERSIONI 3`: exterior renders. Magenta and grey panels, dusk light, planted terraces, HAB MALL signage, courtyard with water. Same folder has sales plans per block and floor.
  - `Downloads/HAB20-Photos`: interior mood (another studio's photos, do not publish). Herringbone light oak, warm greige walls, dark flush doors, sheer curtains plus warm drapes, backlit mirror, travertine accents, track lights and spots, many plants, beige sofas, tan leather.

## Where things are

- PC folder `C:\Users\PC\Downloads\HAB20` (device "zgjim"): architect's PDFs, IFC (1.79 GB), OBJ (8.56 GB), `.mtl`, texture folder, and `web-test\` with everything produced.
- `web-test\blender\`: `apartment-O1-K02-A05.blend` (render scene, intact), `apartment-O1-K02-A05_live.blend` (baking scene, geometry reduced to visible surfaces), `live\` (atlases, `apartment.json`, `sky_out.jpg`), `renders\`, `textures\oak_herringbone_2160mm.jpg`.
- GitHub `aurelajas/HAB-20` (public until the client makes it private; drawings and reference images are held back until then).
- Published pages (private to the client):
  - Floor explorer: slug `e3eaa4d6-36af-4a44-86e5-f488fcd8e264`
  - Unit list sheet: slug `893aa3f9-7aa4-4ff5-a8d4-4aee552ed340`
  - Research doc: `f3f801ae-c0d6-438b-b579-9e9212b307b9` (not updated since the pipeline changed)
  - Apartment render test: slug `69a85702-53e9-4877-b8e6-aacc00d81705`
  - Apartment live 3D: slug `4a4a8faf-bf9f-4508-8586-ccf0c357d715`, last version `1797179003-0f2a`

## The benchmark apartment

- Code `O1-K02-A05` (provisional): three rooms, block 1, level +10.00 m, 108.14 m² on plan, about 86 m² interior.
- Model coordinates (metres, Z up): x 37.5 to 49.5, y 54.7 to 63.0, finished floor z = 10.134, ceiling z = 12.72. Windows face −Y onto the courtyard. True north is not set in the model, so the sun (elevation 38°, rotation 215°) is assumed.
- Rooms (exact outlines in `blender/apartment-O1-K02-A05/rooms_exact.json`): bed1, bed2, living (includes hall and kitchen zone), bath1 (Banjo), bath2 (WC), wc (Depo/storage), plus a loggia at x 47.1 to 49.5, y 54.3 to 57.2.
- Plan says "Parket" in rooms and "Pllaka" in wet rooms and loggia. Kitchen run is along the wall x = 43.764 from y = 54.69 to 59.17, as on the plan.

## Blender scene

- Blender 5.2.3 on the PC, reached through its MCP add-on (`execute_blender_code`). Cycles, OptiX, RTX 5060 Ti (8 GB). AgX with "Medium High Contrast", exposure 0.25, white balance 5300 K / tint 4.
- Collections: `Shell`, `Windows`, `Doors`, `Finishes`, `Fitout` (kitchen, spots), `Lights`, `Context` (opposite wing from `context_*.ply`, ground), `Cameras`, `Live` (baking scene only), hidden `Architect_furniture`, `Other_storeys`.
- Materials are prefixed `HAB_`. Architect's names were remapped: paint and stucco to white/greige, mahogany placeholder to oak, stainless window frames to anthracite. Project textures come from `MA-PK-HAB 20 - 261210_Textures`.
- Render times: 1920×1080 still about 110 s at 1024 samples; 4096×2048 panorama about 3 min.

### Traps already hit

- The architect's model has coplanar duplicate faces (override surfaces in dark ash and plum on top of paint and stucco). Remap or drop them or they flicker.
- Triangulating concave floor outlines with `bmesh.ops.triangulate` before normals exist gives flipped overlapping triangles. Use `mathutils.geometry.tessellate_polygon`.
- Cycles bake is not denoised. Bake lighting (`DIFFUSE`, direct + indirect) and colour separately, denoise the lighting in a compositor node group, multiply, and write through the render pipeline so the view transform is applied (`pipeline/blender/blender_live_lib.py`, also stored in the blend as text `live_lib`).
- Metals and black glass bake black in a diffuse bake. They are exported as separate groups and shaded in the page with an environment map.
- A tool call to Blender times out after roughly 4 minutes, but Blender keeps working. Start the bake, then poll the output file's modification time.
- The glass canopy strips at z = 9.33 below the windows are real design elements, not an error.

## Live view

- Four atlases: `room` 4096² (walls, ceiling, skirting), `detail` 4096² (doors, frames, tiles, loggia), `floor` 4096×2880 (planar UV), `kitchen` 2048². Bake samples 256 to 512; total about 9 minutes.
- `apartment.json`: per mesh, per class (`baked`, `ceiling`, `steel`, `blackglass`) flat float32 buffers in base64 (`pos`, `uv`, `nor`), already in page coordinates: X = x − 43.5, Y = z − 10.134, Z = −(y − 58.85).
- Page: three.js 0.160, unlit `MeshBasicMaterial` with the atlases, glass and metals with an environment map, `sky_out.jpg` as background when inside (rendered from just outside the facade, image centre facing east). Dollhouse hides everything in class `ceiling`.
- Known flaws: front door and gaps under doors are black; outside view has no parallax; hall slightly dark; facade ledge beyond y = 54.0 is clipped away.

## Next steps, in order

1. Furnish: free models (Poly Haven CC0, BlenderKit free tier, sanitary ware from manufacturers). List file name, source and size and get the client's yes before each download to the PC. Model built-ins (wardrobes, vanity) by hand like the kitchen.
2. Curtains (sheer plus warm drapes), backlit mirror, track lights, plants, to match the interior references.
3. Bathroom, WC and storage: fittings and a camera-worthy layout.
4. Outside view: magenta and grey facade colours, planted terraces, courtyard; consider dusk lighting as a second mood.
5. Re-render stills and panorama in the new style (the render test page still shows the earlier plank floor and white walls).
6. Nano Banana Pro staging test on one still, once the client states a credit limit. Model id `af5a6789-c7af-4c46-9a42-70222654e55b`; the client must pick the file in the Weave upload widget.
7. Turn the Blender steps into one parametrised script and run the second apartment type.
8. Link the live apartment view from the floor explorer; update the research doc.

## Still to confirm with the client

See `OPEN-QUESTIONS.md`. Also: Nano Banana credit limit; whether the repo is private yet; narrowing the network setting back from "all sites" after assets are downloaded.
