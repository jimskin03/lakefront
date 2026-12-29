import * as THREE from 'three';
import { FURNITURE_CATALOG } from '../config/furnitureCatalog.js';

const STORAGE_KEY = 'lakefront_d2_furniture_v1';

function disposeObject3D(obj) {
  obj.traverse((child) => {
    if (child.isMesh) {
      child.geometry?.dispose();
      if (Array.isArray(child.material)) {
        child.material.forEach((m) => m.dispose());
      } else {
        child.material?.dispose();
      }
    }
  });
}

export class FurnitureManager {
  constructor(scene, floorMeshes, floorTopY = 0.035, materialManager = null) {
    this.scene = scene;
    this.floorMeshes = floorMeshes;
    this.floorTopY = floorTopY;
    this.materialManager = materialManager;

    this.group = new THREE.Group();
    this.group.name = 'PlacedFurniture';
    scene.add(this.group);

    this.items = []; // { id, catalogId, name, mesh, rot }
    this.selected = null;
    this.placingCatalogId = null;
    this.ghost = null;

    this.selectionHelper = new THREE.BoxHelper(new THREE.Object3D(), 0xe0b87a);
    this.selectionHelper.visible = false;
    scene.add(this.selectionHelper);

    this.onChange = null;
  }

  setPlacing(catalogId) {
    this.placingCatalogId = catalogId;
    if (this.ghost) {
      this.scene.remove(this.ghost);
      disposeObject3D(this.ghost);
      this.ghost = null;
    }
    if (!catalogId) return;
    const spec = FURNITURE_CATALOG.find((c) => c.id === catalogId);
    if (!spec) return;
    const g = spec.build();
    g.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = false;
        o.receiveShadow = false;
        o.material.transparent = true;
        o.material.opacity = 0.48;
      }
    });
    g.visible = false;
    this.ghost = g;
    this.scene.add(g);
  }

  updateGhost(raycaster) {
    if (!this.ghost) return;
    const hits = raycaster.intersectObjects(this.floorMeshes, false);
    if (hits.length > 0) {
      this.ghost.visible = true;
      this.ghost.position.set(hits[0].point.x, this.floorTopY, hits[0].point.z);
    } else {
      this.ghost.visible = false;
    }
  }

  placeItem(catalogId, x, z, rotY = 0, { select = true, persist = true } = {}) {
    const spec = FURNITURE_CATALOG.find((c) => c.id === catalogId);
    if (!spec) return null;
    if (!Number.isFinite(x) || !Number.isFinite(z) || !Number.isFinite(rotY)) return null;

    const mesh = spec.build();
    mesh.position.set(x, this.floorTopY, z);
    mesh.rotation.y = rotY;
    const id = `${catalogId}_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;
    mesh.userData.furnitureId = id;
    mesh.traverse((o) => {
      if (o.isMesh) o.userData.furnitureId = id;
    });
    this.materialManager?.registerDynamicObject(mesh);
    this.group.add(mesh);

    const rec = { id, catalogId, name: spec.name, mesh, rot: rotY };
    this.items.push(rec);
    if (select) {
      this.select(rec);
    }
    if (persist) {
      this.saveLocal();
      this.onChange?.();
    }
    return rec;
  }

  handleClick(raycaster) {
    if (this.placingCatalogId && this.ghost) {
      const hits = raycaster.intersectObjects(this.floorMeshes, false);
      if (hits.length > 0) {
        const pt = hits[0].point;
        this.placeItem(this.placingCatalogId, pt.x, pt.z, this.ghost.rotation.y);
        return { action: 'placed' };
      }
      return null;
    }
    const meshes = this.items.map((i) => i.mesh);
    if (!meshes.length) {
      this.select(null);
      return null;
    }
    const hits = raycaster.intersectObjects(meshes, true);
    if (hits.length > 0) {
      const fid = hits[0].object.userData.furnitureId;
      const rec = this.items.find((i) => i.id === fid);
      this.select(rec || null);
      return { action: 'selected', rec };
    }
    this.select(null);
    return null;
  }

  select(rec) {
    this.selected = rec;
    if (rec) {
      this.selectionHelper.setFromObject(rec.mesh);
      this.selectionHelper.visible = true;
    } else {
      this.selectionHelper.visible = false;
    }
    this.onChange?.();
  }

  rotateActive(deltaRad = Math.PI / 4) {
    if (this.ghost) {
      this.ghost.rotation.y += deltaRad;
      return;
    }
    if (!this.selected) return;
    this.selected.rot += deltaRad;
    this.selected.mesh.rotation.y = this.selected.rot;
    this.selectionHelper.setFromObject(this.selected.mesh);
    this.saveLocal();
  }

  deleteSelected() {
    if (!this.selected) return;
    const victim = this.selected;
    this.materialManager?.unregisterDynamicObject(victim.mesh);
    this.group.remove(victim.mesh);
    disposeObject3D(victim.mesh);
    this.items = this.items.filter((i) => i.id !== victim.id);
    this.select(null);
    this.saveLocal();
  }

  clearAll({ persist = true } = {}) {
    for (const item of this.items) {
      this.materialManager?.unregisterDynamicObject(item.mesh);
      this.group.remove(item.mesh);
      disposeObject3D(item.mesh);
    }
    this.items = [];
    this.selected = null;
    this.selectionHelper.visible = false;
    if (persist) {
      this.saveLocal();
      this.onChange?.();
    }
  }

  serialize() {
    return this.items.map((i) => ({
      catalogId: i.catalogId,
      x: Number(i.mesh.position.x.toFixed(3)),
      z: Number(i.mesh.position.z.toFixed(3)),
      rot: Number(i.rot.toFixed(4)),
    }));
  }

  loadData(arr) {
    this.clearAll({ persist: false });
    if (Array.isArray(arr)) {
      for (const entry of arr) {
        if (!entry || typeof entry !== 'object') continue;
        this.placeItem(entry.catalogId, Number(entry.x), Number(entry.z), Number(entry.rot) || 0, {
          select: false,
          persist: false,
        });
      }
    }
    this.saveLocal();
    this.onChange?.();
  }

  saveLocal() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(this.serialize()));
    } catch {
      /* ignore quota */
    }
  }

  loadLocal() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      this.loadData(JSON.parse(raw));
    } catch {
      /* ignore corrupted storage */
    }
  }
}
