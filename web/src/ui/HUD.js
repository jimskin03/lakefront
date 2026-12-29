import { FINISH_CATEGORIES, LIGHTING_PRESETS, MODULE_LAYERS } from '../config/presets.js';
import { FURNITURE_CATALOG } from '../config/furnitureCatalog.js';
import * as THREE from 'three';

export class HUD {
  constructor(ctx) {
    this.ctx = ctx; // { rooms, metadata, sceneManager, modelLoader, materialManager, doorController, walkControls, measureTool, furnitureManager }
    this.labelsLayer = document.getElementById('labels-layer');
    this.roomLabels = [];
    this.minimapCanvas = document.getElementById('minimap');
    this.minimapCtx = this.minimapCanvas.getContext('2d');
    this.activeRoomKey = 'living';

    this._buildTopControls();
    this._buildRoomBar();
    this._buildFinishesPanel();
    this._buildModulesPanel();
    this._buildFurnishPanel();
    this._buildLightingPanel();
    this._buildFooterActions();
    this._buildFloorPlanLabels();
    this._bindMinimap();
  }

  _buildTopControls() {
    const modeBtns = document.querySelectorAll('.mode-btn');
    const cutawayBar = document.getElementById('cutaway-bar');
    const cutawaySlider = document.getElementById('cutaway-slider');
    const cutawayVal = document.getElementById('cutaway-val');
    const crosshair = document.getElementById('crosshair');
    const hintText = document.getElementById('hint-text');

    modeBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        const mode = btn.dataset.mode;
        modeBtns.forEach((b) => b.classList.toggle('active', b === btn));
        this.ctx.walkControls.setMode(mode);

        if (mode === 'walk') {
          this.ctx.materialManager.setCutaway(false);
          this.ctx.modelLoader.setCollectionVisible('Ceilings', this._getCeilingToggle());
          cutawayBar.classList.add('hidden');
          crosshair.classList.remove('hidden');
          hintText.textContent = 'WASD / Arrows: Walk · Drag or Click: Look · Shift: Sprint · E: Toggle Door · M: Measure';
        } else {
          const h = parseFloat(cutawaySlider.value);
          this.ctx.materialManager.setCutaway(true, h);
          this.ctx.modelLoader.setCollectionVisible('Ceilings', false);
          cutawayBar.classList.remove('hidden');
          crosshair.classList.add('hidden');
          hintText.textContent = mode === 'plan'
            ? 'Drag: Pan/Orbit · Scroll: Zoom · Click Minimap: Walk · M: Measure'
            : 'Drag: Orbit · Right-drag: Pan · Scroll: Zoom · Click Door: Open/Close';
        }
      });
    });

    cutawaySlider.addEventListener('input', () => {
      const h = parseFloat(cutawaySlider.value);
      cutawayVal.textContent = `${h.toFixed(2)} m`;
      this.ctx.materialManager.setCutawayHeight(h);
    });

    // Measure toggle
    const btnMeasure = document.getElementById('btn-measure');
    const measureBar = document.getElementById('measure-bar');
    btnMeasure.addEventListener('click', () => {
      const next = !this.ctx.measureTool.active;
      this.setMeasureActive(next);
    });
    document.getElementById('btn-clear-measures').addEventListener('click', () => {
      this.ctx.measureTool.clear();
    });

    // Drawer toggle & tabs
    const drawer = document.getElementById('drawer');
    const btnDrawer = document.getElementById('btn-toggle-drawer');
    btnDrawer.addEventListener('click', () => {
      const collapsed = drawer.classList.toggle('collapsed');
      btnDrawer.classList.toggle('active', !collapsed);
    });

    document.querySelectorAll('.dtab').forEach((tab) => {
      tab.addEventListener('click', () => {
        document.querySelectorAll('.dtab').forEach((t) => t.classList.toggle('active', t === tab));
        document.querySelectorAll('.dpanel').forEach((p) => {
          p.classList.toggle('active', p.dataset.panel === tab.dataset.tab);
        });
      });
    });

    this.measureBar = measureBar;
    this.btnMeasure = btnMeasure;
  }

  setMeasureActive(active) {
    this.ctx.measureTool.setActive(active);
    this.btnMeasure.classList.toggle('active', active);
    this.measureBar.classList.toggle('hidden', !active);
    document.getElementById('measure-prompt').textContent = active
      ? 'Click two 3D surfaces to measure (M to exit)'
      : '';
    if (active) {
      this.ctx.furnitureManager.setPlacing(null);
      this._refreshFurnishSelection();
    }
  }

  _getCeilingToggle() {
    const el = document.getElementById('layer-toggle-Ceilings');
    return el ? el.checked : true;
  }

  _buildRoomBar() {
    const bar = document.getElementById('room-bar');
    bar.innerHTML = '';
    for (const room of this.ctx.rooms) {
      const btn = document.createElement('button');
      btn.className = `room-chip ${room.key === this.activeRoomKey ? 'active' : ''}`;
      btn.textContent = room.label;
      btn.title = room.dimsText ? `${room.label} (${room.dimsText})` : room.label;
      btn.addEventListener('click', () => {
        this.activeRoomKey = room.key;
        bar.querySelectorAll('.room-chip').forEach((c) => c.classList.toggle('active', c === btn));
        // Switch to walk mode seamlessly
        document.querySelector('.mode-btn[data-mode="walk"]').click();
        this.ctx.walkControls.teleport(room.spawn, room.look);
      });
      bar.appendChild(btn);
    }
  }

  _buildFinishesPanel() {
    const panel = document.getElementById('panel-finishes');
    panel.innerHTML = '';
    for (const cat of FINISH_CATEGORIES) {
      const wrap = document.createElement('div');
      const title = document.createElement('div');
      title.className = 'group-title';
      title.textContent = cat.label;
      wrap.appendChild(title);

      const grid = document.createElement('div');
      grid.className = 'swatch-grid';
      const lbl = document.createElement('div');
      lbl.className = 'swatch-label';
      lbl.textContent = cat.presets[0].label;

      for (const p of cat.presets) {
        const b = document.createElement('button');
        b.className = `swatch-btn ${p.id === cat.defaultId ? 'active' : ''}`;
        b.style.background = p.hex;
        b.title = p.label;
        b.dataset.cat = cat.key;
        b.dataset.id = p.id;
        b.addEventListener('click', () => {
          this.ctx.materialManager.applyFinish(cat.key, p.id);
          grid.querySelectorAll('.swatch-btn').forEach((x) => x.classList.toggle('active', x === b));
          lbl.textContent = p.label;
        });
        grid.appendChild(b);
      }
      wrap.appendChild(grid);
      wrap.appendChild(lbl);
      panel.appendChild(wrap);
    }
  }

  _buildModulesPanel() {
    const panel = document.getElementById('panel-modules');
    panel.innerHTML = '';

    const doorBox = document.createElement('div');
    doorBox.innerHTML = '<div class="group-title">Interactive Doors (8)</div>';
    const row = document.createElement('div');
    row.className = 'btn-row';
    const openAll = document.createElement('button');
    openAll.className = 'mini-btn';
    openAll.textContent = 'Open All';
    openAll.addEventListener('click', () => this.ctx.doorController.setAllDoors(true));
    const closeAll = document.createElement('button');
    closeAll.className = 'mini-btn';
    closeAll.textContent = 'Close All';
    closeAll.addEventListener('click', () => this.ctx.doorController.setAllDoors(false));
    row.append(openAll, closeAll);
    doorBox.appendChild(row);
    panel.appendChild(doorBox);

    const layerBox = document.createElement('div');
    layerBox.innerHTML = '<div class="group-title">Architectural Layers</div>';
    const list = document.createElement('div');
    list.style.display = 'flex';
    list.style.flexDirection = 'column';
    list.style.gap = '6px';

    for (const layer of MODULE_LAYERS) {
      const lbl = document.createElement('label');
      lbl.className = 'toggle-row';
      lbl.innerHTML = `<span>${layer.label}</span><input type="checkbox" id="layer-toggle-${layer.key}" ${layer.defaultVisible ? 'checked' : ''} />`;
      const input = lbl.querySelector('input');
      input.addEventListener('change', () => {
        this.ctx.modelLoader.setCollectionVisible(layer.key, input.checked);
      });
      list.appendChild(lbl);
    }
    layerBox.appendChild(list);
    panel.appendChild(layerBox);

    const note = document.createElement('div');
    note.className = 'note-box';
    note.textContent = 'Click any door leaf directly in 3D (or press E nearby) to smoothly open or close it.';
    panel.appendChild(note);
  }

  _buildFurnishPanel() {
    const panel = document.getElementById('panel-furnish');
    panel.innerHTML = '';

    const note = document.createElement('div');
    note.className = 'note-box';
    note.textContent = 'Pick a 1:1 scaled piece, click the floor to place. Select a placed item to Rotate (R) or Delete.';
    panel.appendChild(note);

    const grid = document.createElement('div');
    grid.className = 'catalog-grid';
    for (const spec of FURNITURE_CATALOG) {
      const card = document.createElement('button');
      card.className = 'catalog-card';
      card.dataset.id = spec.id;
      card.innerHTML = `<div class="catalog-name">${spec.name}</div><div class="catalog-dim">${spec.dims}</div>`;
      card.addEventListener('click', () => {
        const next = this.ctx.furnitureManager.placingCatalogId === spec.id ? null : spec.id;
        this.ctx.furnitureManager.setPlacing(next);
        if (next) this.setMeasureActive(false);
        this._refreshFurnishSelection();
      });
      grid.appendChild(card);
    }
    panel.appendChild(grid);

    const actions = document.createElement('div');
    actions.className = 'btn-row';
    const rotBtn = document.createElement('button');
    rotBtn.className = 'mini-btn';
    rotBtn.textContent = 'Rotate 45° (R)';
    rotBtn.addEventListener('click', () => this.ctx.furnitureManager.rotateActive(Math.PI / 4));

    const delBtn = document.createElement('button');
    delBtn.className = 'mini-btn danger';
    delBtn.textContent = 'Delete Selected';
    delBtn.addEventListener('click', () => this.ctx.furnitureManager.deleteSelected());

    const clearBtn = document.createElement('button');
    clearBtn.className = 'mini-btn danger';
    clearBtn.textContent = 'Clear All';
    clearBtn.addEventListener('click', () => this.ctx.furnitureManager.clearAll());

    actions.append(rotBtn, delBtn, clearBtn);
    panel.appendChild(actions);

    const countEl = document.createElement('div');
    countEl.className = 'note-box';
    countEl.id = 'furnish-status';
    countEl.textContent = '0 items placed · Auto-saved locally';
    panel.appendChild(countEl);

    this.ctx.furnitureManager.onChange = () => {
      const n = this.ctx.furnitureManager.items.length;
      const sel = this.ctx.furnitureManager.selected;
      countEl.textContent = sel
        ? `Selected: ${sel.catalogId} · ${n} placed`
        : `${n} item${n === 1 ? '' : 's'} placed · Auto-saved locally`;
    };
  }

  _refreshFurnishSelection() {
    const active = this.ctx.furnitureManager.placingCatalogId;
    document.querySelectorAll('.catalog-card').forEach((c) => {
      c.classList.toggle('active', c.dataset.id === active);
    });
  }

  _buildLightingPanel() {
    const panel = document.getElementById('panel-lighting');
    panel.innerHTML = '';

    const pWrap = document.createElement('div');
    pWrap.innerHTML = '<div class="group-title">Time of Day</div>';
    const row = document.createElement('div');
    row.className = 'btn-row';
    for (const p of LIGHTING_PRESETS) {
      const b = document.createElement('button');
      b.className = `mini-btn ${p.id === 'daylight' ? 'active' : ''}`;
      b.textContent = p.label;
      b.dataset.id = p.id;
      b.addEventListener('click', () => {
        const applied = this.ctx.sceneManager.applyLightingPreset(p.id);
        row.querySelectorAll('.mini-btn').forEach((x) => x.classList.toggle('active', x === b));
        document.getElementById('sun-azim').value = applied.sunAzimuth;
        document.getElementById('sun-azim-val').textContent = `${applied.sunAzimuth}°`;
        document.getElementById('exp-slider').value = applied.exposure;
        document.getElementById('exp-val').textContent = applied.exposure.toFixed(2);
      });
      row.appendChild(b);
    }
    pWrap.appendChild(row);
    panel.appendChild(pWrap);

    const azWrap = document.createElement('div');
    azWrap.className = 'slider-row';
    azWrap.innerHTML = `<div class="slider-head"><span>Sun Azimuth</span><span id="sun-azim-val">145°</span></div><input id="sun-azim" type="range" min="0" max="360" step="1" value="145" />`;
    azWrap.querySelector('input').addEventListener('input', (e) => {
      const v = parseInt(e.target.value, 10);
      document.getElementById('sun-azim-val').textContent = `${v}°`;
      this.ctx.sceneManager.setSunAzimuth(v);
    });
    panel.appendChild(azWrap);

    const expWrap = document.createElement('div');
    expWrap.className = 'slider-row';
    expWrap.innerHTML = `<div class="slider-head"><span>Exposure</span><span id="exp-val">1.05</span></div><input id="exp-slider" type="range" min="0.6" max="1.6" step="0.02" value="1.05" />`;
    expWrap.querySelector('input').addEventListener('input', (e) => {
      const v = parseFloat(e.target.value);
      document.getElementById('exp-val').textContent = v.toFixed(2);
      this.ctx.sceneManager.setExposure(v);
    });
    panel.appendChild(expWrap);
  }

  _buildFooterActions() {
    document.getElementById('btn-export-config').addEventListener('click', () => {
      const data = {
        app: 'Lakefront Type D2',
        finishes: this.ctx.materialManager.getActiveFinishes(),
        lighting: {
          preset: this.ctx.sceneManager.currentPreset.id,
          sunAzimuth: this.ctx.sceneManager.sunAzimuth,
          exposure: this.ctx.sceneManager.exposure,
        },
        furniture: this.ctx.furnitureManager.serialize(),
      };
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'lakefront-layout.json';
      a.click();
      URL.revokeObjectURL(url);
    });

    document.getElementById('input-import-config').addEventListener('change', async (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      try {
        const cfg = JSON.parse(await file.text());
        if (cfg.finishes) {
          for (const [k, v] of Object.entries(cfg.finishes)) {
            this.ctx.materialManager.applyFinish(k, v);
          }
          this._syncFinishUI();
        }
        if (cfg.lighting?.preset) {
          this.ctx.sceneManager.applyLightingPreset(cfg.lighting.preset);
          if (typeof cfg.lighting.sunAzimuth === 'number') this.ctx.sceneManager.setSunAzimuth(cfg.lighting.sunAzimuth);
          if (typeof cfg.lighting.exposure === 'number') this.ctx.sceneManager.setExposure(cfg.lighting.exposure);
        }
        if (cfg.furniture) {
          this.ctx.furnitureManager.loadData(cfg.furniture);
        }
      } catch (err) {
        console.error('Invalid config JSON', err);
      }
      e.target.value = '';
    });

    document.getElementById('btn-reset-all').addEventListener('click', () => {
      for (const cat of FINISH_CATEGORIES) {
        this.ctx.materialManager.applyFinish(cat.key, cat.defaultId);
      }
      this._syncFinishUI();
      this.ctx.sceneManager.applyLightingPreset('daylight');
      this.ctx.furnitureManager.clearAll();
      this.ctx.measureTool.clear();
    });
  }

  _syncFinishUI() {
    const active = this.ctx.materialManager.getActiveFinishes();
    document.querySelectorAll('.swatch-btn').forEach((b) => {
      b.classList.toggle('active', active[b.dataset.cat] === b.dataset.id);
    });
  }

  _buildFloorPlanLabels() {
    for (const r of this.ctx.rooms) {
      if (r.key === 'entrance' || r.key === 'hallway') continue;
      const el = document.createElement('div');
      el.className = 'floating-label';
      el.innerHTML = `${r.label}${r.dimsText ? `<span class="dim">${r.dimsText}</span>` : ''}`;
      el.style.display = 'none';
      this.labelsLayer.appendChild(el);
      this.roomLabels.push({ el, pos: new THREE.Vector3(r.center[0], 0.5, r.center[2]) });
    }
  }

  _bindMinimap() {
    this.minimapCanvas.addEventListener('click', (e) => {
      const rect = this.minimapCanvas.getBoundingClientRect();
      const px = ((e.clientX - rect.left) / rect.width) * this.minimapCanvas.width;
      const py = ((e.clientY - rect.top) / rect.height) * this.minimapCanvas.height;
      const { x, z } = this._mapToWorld(px, py);
      document.querySelector('.mode-btn[data-mode="walk"]').click();
      this.ctx.walkControls.teleport2D(x, z);
    });
  }

  _worldToMap(x, z) {
    const w = this.minimapCanvas.width;
    const h = this.minimapCanvas.height;
    const pad = 14;
    const maxW = this.ctx.metadata.outer_slab_dimensions_m[0];
    const maxD = this.ctx.metadata.outer_slab_dimensions_m[1];
    const scale = Math.min((w - pad * 2) / maxW, (h - pad * 2) / maxD);
    const ox = (w - maxW * scale) / 2;
    const oy = (h - maxD * scale) / 2;
    return {
      px: ox + x * scale,
      py: oy + (maxD + z) * scale,
      scale,
      ox,
      oy,
    };
  }

  _mapToWorld(px, py) {
    const w = this.minimapCanvas.width;
    const h = this.minimapCanvas.height;
    const pad = 14;
    const maxW = this.ctx.metadata.outer_slab_dimensions_m[0];
    const maxD = this.ctx.metadata.outer_slab_dimensions_m[1];
    const scale = Math.min((w - pad * 2) / maxW, (h - pad * 2) / maxD);
    const ox = (w - maxW * scale) / 2;
    const oy = (h - maxD * scale) / 2;
    return {
      x: (px - ox) / scale,
      z: (py - oy) / scale - maxD,
    };
  }

  update() {
    // Update floating Plan room labels
    const showPlanLabels = this.ctx.walkControls.mode === 'plan';
    const w = window.innerWidth;
    const h = window.innerHeight;
    for (const rl of this.roomLabels) {
      if (!showPlanLabels) {
        rl.el.style.display = 'none';
        continue;
      }
      const p = rl.pos.clone().project(this.ctx.sceneManager.camera);
      rl.el.style.display = 'block';
      rl.el.style.left = `${(p.x * 0.5 + 0.5) * w}px`;
      rl.el.style.top = `${(-p.y * 0.5 + 0.5) * h}px`;
    }

    // Update live 2D Minimap
    const ctx = this.minimapCtx;
    ctx.clearRect(0, 0, this.minimapCanvas.width, this.minimapCanvas.height);
    ctx.fillStyle = 'rgba(12, 16, 20, 0.85)';
    ctx.fillRect(0, 0, this.minimapCanvas.width, this.minimapCanvas.height);

    const outline = this.ctx.metadata.outline_2d || [];
    if (outline.length) {
      ctx.beginPath();
      outline.forEach(([ox, oz], idx) => {
        const pt = this._worldToMap(ox, oz);
        if (idx === 0) ctx.moveTo(pt.px, pt.py);
        else ctx.lineTo(pt.px, pt.py);
      });
      ctx.closePath();
      ctx.fillStyle = 'rgba(255, 255, 255, 0.08)';
      ctx.fill();
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.35)';
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    // Draw room dividers subtly
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.16)';
    ctx.lineWidth = 1;
    for (const r of this.ctx.rooms) {
      if (r.key === 'entrance' || r.key === 'hallway') continue;
      const p1 = this._worldToMap(r.box.min[0], r.box.min[2]);
      const p2 = this._worldToMap(r.box.max[0], r.box.max[2]);
      ctx.strokeRect(p1.px, p1.py, p2.px - p1.px, p2.py - p1.py);
    }

    // Player dot & FOV cone
    const camPos = this.ctx.sceneManager.camera.position;
    const pl = this._worldToMap(camPos.x, camPos.z);
    const fwd = this.ctx.walkControls.getForward2D();
    const angle = Math.atan2(fwd.z, fwd.x);
    ctx.beginPath();
    ctx.moveTo(pl.px, pl.py);
    ctx.arc(pl.px, pl.py, 22, angle - 0.5, angle + 0.5);
    ctx.closePath();
    ctx.fillStyle = 'rgba(224, 184, 122, 0.32)';
    ctx.fill();

    ctx.beginPath();
    ctx.arc(pl.px, pl.py, 4, 0, Math.PI * 2);
    ctx.fillStyle = '#e0b87a';
    ctx.fill();
    ctx.strokeStyle = '#14181e';
    ctx.lineWidth = 1.2;
    ctx.stroke();
  }
}
