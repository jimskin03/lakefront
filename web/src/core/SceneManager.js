import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { LIGHTING_PRESETS } from '../config/presets.js';

export class SceneManager {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.05;
    this.renderer.localClippingEnabled = true;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color('#b9cad8');

    // Procedural PMREM environment for realistic chrome/glass/tile reflections
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    this.envRT = pmrem.fromScene(new RoomEnvironment(), 0.04);
    this.scene.environment = this.envRT.texture;
    this.scene.environmentIntensity = 0.55;
    pmrem.dispose();

    this.camera = new THREE.PerspectiveCamera(62, window.innerWidth / window.innerHeight, 0.05, 160);
    this.camera.position.set(2.4, 1.55, -1.1);

    // Subtle presentation ground far below apartment slab
    const ground = new THREE.Mesh(
      new THREE.PlaneGeometry(140, 140),
      new THREE.MeshStandardMaterial({ color: 0xd9dde2, roughness: 0.92, metalness: 0 })
    );
    ground.rotation.x = -Math.PI / 2;
    ground.position.set(4.5, -0.22, -5.4);
    ground.receiveShadow = true;
    ground.name = 'PresentationGround';
    this.ground = ground;
    this.scene.add(ground);

    // Lights
    this.hemi = new THREE.HemisphereLight(0xdde9f5, 0x8a7d6c, 1.05);
    this.scene.add(this.hemi);

    this.sun = new THREE.DirectionalLight(0xfff8ee, 1.9);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.camera.near = 1;
    this.sun.shadow.camera.far = 42;
    this.sun.shadow.camera.left = -10;
    this.sun.shadow.camera.right = 10;
    this.sun.shadow.camera.top = 10;
    this.sun.shadow.camera.bottom = -10;
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.025;
    this.sun.target.position.set(4.5, 1.0, -5.4);
    this.scene.add(this.sun);
    this.scene.add(this.sun.target);

    // Soft interior bounce fill lights (Three.js Y-up coords inside rooms)
    this.roomLights = [];
    const fills = [
      [2.4, 2.55, -8.0, 2.2, 8.5], // Living north
      [2.4, 2.55, -3.5, 2.0, 7.5], // Dining south
      [4.2, 2.55, -1.6, 2.2, 6.0], // Kitchen
      [5.5, 2.55, -8.4, 1.4, 5.5], // Bed 2
      [5.5, 2.55, -4.4, 1.4, 5.5], // Bed 3
      [8.4, 2.55, -8.2, 1.8, 6.5], // Master
      [7.5, 2.25, -4.2, 1.8, 4.5], // Bath 2
      [9.0 - 0.6, 2.25, -4.2, 1.8, 4.5], // Master Bath (x clamped inside)
    ];
    for (const [x, y, z, inten, dist] of fills) {
      const pl = new THREE.PointLight(0xfff4e2, inten, dist, 1.6);
      pl.position.set(Math.min(x, 8.5), y, z);
      this.scene.add(pl);
      this.roomLights.push({ light: pl, base: inten });
    }

    this.currentPreset = LIGHTING_PRESETS[0];
    this.sunAzimuth = this.currentPreset.sunAzimuth;
    this.sunElevation = this.currentPreset.sunElevation;
    this.exposure = this.currentPreset.exposure;

    this.applyLightingPreset(this.currentPreset.id);
    window.addEventListener('resize', this._onResize);
  }

  _onResize = () => {
    const w = window.innerWidth;
    const h = window.innerHeight;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
  };

  _updateSunPosition() {
    const elev = THREE.MathUtils.degToRad(this.sunElevation);
    const azim = THREE.MathUtils.degToRad(this.sunAzimuth);
    const r = 18;
    const tx = 4.5;
    const ty = 1.0;
    const tz = -5.4;
    this.sun.position.set(
      tx + r * Math.cos(elev) * Math.sin(azim),
      ty + r * Math.sin(elev),
      tz - r * Math.cos(elev) * Math.cos(azim)
    );
    this.sun.target.position.set(tx, ty, tz);
  }

  applyLightingPreset(id) {
    const p = LIGHTING_PRESETS.find((x) => x.id === id) || LIGHTING_PRESETS[0];
    this.currentPreset = p;
    this.scene.background = new THREE.Color(p.bg);
    this.hemi.color.setHex(p.skyColor);
    this.hemi.groundColor.setHex(p.groundColor);
    this.hemi.intensity = p.hemiIntensity;
    this.sun.color.setHex(p.sunColor);
    this.sun.intensity = p.sunIntensity;
    this.sunElevation = p.sunElevation;
    this.sunAzimuth = p.sunAzimuth;
    this.exposure = p.exposure;
    this.renderer.toneMappingExposure = this.exposure;
    for (const rl of this.roomLights) {
      rl.light.intensity = rl.base * p.fillIntensity;
    }
    this.scene.environmentIntensity = p.id === 'evening' ? 0.22 : 0.55;
    this._updateSunPosition();
    return p;
  }

  setSunAzimuth(deg) {
    this.sunAzimuth = deg;
    this._updateSunPosition();
  }

  setExposure(val) {
    this.exposure = val;
    this.renderer.toneMappingExposure = val;
  }

  render() {
    this.renderer.render(this.scene, this.camera);
  }

  dispose() {
    window.removeEventListener('resize', this._onResize);
    this.envRT.dispose();
    this.renderer.dispose();
  }
}
