# Izzy's House: brick-built LEGO model

Izzy's house (from his Redfin photos), with no yard or tree. About **10 in wide x 8 in deep x 9 in tall**.
**514 pieces**, all real LEGO parts from the official LDraw parts library, in 7 colors.

## What's modeled
- **Front:** two-story brick wing with its front gable and double window. Recessed front door with a white porch gable on two white round posts. Lower porch roof running to the garage. Siding upstairs with two windows and the small front gable. Two-car garage with a brown door and a hipped roof.
- **Back:** two stories of siding, back door, double (bay) window, small and large windows, three windows upstairs.
- Concrete foundation strip all around. Dark gray shingle roof made from LEGO roof slopes.
- Not modeled: the tree, lawn, driveway, deck, skylights, the round attic vent.

## Files
| File | What it is |
|---|---|
| `izzy_house_instructions.pdf` | Instruction manual (36 pages): box-art cover, 63 steps two per page with parts boxes, mini-build boxes and red arrows, finished model, parts inventory |
| `bricklink_wanted_list.xml` | Upload to BrickLink → Easy Buy to order everything |
| `parts_list.csv` | Same list as a spreadsheet |
| `house.ldr` | 3D model with build steps (opens in BrickLink Studio / LeoCAD) |
| `preview_front.png`, `preview_back.png` | Finished model |

## How to order
1. bricklink.com → **Want → Wanted Lists → Upload** → `bricklink_wanted_list.xml`.
2. Open the list → **Easy Buy**. The total shows before you pay.

## Not verified yet
- Every part is a real LEGO design. I haven't checked that each part exists in each color, because the Rebrickable parts download was blocked in the cloud session. Colors most worth checking: **Medium Nougat** (house brick) 1x6 and 1x8, and **Tan** 1x8.
- BrickLink IDs for 4 parts were mapped by hand from LDraw names: 3040b→3040, 3044b→3044, 3048b→3048, 60616a→60616.

## How it was made
`tools/house_model.py` designs the house: walls, windows, roof sections, and structure checks (no gaps, nothing sitting on a sloped top, one connected piece).
`tools/house_booklet.py` renders every step with LeoCAD and builds the booklet.
Rebuild: `python3 tools/house_booklet.py` (needs `apt install leocad ldraw-parts xvfb`).

## Cover
- `cover_render.png`: the model rendered in Blender (Cycles, LEGO plastic material, beveled edges) on a built neighborhood street. `tools/cover_scene.py` makes it from the LeoCAD OBJ export.
- `cover.png`: the finished box-art cover (title, badge, piece count) and page 1 of the manual.
