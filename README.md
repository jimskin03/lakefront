# Lakefront Type D2 — 1:1 Blender Reconstruction & Interactive 3D Walkthrough

An editable 1:1 Blender reconstruction and interactive, walkable Three.js web walkthrough of the **Lakefront Type D2 three-bedroom apartment**, calibrated to the supplied dimensioned floor plan (`9.000 m × 10.778 m` architectural grid) and walkthrough video.

### 🌐 Live Interactive Walkthrough

**[Launch Lakefront Type D2 on GitHub Pages →](https://jimskin03.github.io/lakefront/)**

[![Lakefront Type D2 Interactive 3D Walkthrough Preview](renders/Walkthrough_Preview.png)](https://jimskin03.github.io/lakefront/)

## Interactive Three.js Features

Built with **Vite** and **Three.js** inside [`web/`](web/), exported directly from `Lakefront_Home.blend` via `scripts/export_glb.py`:

- **3 View Modes:**
  - **Walk:** First-person navigation at 1.55 m eye height (`WASD` / Arrow keys, `Shift` to sprint, click-and-drag to look, wall & cabinet collision sliding).
  - **Dollhouse:** Orbit cutaway view with a live cutaway height slider (`0.40 m – 3.05 m`).
  - **Plan:** Top-down overhead view with floating 1:1 room dimension labels (`m × m`).
- **Interactive Doors:** Click any of the 8 doors directly in 3D (or press `E` nearby) to animate open/close, plus **Open All / Close All**.
- **Live Finish Customization:** Swap procedural PBR materials in real time for **Walls & Ceilings**, **Oak Flooring**, **Kitchen Cabinets**, **Countertop**, **Doors & Frames**, and **Bathroom Tiles**.
- **Modular Layers:** Toggle Ceilings, Kitchen, Bath 2, Master Bath, Doors, Windows, Services, and Skirting.
- **1:1 Furniture Staging:** Place scaled furniture (`3-Seater Sofa`, `Coffee Table`, `TV Console`, `Dining Set`, `Queen Bed`, `Wardrobe`, `Study Desk`, `Refrigerator`, `Washing Machine`) with ghost preview, Rotate (`R`), Delete, auto-save (`localStorage`), and **Export / Import JSON** for finishes, lighting, and layout.
- **1:1 Tape Measure:** Press `M` (or click **Measure**) and click any two 3D surfaces for live `m` / `cm` / `ft` readouts.
- **Lighting & Navigation:** Time-of-day presets (`Daylight`, `Morning`, `Golden Hour`, `Evening Warm`), sun azimuth and exposure sliders, room teleport strip, and clickable 2D minimap with live FOV cone.

## Rendered Blender Views

All 10 views were rendered on **Google Colab (Tesla T4, Blender 5.3.1, Cycles OptiX, 128 samples)**.

| Cutaway Overview | Floor Plan (1:1 Grid) |
| --- | --- |
| ![Cutaway Overview](renders/Lakefront_Cutaway.png) | ![Top Plan](renders/Lakefront_Plan.png) |

| Living Room | Living to Entrance |
| --- | --- |
| ![Living Room](renders/Living_Room.png) | ![Living to Entrance](renders/Living_to_Entrance.png) |

| Kitchen | Master Bedroom |
| --- | --- |
| ![Kitchen](renders/Kitchen.png) | ![Master Bedroom](renders/Master_Bedroom.png) |

| Bedroom 2 | Bedroom 3 |
| --- | --- |
| ![Bedroom 2](renders/Bedroom_2.png) | ![Bedroom 3](renders/Bedroom_3.png) |

| Bath 2 | Master Bath |
| --- | --- |
| ![Bath 2](renders/Bathroom.png) | ![Master Bath](renders/Master_Bath.png) |

## Blender File & Scenes

Open **[Lakefront_Home.blend](Lakefront_Home.blend)** in Blender 5.2+ (built with **5.3.1**). Use the scene selector to switch between:

| Scene | Purpose |
| --- | --- |
| `01 - Full apartment` | Full-height editable model with room/component collections and interior cameras (`929` objects, `8` doors). |
| `02 - Cutaway overview` | Derived presentation view cut at `1.12 m`, retaining the north window facade. |
| `03 - Top plan` | Derived overhead view with all walls cut at `1.12 m`, room labels, and calibrated dimension lines. |

All materials are procedural and require no external texture downloads. The four original reference drawings (`floor plan.png`, `electrical.png`, `sanitary.png`, `cold water.png`) are packed inside the `.blend`.

## Scale & Calibration

- **Architectural gridline dimensions (wall centerline to centerline):** **`9.000 m × 10.778 m`** (calibrated to the `floor plan.png` dimension ticks; `0.06%` axis agreement).
- **Outer slab dimensions:** **`9.161 m × 10.919 m`** (including ~150–160 mm exterior walls and ~120 mm bathroom dividing wall).
- **Estimated ceiling heights:** **`2.95 m`** (main rooms) and **`2.55 m`** (bathrooms).
- “North” in object names refers to the top of the supplied drawing; actual compass orientation is unknown.
- Full measurements and validation checks are recorded in [model_notes.json](model_notes.json) and [validation.json](validation.json).

## Local Rebuild & Development

### Rebuild Blender Model & Export GLB
```bash
blender --background --factory-startup --python scripts/build_home.py
blender --background Lakefront_Home.blend --python scripts/audit_blend.py
blender --background Lakefront_Home.blend --python scripts/export_glb.py
```

### Run Render Script
```bash
blender --background Lakefront_Home.blend --python scripts/render_views.py -- --samples 128
```

### Run the Three.js Walkthrough Locally
```bash
cd web
npm install
npm run dev
```

Push changes to `main` to trigger automatic build and deployment via [`.github/workflows/deploy-pages.yml`](.github/workflows/deploy-pages.yml).
