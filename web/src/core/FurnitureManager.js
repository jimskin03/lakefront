import * as THREE from 'three';
import { FURNITURE_CATALOG } from '../config/furnitureCatalog.js';

const STORAGE_KEY = 'lakefront_d2_furniture_v1';

export class FurnitureManager {
  constructor(scene, floorMeshes, floorTopY = 0.035) {
    this.scene = scene;
    this.floorMeshes = floorMeshes;
    this.floorTopY = floorTopY;

    this.group = new THREE.Group();
    this.group.name = 'PlacedFurniture';
    scene.add(this.group);

    this.items = []; // { id, catalogId, mesh, rot }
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
        o.material = o.material.clone();
        o.material.transparent = true;
        o.material.opacity = 0.48;
      }
    });
    g.position.set(2.4, this.floorTopY, -5.0);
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

  placeItem(catalogId, x, z, rotY = 0) {
    const spec = FURNITURE_CATALOG.find((c) => c.id === catalogId);
    if (!spec) return null;
    const mesh = spec.build();
    mesh.position.set(x, this.floorTopY, z);
    mesh.rotation.y = rotY;
    const id = `${catalogId}_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`;
    mesh.userData.furnitureId = id;
    mesh.traverse((o) => {
      if (o.isMesh) o.userData.furnitureId = id;
    });
    this.group.add(mesh);
    const rec = { id, catalogId, mesh, rot: rotY };
    this.items.push(rec);
    this.select(rec);
    this.saveLocal();
    this.onChange?.();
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

  nudgeSelected(dx, dz) {
    if (!this.selected) return;
    this.selected.mesh.position.x += dx;
    this.selected.mesh.position.z += dz;
    this.selectionHelper.setFromObject(this.selected.mesh);
    this.saveLocal();
  }

  deleteSelected() {
    if (!this.selected) return;
    this.group.remove(this.selected.mesh);
    this.items = this.items.filter((i) => i.id !== this.selected.id);
    this.select(null);
    this.saveLocal();
    this.onChange?.();
  }

  clearAll() {
    for (const item of this.items) {
      this.group.remove(item.mesh);
    }
    this.items = [];
    this.select(null);
    this.saveLocal();
    this.onChange?.();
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
    this.clearAll();
    if (!Array.isArray(arr)) return;
    for (const entry of arr) {
      this.placeItem(entry.catalogId, entry.x, entry.z, entry.rot || 0);
    }
    this.select(null);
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
      /* ignore */
    }
  }
}
