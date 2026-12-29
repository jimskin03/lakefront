import './styles.css';
import * as THREE from 'three';
import { SceneManager } from './core/SceneManager.js';
import { ModelLoader } from './core/ModelLoader.js';
import { MaterialManager } from './core/MaterialManager.js';
import { DoorController } from './core/DoorController.js';
import { WalkControls } from './core/WalkControls.js';
import { MeasureTool } from './core/MeasureTool.js';
import { FurnitureManager } from './core/FurnitureManager.js';
import { buildRoomList } from './config/rooms.js';
import { HUD } from './ui/HUD.js';

async function init() {
  const canvas = document.getElementById('scene-canvas');
  const bar = document.getElementById('loading-bar');
  const status = document.getElementById('loading-text');
  const overlay = document.getElementById('loading-overlay');
  const labelsLayer = document.getElementById('labels-layer');

  const sceneManager = new SceneManager(canvas);
  const modelLoader = new ModelLoader(sceneManager.scene);

  try {
    const { root, metadata } = await modelLoader.load((progress) => {
      const pct = Math.round(10 + progress * 80);
      bar.style.width = `${pct}%`;
      status.textContent = `Loading 1:1 apartment model… ${Math.round(progress * 100)}%`;
    });

    status.textContent = 'Applying procedural PBR finishes…';
    bar.style.width = '94%';

    const materialManager = new MaterialManager();
    materialManager.registerModel(root);

    const doorController = new DoorController(sceneManager.scene, root, metadata.doors);
    const walkControls = new WalkControls(sceneManager.camera, canvas, metadata);
    const measureTool = new MeasureTool(sceneManager.scene, sceneManager.camera, labelsLayer);
    const furnitureManager = new FurnitureManager(
      sceneManager.scene,
      modelLoader.floorMeshes,
      metadata.floor_top_y,
      materialManager
    );

    const rooms = buildRoomList(metadata);
    const living = rooms.find((r) => r.key === 'living') || rooms[0];
    walkControls.teleport(living.spawn, living.look);

    const hud = new HUD({
      rooms,
      metadata,
      sceneManager,
      modelLoader,
      materialManager,
      doorController,
      walkControls,
      measureTool,
      furnitureManager,
    });

    // Load saved furniture AFTER HUD binds onChange so the counter initializes accurately
    furnitureManager.loadLocal();

    // Shared raycaster for doors, measure tool, and furniture staging
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();

    function updateRay(e) {
      const rect = canvas.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, sceneManager.camera);
    }

    canvas.addEventListener('pointermove', (e) => {
      if (furnitureManager.placingCatalogId) {
        updateRay(e);
        furnitureManager.updateGhost(raycaster);
      }
    });

    canvas.addEventListener('pointerup', (e) => {
      if (e.button !== 0 || !walkControls.wasClick()) return;
      updateRay(e);

      if (measureTool.active) {
        const maxY = materialManager.cutEnabled ? materialManager.cutHeight : null;
        const res = measureTool.handleClick(raycaster, modelLoader.meshes, maxY);
        if (res?.status === 'start') {
          document.getElementById('measure-prompt').textContent = 'Click second surface to finish measurement';
        } else if (res?.status === 'done') {
          document.getElementById('measure-prompt').textContent = `Measured ${res.dist.toFixed(3)} m — click again or M to exit`;
        }
        return;
      }

      if (furnitureManager.placingCatalogId) {
        furnitureManager.handleClick(raycaster);
        return;
      }

      const doorHit = doorController.handleClick(raycaster);
      if (doorHit) return;
      furnitureManager.handleClick(raycaster);
    });

    // Global keyboard shortcuts
    window.addEventListener('keydown', (e) => {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
      if (e.code === 'KeyE') {
        doorController.toggleNearest(sceneManager.camera.position);
      } else if (e.code === 'KeyM') {
        hud.setMeasureActive(!measureTool.active);
      } else if (e.code === 'KeyR') {
        furnitureManager.rotateActive(Math.PI / 4);
      } else if (e.code === 'Backspace' || e.code === 'Delete') {
        if (furnitureManager.selected) {
          furnitureManager.deleteSelected();
        }
      } else if (e.code === 'Escape') {
        hud.cancelActiveTools();
      }
    });

    bar.style.width = '100%';
    status.textContent = 'Ready';
    setTimeout(() => overlay.classList.add('done'), 220);

    const clock = new THREE.Clock();
    function animate() {
      requestAnimationFrame(animate);
      const dt = Math.min(clock.getDelta(), 0.05);
      walkControls.update(dt);
      doorController.update(dt);
      measureTool.updateLabels();
      hud.update();
      sceneManager.render();
    }
    animate();
  } catch (err) {
    console.error(err);
    status.textContent = `Error: ${err.message}`;
  }
}

init();
