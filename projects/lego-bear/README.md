# Izzy Bear: brick-built desk model

An original bear designed for Izzy's desk. It's not a copy of any existing character. Varsity look: dark green jacket with a gold "I", black pants, white high-tops with red collars, tan muzzle.

- About **9.2 in tall**, on a **16 x 16 base plate** (about 5 x 5 in).
- **430 bricks + 1 base plate**. It uses only the 5 most common LEGO bricks (2x4 #3001, 2x2 #3003, 1x4 #3010, 1x2 #3004, 1x1 #3005) in 7 standard colors, so it's easy to order.
- **Not yet checked against LEGO's official list of produced parts.** Rebrickable's download was blocked in the cloud session. Once allowed, every part and color gets confirmed.
- The design checker confirms all bricks connect into one solid piece.

## Files
| File | What it is |
|---|---|
| `izzy_bear_booklet.pdf` | LEGO-style booklet: cover, 30 steps with a 3D picture and a parts box on each, a position map, the finished model, and the parts list at the back |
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
- Like a LEGO manual: the blue box shows the pieces for that step, and the big picture shows where they go.
- The small map in the corner shows the same layer from above (front of the bear at the bottom, columns 1–16 and rows A–P match the base plate studs). Grey = layer underneath.
- Pages marked **"Seen from below"** show bricks that go under an overhang (paws, chin, muzzle). The red arrows show where to press them up into place.
- The top of the head has exposed studs, which is the LEGO look. Smooth tiles can be added later if he wants.

## Changing the design
Everything comes from `tools/lego_bear.py`. Edit the shapes (letter, colors, size) and run `python3 tools/lego_bear.py`. All the files above are rebuilt.
