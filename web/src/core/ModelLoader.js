import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

export class ModelLoader {
  constructor(scene) {
    this.scene = scene;
    this.root = null;
    this.metadata = null;
    this.collections = new Map();
    this.meshes = [];
    this.floorMeshes = [];
  }

  async load(onProgress) {
    const base = import.meta.env.BASE_URL || './';
    const metaRes = await fetch(`${base}data/metadata.json`);
    if (!metaRes.ok) throw new Error(`Failed to load metadata.json (${metaRes.status})`);
    this.metadata = await metaRes.json();

    const loader = new GLTFLoader();
    const gltf = await new Promise((resolve, reject) => {
      loader.load(
        `${base}models/lakefront.glb`,
        resolve,
        (evt) => {
          if (onProgress && evt.total) {
            onProgress(Math.min(1, evt.loaded / evt.total));
          }
        },
        reject
      );
    });

    this.root = gltf.scene;
    this.root.name = 'LakefrontApartment';
    this.scene.add(this.root);

    this.root.traverse((obj) => {
      if (!obj.isMesh) return;
      const colName =
        obj.userData?.lakefront_collection ||
        obj.parent?.userData?.lakefront_collection ||
        this._inferCollection(obj.name);

      if (!this.collections.has(colName)) {
        this.collections.set(colName, []);
      }
      this.collections.get(colName).push(obj);
      obj.userData.resolvedCollection = colName;

      // Enable crisp shadows while keeping glass non-shadow-blocking
      const matName = (obj.material?.name || '').toLowerCase();
      const isGlass = matName.includes('glass');
      obj.castShadow = !isGlass && colName !== 'Floors';
      obj.receiveShadow = !isGlass;
      if (colName === 'Floors') {
        this.floorMeshes.push(obj);
      }
      this.meshes.push(obj);
    });

    return { root: this.root, metadata: this.metadata, collections: this.collections };
  }

  _inferCollection(name) {
    const n = (name || '').toLowerCase();
    if (n.includes('ceiling')) return 'Ceilings';
    if (n.includes('skirting')) return 'Skirting';
    if (n.includes('kitchen') || n.includes('sink')) return 'Kitchen';
    if (n.includes('bath_2') || n.includes('bath2')) return 'Bath 2';
    if (n.includes('master_bath') || n.includes('masterbath')) return 'Master Bath';
    if (n.includes('door') || n.includes('leaf') || n.includes('jamb') || n.includes('threshold')) return 'Doors';
    if (n.includes('window') || n.includes('louvre') || n.includes('glazing')) return 'Windows';
    if (n.includes('floor') || n.includes('slab') || n.includes('oak') || n.includes('porcelain') || n.includes('substrate') || n.includes('landing') || n.includes('ledge')) return 'Floors';
    if (n.includes('socket') || n.includes('switch') || n.includes('extinguisher') || n.includes('pipe') || n.includes('tap') || n.includes('trap') || n.includes('plate') || n.includes('board')) return 'Services';
    return 'Structure';
  }

  setCollectionVisible(name, visible) {
    const list = this.collections.get(name);
    if (!list) return;
    for (const m of list) {
      m.visible = visible;
    }
  }
}
