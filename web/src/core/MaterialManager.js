import * as THREE from 'three';
import { FINISH_CATEGORIES } from '../config/presets.js';

function makeCanvasTexture(width, height, drawFn, repeatX = 1, repeatY = 1) {
  const c = document.createElement('canvas');
  c.width = width;
  c.height = height;
  const ctx = c.getContext('2d');
  drawFn(ctx, width, height);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.anisotropy = 4;
  return tex;
}

function makeWoodTexture(baseHex, grainHex, vertical = false, repeatX = 1, repeatY = 1) {
  return makeCanvasTexture(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = baseHex;
      ctx.fillRect(0, 0, w, h);
      const base = new THREE.Color(baseHex);
      const grain = new THREE.Color(grainHex);
      const stripes = vertical ? 48 : 80;
      for (let i = 0; i < stripes; i++) {
        const t = (Math.sin(i * 1.7) * 0.5 + 0.5) * 0.45;
        const mix = base.clone().lerp(grain, t * (0.4 + Math.random() * 0.6));
        ctx.fillStyle = `#${mix.getHexString()}`;
        if (vertical) {
          ctx.fillRect((i / stripes) * w, 0, w / stripes + 1, h);
        } else {
          ctx.fillRect(0, (i / stripes) * h, w, h / stripes + 1);
        }
      }
      ctx.strokeStyle = grainHex;
      ctx.globalAlpha = 0.28;
      for (let i = 0; i < 160; i++) {
        ctx.lineWidth = 0.6 + Math.random() * 1.4;
        ctx.beginPath();
        if (vertical) {
          const x = Math.random() * w;
          ctx.moveTo(x, 0);
          ctx.bezierCurveTo(
            x + (Math.random() - 0.5) * 8,
            h * 0.33,
            x + (Math.random() - 0.5) * 8,
            h * 0.66,
            x,
            h
          );
        } else {
          const y = Math.random() * h;
          ctx.moveTo(0, y);
          ctx.bezierCurveTo(
            w * 0.33,
            y + (Math.random() - 0.5) * 8,
            w * 0.66,
            y + (Math.random() - 0.5) * 8,
            w,
            y
          );
        }
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
    },
    repeatX,
    repeatY
  );
}

function makeStoneTexture(baseHex, accentHex, subtle = false, repeatX = 1, repeatY = 1) {
  return makeCanvasTexture(
    512,
    512,
    (ctx, w, h) => {
      ctx.fillStyle = baseHex;
      ctx.fillRect(0, 0, w, h);
      const base = new THREE.Color(baseHex);
      const acc = new THREE.Color(accentHex);
      for (let i = 0; i < (subtle ? 90 : 180); i++) {
        const rx = Math.random() * w;
        const ry = Math.random() * h;
        const r = 18 + Math.random() * 75;
        const g = ctx.createRadialGradient(rx, ry, 2, rx, ry, r);
        const col = base.clone().lerp(acc, Math.random() * (subtle ? 0.32 : 0.55));
        g.addColorStop(
          0,
          `rgba(${Math.round(col.r * 255)},${Math.round(col.g * 255)},${Math.round(col.b * 255)},${subtle ? 0.16 : 0.22})`
        );
        g.addColorStop(1, 'rgba(0,0,0,0)');
        ctx.fillStyle = g;
        ctx.fillRect(rx - r, ry - r, r * 2, r * 2);
      }
    },
    repeatX,
    repeatY
  );
}

export class MaterialManager {
  constructor() {
    this.cutPlane = new THREE.Plane(new THREE.Vector3(0, -1, 0), 10.0);
    this.cutEnabled = false;
    this.cutHeight = 1.15;
    this.groups = {
      walls: new Set(),
      floor: new Set(),
      cabinets: new Set(),
      countertop: new Set(),
      doors: new Set(),
      doorFrames: new Set(),
      bathDark: new Set(),
      bathLight: new Set(),
      kitchenTile: new Set(),
      porcelainFloor: new Set(),
    };
    this.cuttableMaterials = new Set();
    this.categoryTextures = new Map();
    this.activeFinishes = {};
    for (const cat of FINISH_CATEGORIES) {
      this.activeFinishes[cat.key] = cat.defaultId;
    }
  }

  registerModel(root) {
    const glassCache = new Map();
    root.traverse((obj) => {
      if (!obj.isMesh) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      const col = obj.userData.resolvedCollection || '';
      const nextMats = mats.map((m) => {
        if (!m) return m;
        const nm = (m.name || '').toLowerCase();

        if (nm.includes('glass')) {
          const isFrost = nm.includes('frost');
          const key = isFrost ? 'frost' : 'clear';
          let gm = glassCache.get(key);
          if (!gm) {
            gm = new THREE.MeshPhysicalMaterial({
              color: isFrost ? 0xe6eff2 : 0xdcebf2,
              roughness: isFrost ? 0.32 : 0.06,
              metalness: 0.0,
              transparent: true,
              opacity: isFrost ? 0.72 : 0.22,
              reflectivity: 0.9,
              depthWrite: false,
            });
            gm.name = m.name;
            glassCache.set(key, gm);
          }
          if (col !== 'Floors') this.cuttableMaterials.add(gm);
          return gm;
        }

        const mat = m;
        if (col !== 'Floors' && col !== 'Ceilings') {
          mat.clipShadows = true;
          this.cuttableMaterials.add(mat);
        }

        if (nm.includes('wall')) {
          this.groups.walls.add(mat);
        } else if (nm.includes('oak plank') || nm.includes('oak_plank')) {
          this.groups.floor.add(mat);
        } else if (nm.includes('vertical oak') || nm.includes('kitchen veneer') || nm.includes('cabinet')) {
          this.groups.cabinets.add(mat);
        } else if (nm.includes('counter')) {
          this.groups.countertop.add(mat);
        } else if (nm === 'door' || nm.startsWith('door.')) {
          this.groups.doors.add(mat);
        } else if (nm.includes('doorframe')) {
          this.groups.doorFrames.add(mat);
        } else if (nm.includes('bathroom grey') || nm.includes('bath tile')) {
          this.groups.bathDark.add(mat);
        } else if (nm.includes('bathroom warm') || nm.includes('bath light')) {
          this.groups.bathLight.add(mat);
        } else if (nm.includes('kitchen beige') || nm.includes('backsplash')) {
          this.groups.kitchenTile.add(mat);
        } else if (nm.includes('warm limestone') || nm.includes('limestone porcelain')) {
          this.groups.porcelainFloor.add(mat);
        }

        if (nm.includes('chrome')) {
          mat.metalness = 0.95;
          mat.roughness = 0.16;
        }
        return mat;
      });
      obj.material = Array.isArray(obj.material) ? nextMats : nextMats[0];
    });

    // Apply procedural stone textures to static porcelain & kitchen backsplash materials
    this._setCategoryTextures('kitchenTile', [makeStoneTexture('#b5a99a', '#9c8f7f', true, 1, 1)], (texs) => {
      for (const m of this.groups.kitchenTile) {
        m.map = texs[0];
        m.color.set('#ffffff');
        m.roughness = 0.38;
        m.needsUpdate = true;
      }
    });
    this._setCategoryTextures('porcelainFloor', [makeStoneTexture('#bdb5a7', '#9f9687', true, 1.4, 1.4)], (texs) => {
      for (const m of this.groups.porcelainFloor) {
        m.map = texs[0];
        m.color.set('#ffffff');
        m.roughness = 0.50;
        m.needsUpdate = true;
      }
    });

    for (const cat of FINISH_CATEGORIES) {
      this.applyFinish(cat.key, cat.defaultId);
    }
  }

  registerDynamicObject(obj) {
    const planes = this.cutEnabled ? [this.cutPlane] : [];
    obj.traverse((child) => {
      if (!child.isMesh || !child.material) return;
      const mats = Array.isArray(child.material) ? child.material : [child.material];
      for (const mat of mats) {
        mat.clipShadows = true;
        mat.clippingPlanes = planes;
        mat.needsUpdate = true;
        this.cuttableMaterials.add(mat);
      }
    });
  }

  unregisterDynamicObject(obj) {
    obj.traverse((child) => {
      if (!child.isMesh || !child.material) return;
      const mats = Array.isArray(child.material) ? child.material : [child.material];
      for (const mat of mats) {
        this.cuttableMaterials.delete(mat);
      }
    });
  }

  _setCategoryTextures(categoryKey, textures, applyFn) {
    const prev = this.categoryTextures.get(categoryKey) || [];
    this.categoryTextures.set(categoryKey, textures);
    applyFn(textures);
    for (const oldTex of prev) {
      oldTex.dispose();
    }
  }

  applyFinish(categoryKey, presetId) {
    const cat = FINISH_CATEGORIES.find((c) => c.key === categoryKey);
    if (!cat) return;
    const preset = cat.presets.find((p) => p.id === presetId) || cat.presets[0];
    this.activeFinishes[categoryKey] = preset.id;

    if (categoryKey === 'walls') {
      for (const m of this.groups.walls) {
        m.color.set(preset.hex);
        m.roughness = preset.roughness;
        m.needsUpdate = true;
      }
    } else if (categoryKey === 'floor') {
      const baseCol = new THREE.Color(preset.hex);
      const grainCol = new THREE.Color(preset.grain);
      // Oak planks run north-south (along UV V in world-space metre UVs), so vertical=true aligns grain lengthwise
      const tex = makeWoodTexture(`#${baseCol.getHexString()}`, `#${grainCol.getHexString()}`, true, 1.35, 0.85);
      this._setCategoryTextures('floor', [tex], ([woodTex]) => {
        for (const m of this.groups.floor) {
          const match = (m.name || '').match(/(\d+)/);
          const toneIdx = match ? parseInt(match[1], 10) % 7 : 3;
          const shade = 0.84 + toneIdx * 0.025;
          m.map = woodTex;
          m.color.setRGB(shade, shade, shade);
          m.roughness = preset.roughness;
          m.needsUpdate = true;
        }
      });
    } else if (categoryKey === 'cabinets') {
      const tex = makeWoodTexture(preset.hex, preset.grain, true, 1, 1);
      this._setCategoryTextures('cabinets', [tex], ([cabTex]) => {
        for (const m of this.groups.cabinets) {
          m.map = cabTex;
          m.color.set('#ffffff');
          m.roughness = preset.roughness;
          m.needsUpdate = true;
        }
      });
    } else if (categoryKey === 'countertop') {
      const tex = makeStoneTexture(preset.hex, preset.vein, true, 1, 1);
      this._setCategoryTextures('countertop', [tex], ([stoneTex]) => {
        for (const m of this.groups.countertop) {
          m.map = stoneTex;
          m.color.set('#ffffff');
          m.roughness = preset.roughness;
          m.needsUpdate = true;
        }
      });
    } else if (categoryKey === 'doors') {
      for (const m of this.groups.doors) {
        m.color.set(preset.hex);
        m.roughness = preset.roughness;
        m.needsUpdate = true;
      }
      for (const m of this.groups.doorFrames) {
        m.color.set(preset.frameHex);
        m.roughness = preset.roughness;
        m.needsUpdate = true;
      }
    } else if (categoryKey === 'bath_tiles') {
      const darkTex = makeStoneTexture(preset.hex, '#595956', false, 1.2, 1.2);
      const lightTex = makeStoneTexture(preset.lightHex, preset.hex, true, 1.2, 1.2);
      this._setCategoryTextures('bath_tiles', [darkTex, lightTex], ([dTex, lTex]) => {
        for (const m of this.groups.bathDark) {
          m.map = dTex;
          m.color.set('#ffffff');
          m.roughness = preset.roughness;
          m.needsUpdate = true;
        }
        for (const m of this.groups.bathLight) {
          m.map = lTex;
          m.color.set('#ffffff');
          m.roughness = Math.max(0.18, preset.roughness - 0.04);
          m.needsUpdate = true;
        }
      });
    }
  }

  setCutaway(enabled, height = this.cutHeight) {
    this.cutEnabled = enabled;
    this.cutHeight = height;
    this.cutPlane.constant = height;
    const planes = enabled ? [this.cutPlane] : [];
    for (const mat of this.cuttableMaterials) {
      mat.clippingPlanes = planes;
      mat.needsUpdate = true;
    }
  }

  setCutawayHeight(height) {
    this.cutHeight = height;
    this.cutPlane.constant = height;
  }

  getActiveFinishes() {
    return { ...this.activeFinishes };
  }

  dispose() {
    for (const texs of this.categoryTextures.values()) {
      for (const tex of texs) tex.dispose();
    }
    this.categoryTextures.clear();
  }
}
