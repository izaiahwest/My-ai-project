# Izzy Bear: brick-built desk model

An original bear designed for Izzy's desk. It's not a copy of any existing character. Varsity look: dark green jacket with a gold "I", black pants, white high-tops with red collars, tan muzzle.

- About **9.2 in tall**, on a **16 x 16 base plate** (about 5 x 5 in).
- **391 bricks + 1 base plate**, all standard LEGO bricks (1x1 to 2x4), in 7 colors.
- The design checker confirms all bricks connect into one solid piece.

## Files
| File | What it is |
|---|---|
| `izzy_bear_booklet.pdf` | The building booklet: cover, parts list, then one page per layer (24 steps) |
| `bricklink_wanted_list.xml` | Upload to BrickLink to buy every piece in one go |
| `parts_list.csv` | Same parts list as a spreadsheet |
| `izzy_bear.ldr` | 3D LEGO file. Opens in BrickLink Studio (free) to spin it around or make a 3D-style manual |
| `preview.png` | Front / side / back preview |

## How to order (about 5 minutes)
1. Log in at bricklink.com (free account).
2. **Want → Wanted Lists → Upload**. Choose `bricklink_wanted_list.xml` and name the list "Izzy Bear".
3. Open the list and press **Easy Buy**. It finds the fewest sellers that have everything.
4. Check out. BrickLink shows the total before you pay. Prices weren't checked from here.

The model uses only plain bricks in common colors. If one color and size is hard to find (dark green has the fewest sellers), tell us and we'll swap it.

## How to build
- Each page is one layer seen **from above**. The bear's **front is at the bottom of the page**.
- Columns 1–16 and rows A–P match the studs on the base plate (row A = front edge).
- Dotted grey squares show the layer underneath, so you can line things up.
- "Attach underneath" boxes are bricks that sit under an overhang (paws, chin, muzzle). Press each one up under the same row + column of the layer above.
- The top of the head has exposed studs, which is the LEGO look. Smooth tiles can be added later if he wants.

## Changing the design
Everything comes from `tools/lego_bear.py`. Edit the shapes (letter, colors, size) and run `python3 tools/lego_bear.py`. All the files above are rebuilt.
