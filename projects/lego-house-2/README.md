# Izzy's House: detailed edition (LEGO model No. 0002)

Same house as `projects/lego-house/`, rebuilt much bigger and with more detail. It is based on his
July 2024 street photo (front and left side) and the two Redfin photos (front and back).

## What's in this folder
| File | What it is |
|---|---|
| `izzy_house_instructions.pdf` | The full building manual: cover, one step per page, parts box for each step, sub-builds in yellow boxes, red arrows on new parts, finished model, parts inventory |
| `cover.png` | The box-art cover (page 1 of the manual) |
| `cover_render.png` | The cover picture before the title is added (Blender render at real toy size with a blurred neighborhood behind it: `tools/cover_scene3.py` + `tools/compose_cover.py`) |
| `parts_list.csv` | Every part: quantity, BrickLink part + color id, **how many LEGO sets it came in, last year made, LEGO element ID** (from Rebrickable's database) |
| `bricklink_wanted_list.xml` | Upload this to BrickLink (Wanted → Upload) to buy everything in one go |
| `house.ldr` | The 3D model (opens in Studio / LeoCAD / LDraw) |
| `preview_front.png`, `preview_back.png` | Finished model views |

## Size and scale
- **1 stud = 1 foot.** The model is 56 × 34 studs (about 45 × 27 cm, 18 × 11 in) and about 28 cm (11 in) tall.
- Wall heights, window and door positions, the garage door (16 ft wide, 7 ft tall), the porch and
  the roof shapes are measured from the photos.
- Roof pitch: the two-story roof is about 41–43° in the photos, and the model uses 45° LEGO slopes.
  The garage and porch roofs are lower (about 31–38°), and the model uses 33° LEGO slopes.

## Detail
- Brick walls use **masonry-profile bricks** (98283 / 15533, Medium Nougat), which have real brick texture.
- Siding walls use **bricks with a groove** (4216 / 2653, Light Bluish Gray), which look like lap siding.
- White trim: a fascia course under every eave and white slopes along every gable edge.
- Double-hung windows (two 1x2x2 windows stacked), a front door with panes, a glass sidelight,
  porch columns, and a garage door with a row of windows.
- Round gable vents (jumper + 2x2 round tile on bricks with a side stud) and black carriage lamps.
- Porch and walk finished with smooth tiles.
- Hidden support walls inside the garage carry the upstairs room that sits over the garage (like the real house).

## Checks (run by the build script, all passed)
- Every part clicks onto studs, or is held by the part above it like a normal LEGO roof row.
- Nothing sits on a sloped or smooth top.
- The whole model is one connected piece.
- Every part appears in the manual exactly once.
- **Every part/color is a real LEGO element.** Each one is checked against Rebrickable's free
  database (`tools/part_check.py`). The CSV shows how many sets each came in and the last year LEGO made it.

## Choices I made (tell me if you want any changed)
- **Roof color is Black.** His shingles are dark charcoal. Dark Bluish Gray would be closer in shade,
  but the 33° hip corners (3675) only came in 3 sets in that color. In Black they came in 94 sets.
- The three hardest-to-find parts are still real and recent, but stocked by fewer sellers:
  - 3044c in Black (1 needed, 8 sets, still made in 2026)
  - 3048c in Black (1 needed, 94 sets, last made 2014). The manual shows it under LDraw's number
    3048b, and the parts list and BrickLink file use 3048c.
  - 2653 in White (20 needed, 11 sets, still made in 2026)
- No yard, trees or driveway on the model itself, house only, as he asked for the first one.
  The neighborhood is only on the cover.
- Back of the house follows the Redfin back photo, simplified: three upstairs windows, a back door,
  a triple window where the bay window is, and two more windows. No deck.
- The garage side walls are siding. The photos don't show them, and that is how most
  brick-front houses on similar streets are built.

## Rebuild
```
python3 tools/house2_model.py                                  # build + checks
RB_DATA=<folder with Rebrickable csv.gz> python3 tools/part_check.py 3037:0   # one-time: builds .cache/rb_index.json
HOUSE_MODEL=house2_model python3 tools/house_booklet.py        # manual, parts list, BrickLink list
blender -b -P tools/cover_scene3.py -- house.obj cover_render.png 160 100   # cover passes (house.obj from LeoCAD -obj)
python3 tools/compose_cover.py cover_render   # sharp model + soft background -> cover_render.png
```
