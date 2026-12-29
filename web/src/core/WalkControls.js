import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

function pointInPolygon2D(x, z, poly) {
  if (!poly || poly.length < 3) return true;
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0];
    const zi = poly[i][1];
    const xj = poly[j][0];
    const zj = poly[j][1];
    const intersect = zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

export class WalkControls {
  constructor(camera, domElement, metadata) {
    this.camera = camera;
    this.dom = domElement;
    this.metadata = metadata;
    this.mode = 'walk'; // 'walk' | 'dollhouse' | 'plan'

    this.eyeHeight = 1.55;
    this.radius = 0.24;
    this.yaw = 0;
    this.pitch = 0;
    this.keys = new Set();
    this.dragging = false;
    this.lastMouse = { x: 0, y: 0 };
    this.dragDist = 0;
    this.enabled = true;
    this._forwardVec = new THREE.Vector3();

    this.outline = metadata.outline_2d || [];
    this.colliders = (metadata.colliders || []).map((c) => ({
      minX: c.min[0],
      maxX: c.max[0],
      minZ: c.min[2],
      maxZ: c.max[2],
    }));

    this.orbit = new OrbitControls(camera, domElement);
    this.orbit.enableDamping = true;
    this.orbit.dampingFactor = 0.08;
    this.orbit.minDistance = 2.0;
    this.orbit.maxDistance = 32.0;
    this.orbit.maxPolarAngle = Math.PI * 0.49;
    this.orbit.target.set(4.58, 0.85, -5.46);
    this.orbit.enabled = false;

    this._bindEvents();
  }

  _bindEvents() {
    window.addEventListener('keydown', this._onKeyDown);
    window.addEventListener('keyup', this._onKeyUp);
    window.addEventListener('blur', this._onBlur);
    this.dom.addEventListener('pointerdown', this._onPointerDown);
    window.addEventListener('pointermove', this._onPointerMove);
    window.addEventListener('pointerup', this._onPointerUp);
  }

  _onKeyDown = (e) => {
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
    this.keys.add(e.code);
  };

  _onKeyUp = (e) => {
    this.keys.delete(e.code);
  };

  _onBlur = () => {
    this.keys.clear();
    this.dragging = false;
  };

  _onPointerDown = (e) => {
    if (e.button !== 0) return;
    this.dragging = true;
    this.dragDist = 0;
    this.lastMouse = { x: e.clientX, y: e.clientY };
  };

  _onPointerMove = (e) => {
    if (!this.enabled) return;

    if (this.dragging) {
      const dx = e.clientX - this.lastMouse.x;
      const dy = e.clientY - this.lastMouse.y;
      this.lastMouse = { x: e.clientX, y: e.clientY };
      this.dragDist += Math.hypot(dx, dy);

      if (this.mode === 'walk') {
        this.yaw -= dx * 0.0038;
        this.pitch = THREE.MathUtils.clamp(this.pitch - dy * 0.0038, -1.35, 1.35);
        this._applyWalkRotation();
      }
      return;
    }

    if (this.mode === 'walk' && document.pointerLockElement === this.dom) {
      this.yaw -= e.movementX * 0.0022;
      this.pitch = THREE.MathUtils.clamp(this.pitch - e.movementY * 0.0022, -1.35, 1.35);
      this._applyWalkRotation();
    }
  };

  _onPointerUp = () => {
    this.dragging = false;
  };

  wasClick() {
    return this.dragDist < 6;
  }

  _applyWalkRotation() {
    this.camera.rotation.order = 'YXZ';
    this.camera.rotation.y = this.yaw;
    this.camera.rotation.x = this.pitch;
    this.camera.rotation.z = 0;
  }

  setMode(mode) {
    this.mode = mode;
    if (document.pointerLockElement === this.dom) {
      document.exitPointerLock?.();
    }
    if (mode === 'walk') {
      this.orbit.enabled = false;
      this.camera.fov = 62;
      this.camera.updateProjectionMatrix();
      this.camera.position.y = this.eyeHeight;
      this._applyWalkRotation();
    } else if (mode === 'dollhouse') {
      this.orbit.enabled = true;
      this.camera.fov = 42;
      this.camera.updateProjectionMatrix();
      this.orbit.target.set(4.58, 0.7, -5.46);
      this.camera.position.set(-5.8, 12.2, 5.2);
      this.orbit.maxPolarAngle = Math.PI * 0.48;
      this.orbit.update();
    } else if (mode === 'plan') {
      this.orbit.enabled = true;
      this.camera.fov = 38;
      this.camera.updateProjectionMatrix();
      this.orbit.target.set(4.58, 0.0, -5.46);
      this.camera.position.set(4.58, 21.5, -5.45);
      this.orbit.maxPolarAngle = Math.PI * 0.3;
      this.orbit.update();
    }
  }

  teleport(posArr, lookArr = null) {
    if (this.mode !== 'walk') {
      this.setMode('walk');
    }
    const [rx, rz] = this._resolveCollisions(posArr[0], posArr[2]);
    this.camera.position.set(rx, this.eyeHeight, rz);
    if (lookArr) {
      const dx = lookArr[0] - rx;
      const dy = lookArr[1] - this.eyeHeight;
      const dz = lookArr[2] - rz;
      const flat = Math.hypot(dx, dz) || 1;
      this.yaw = Math.atan2(-dx, -dz);
      this.pitch = THREE.MathUtils.clamp(Math.atan2(dy, flat), -1.2, 1.2);
    }
    this._applyWalkRotation();
  }

  teleport2D(x, z) {
    if (!pointInPolygon2D(x, z, this.outline)) {
      return false;
    }
    if (this.mode !== 'walk') {
      this.setMode('walk');
    }
    const [rx, rz] = this._resolveCollisions(x, z);
    this.camera.position.set(rx, this.eyeHeight, rz);
    this._applyWalkRotation();
    return true;
  }

  _resolveCollisions(x, z) {
    let rx = x;
    let rz = z;
    const r = this.radius;
    rx = THREE.MathUtils.clamp(rx, -0.5, 9.6);
    rz = THREE.MathUtils.clamp(rz, -11.4, 0.5);

    for (let iter = 0; iter < 2; iter++) {
      for (const b of this.colliders) {
        const cx = THREE.MathUtils.clamp(rx, b.minX, b.maxX);
        const cz = THREE.MathUtils.clamp(rz, b.minZ, b.maxZ);
        const dx = rx - cx;
        const dz = rz - cz;
        const distSq = dx * dx + dz * dz;
        if (distSq < r * r) {
          if (distSq > 1e-8) {
            const dist = Math.sqrt(distSq);
            const push = r - dist;
            rx += (dx / dist) * push;
            rz += (dz / dist) * push;
          } else {
            const left = Math.abs(rx - b.minX);
            const right = Math.abs(b.maxX - rx);
            const back = Math.abs(rz - b.minZ);
            const front = Math.abs(b.maxZ - rz);
            const m = Math.min(left, right, back, front);
            if (m === left) rx = b.minX - r;
            else if (m === right) rx = b.maxX + r;
            else if (m === back) rz = b.minZ - r;
            else rz = b.maxZ + r;
          }
        }
      }
    }
    return [rx, rz];
  }

  update(dt) {
    if (this.mode !== 'walk') {
      this.orbit.update();
      return;
    }
    if (!this.enabled) return;

    let fwd = 0;
    let side = 0;
    if (this.keys.has('KeyW') || this.keys.has('ArrowUp')) fwd += 1;
    if (this.keys.has('KeyS') || this.keys.has('ArrowDown')) fwd -= 1;
    if (this.keys.has('KeyD') || this.keys.has('ArrowRight')) side += 1;
    if (this.keys.has('KeyA') || this.keys.has('ArrowLeft')) side -= 1;

    if (fwd !== 0 || side !== 0) {
      const len = Math.hypot(fwd, side);
      fwd /= len;
      side /= len;
      const sprint = this.keys.has('ShiftLeft') || this.keys.has('ShiftRight');
      const speed = (sprint ? 4.4 : 2.3) * dt;
      const forwardX = -Math.sin(this.yaw);
      const forwardZ = -Math.cos(this.yaw);
      const rightX = Math.cos(this.yaw);
      const rightZ = -Math.sin(this.yaw);

      const nx = this.camera.position.x + (forwardX * fwd + rightX * side) * speed;
      const nz = this.camera.position.z + (forwardZ * fwd + rightZ * side) * speed;
      const [rx, rz] = this._resolveCollisions(nx, nz);
      this.camera.position.set(rx, this.eyeHeight, rz);
    }
  }

  getForward2D() {
    this.camera.getWorldDirection(this._forwardVec);
    return { x: this._forwardVec.x, z: this._forwardVec.z };
  }

  dispose() {
    window.removeEventListener('keydown', this._onKeyDown);
    window.removeEventListener('keyup', this._onKeyUp);
    window.removeEventListener('blur', this._onBlur);
    this.dom.removeEventListener('pointerdown', this._onPointerDown);
    window.removeEventListener('pointermove', this._onPointerMove);
    window.removeEventListener('pointerup', this._onPointerUp);
    this.orbit.dispose();
  }
}
