import * as THREE from 'three';

function norm(s) {
  return (s || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
}

export class DoorController {
  constructor(scene, root, doorsMeta) {
    this.scene = scene;
    this.doors = [];
    this.doorMeshToRecord = new Map();

    const meshMap = new Map();
    root.traverse((obj) => {
      if (obj.isMesh) {
        meshMap.set(norm(obj.name), obj);
      }
    });

    for (const dm of doorsMeta) {
      const pivot = new THREE.Group();
      pivot.name = `DoorPivot_${dm.name}`;
      pivot.position.set(dm.hinge[0], dm.hinge[1], dm.hinge[2]);
      scene.add(pivot);

      const attached = [];
      for (const pname of dm.parts) {
        const found = meshMap.get(norm(pname));
        if (found) {
          pivot.attach(found);
          attached.push(found);
        }
      }

      const closedOffset = dm.closed_yaw_rad - dm.initial_yaw_rad;
      const openOffset = dm.open_yaw_rad - dm.initial_yaw_rad;
      const initialOpen = Math.abs(dm.initial_open_deg) > 10;

      const rec = {
        name: dm.name,
        pivot,
        hingePos: new THREE.Vector3(dm.hinge[0], dm.hinge[1], dm.hinge[2]),
        closedOffset,
        openOffset,
        initialOpen,
        isOpen: initialOpen,
        currentOffset: 0,
        targetOffset: 0,
        meshes: attached,
      };
      this.doors.push(rec);
      for (const m of attached) {
        this.doorMeshToRecord.set(m.uuid, rec);
      }
    }
  }

  toggleDoor(rec) {
    if (!rec) return;
    rec.isOpen = !rec.isOpen;
    rec.targetOffset = rec.isOpen ? rec.openOffset : rec.closedOffset;
  }

  setAllDoors(open) {
    for (const rec of this.doors) {
      rec.isOpen = open;
      rec.targetOffset = open ? rec.openOffset : rec.closedOffset;
    }
  }

  resetDoors() {
    for (const rec of this.doors) {
      rec.isOpen = rec.initialOpen;
      rec.targetOffset = 0;
    }
  }

  handleClick(raycaster) {
    const meshes = [];
    for (const d of this.doors) {
      for (const m of d.meshes) {
        if (m.visible) meshes.push(m);
      }
    }
    if (!meshes.length) return null;
    const hits = raycaster.intersectObjects(meshes, false);
    if (hits.length > 0 && hits[0].distance < 8) {
      const rec = this.doorMeshToRecord.get(hits[0].object.uuid);
      if (rec) {
        this.toggleDoor(rec);
        return rec;
      }
    }
    return null;
  }

  toggleNearest(playerPos, maxDist = 2.6) {
    let best = null;
    let bestDist = maxDist;
    for (const d of this.doors) {
      if (!d.meshes.some((m) => m.visible)) continue;
      // Use horizontal XZ distance so floor-level hinge Y doesn't penalize standing eye height
      const dist = Math.hypot(playerPos.x - d.hingePos.x, playerPos.z - d.hingePos.z);
      if (dist < bestDist) {
        bestDist = dist;
        best = d;
      }
    }
    if (best) {
      this.toggleDoor(best);
    }
    return best;
  }

  update(dt) {
    const speed = 1 - Math.exp(-8 * dt);
    for (const d of this.doors) {
      if (Math.abs(d.targetOffset - d.currentOffset) > 0.0005) {
        d.currentOffset += (d.targetOffset - d.currentOffset) * speed;
        d.pivot.rotation.y = d.currentOffset;
      }
    }
  }
}
