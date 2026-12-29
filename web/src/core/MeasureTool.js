import * as THREE from 'three';

export class MeasureTool {
  constructor(scene, camera, labelsLayer) {
    this.scene = scene;
    this.camera = camera;
    this.labelsLayer = labelsLayer;
    this.active = false;
    this.startPoint = null;
    this.startMarker = null;
    this.entries = [];
    this._projVec = new THREE.Vector3();

    this.group = new THREE.Group();
    this.group.name = 'MeasureTool';
    scene.add(this.group);

    this.markerGeo = new THREE.SphereGeometry(0.032, 14, 14);
    this.markerMat = new THREE.MeshBasicMaterial({ color: 0x4dd0e1, depthTest: false });
    this.lineMat = new THREE.LineBasicMaterial({ color: 0x4dd0e1, depthTest: false });
  }

  setActive(val) {
    this.active = val;
    if (!val && this.startMarker) {
      this.group.remove(this.startMarker);
      this.startMarker = null;
      this.startPoint = null;
    }
  }

  handleClick(raycaster, targetMeshes, maxY = null) {
    if (!this.active) return null;
    const visibleTargets = targetMeshes.filter((m) => m.visible);
    if (!visibleTargets.length) return null;

    const hits = raycaster.intersectObjects(visibleTargets, false);
    const hit = maxY === null
      ? hits[0]
      : hits.find((h) => h.point.y <= maxY + 0.005);
    if (!hit) return null;
    const pt = hit.point.clone();

    if (!this.startPoint) {
      this.startPoint = pt;
      this.startMarker = new THREE.Mesh(this.markerGeo, this.markerMat);
      this.startMarker.position.copy(pt);
      this.startMarker.renderOrder = 999;
      this.group.add(this.startMarker);
      return { status: 'start', point: pt };
    }

    const endMarker = new THREE.Mesh(this.markerGeo, this.markerMat);
    endMarker.position.copy(pt);
    endMarker.renderOrder = 999;
    this.group.add(endMarker);

    const lineGeo = new THREE.BufferGeometry().setFromPoints([this.startPoint, pt]);
    const line = new THREE.Line(lineGeo, this.lineMat);
    line.renderOrder = 998;
    this.group.add(line);

    const dist = this.startPoint.distanceTo(pt);
    const mid = this.startPoint.clone().add(pt).multiplyScalar(0.5);
    const label = document.createElement('div');
    label.className = 'floating-label measure-label';
    const ft = dist * 3.28084;
    label.innerHTML = `${dist.toFixed(3)} m<span class="dim">${Math.round(dist * 100)} cm · ${ft.toFixed(2)} ft</span>`;
    this.labelsLayer.appendChild(label);

    this.entries.push({
      start: this.startMarker,
      end: endMarker,
      line,
      mid,
      label,
      dist,
    });
    this.startPoint = null;
    this.startMarker = null;
    return { status: 'done', dist };
  }

  clear() {
    for (const e of this.entries) {
      this.group.remove(e.start, e.end, e.line);
      e.line.geometry.dispose();
      e.label.remove();
    }
    this.entries = [];
    if (this.startMarker) {
      this.group.remove(this.startMarker);
      this.startMarker = null;
      this.startPoint = null;
    }
  }

  updateLabels() {
    if (!this.entries.length) return;
    const w = window.innerWidth;
    const h = window.innerHeight;
    for (const e of this.entries) {
      this._projVec.copy(e.mid).project(this.camera);
      if (this._projVec.z > 1 || this._projVec.z < -1) {
        e.label.style.display = 'none';
      } else {
        e.label.style.display = 'block';
        e.label.style.left = `${(this._projVec.x * 0.5 + 0.5) * w}px`;
        e.label.style.top = `${(-this._projVec.y * 0.5 + 0.5) * h}px`;
      }
    }
  }

  dispose() {
    this.clear();
    this.markerGeo.dispose();
    this.markerMat.dispose();
    this.lineMat.dispose();
  }
}
