# Lakefront home replica

An editable Blender reconstruction of the **Type D2, three-bedroom apartment**, based on the dimensioned floor plan and walkthrough supplied in this project's `references` folder.

Open **Lakefront_Home.blend** in Blender 5.2 or newer. The file opens on the cutaway overview. Use Blender's scene selector to switch between:

| Scene | Purpose |
| --- | --- |
| 01 - Full apartment | Full-height model, with room/component collections and interior cameras. |
| 02 - Cutaway overview | Presentation view cut at 1.12 m, retaining the window facade. |
| 03 - Top plan | Overhead view with all walls cut at 1.12 m and room labels. |

The cutaway scenes are derived snapshots. Edit the main apartment scene for modelling work, or edit `scripts/build_home.py` and rebuild all three scenes together.

## What is reproduced

- The L-shaped apartment outline, entrance recess, living/dining space, three bedrooms, two bathrooms, kitchen, yard and exterior A/C ledge.
- Partitions, eight door openings and door leaves, facade windows, service windows and north A/C compartment louvres.
- The unfurnished condition visible in the walkthrough: light wood-look plank floors, grey doors, white walls and skirting.
- Kitchen base cabinets, pale worktop, single-bowl sink, mixer and tiled backsplash, following the actual video rather than the schematic kitchen furniture.
- Tiled bathrooms with toilets, basins, plumbing ledges, boxed service risers, exposed shower fittings and floor drains.
- Entrance fire extinguisher, distribution board, door closer, and representative visible switches/outlets.

Materials are procedural and require no texture downloads. The four original drawings are packed into the `.blend`. The video is not embedded. The plan image reference is in the hidden **References** collection.

## Scale and limits

The drawing's stated overall dimensions are **9.000 m × 10.778 m**. These are the overall bounding dimensions, not the floor area of a rectangle: the apartment footprint has recesses. Interior positions were traced from the raster drawing and are approximate.

The main ceiling is estimated at **3.00 m**, and the bathroom ceilings at **2.65 m**. Door/window heights, fixture dimensions and finish colours are estimated from the walkthrough. They are editable in the script. “North” in object names means the top of the supplied plan; actual compass orientation is unknown.

This is a visual reconstruction, not a measured building survey. Concealed service routing, absent furniture, neighbouring towers and landscaping are not modelled. Lighting includes soft photographic fill for clear renders. The yard court window and A/C ledge enclosure have less visual evidence than the main rooms.

The main apartment's ceiling collection is hidden **in the viewport only** to make the interior easier to navigate; ceilings still appear in interior renders. In the cutaway scenes, shortened walls and missing ceilings are presentation choices.

## Rebuild

From this folder in PowerShell:

```powershell
blender --background --factory-startup --python scripts/build_home.py
```

Add `-- --preview` for quick cutaway and living-room renders, or `-- --render` for the complete render set. Rebuilding replaces the generated `.blend`; save manual edits under a different filename first.

`model_notes.json` records the source scale, opening coordinates, assumptions and model counts. `scripts/render_views.py` renders saved scenes without rebuilding geometry.
