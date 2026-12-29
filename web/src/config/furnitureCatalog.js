import * as THREE from 'three';

function box(w, h, d, color, roughness = 0.65, metalness = 0.05) {
  const mesh = new THREE.Mesh(
    new THREE.BoxGeometry(w, h, d),
    new THREE.MeshStandardMaterial({ color, roughness, metalness })
  );
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

function cyl(rTop, rBot, h, color, roughness = 0.4, metalness = 0.2, seg = 20) {
  const mesh = new THREE.Mesh(
    new THREE.CylinderGeometry(rTop, rBot, h, seg),
    new THREE.MeshStandardMaterial({ color, roughness, metalness })
  );
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

export const FURNITURE_CATALOG = [
  {
    id: 'sofa_3',
    name: '3-Seater Sofa',
    dims: '2.20 × 0.90 × 0.80 m',
    size: [2.2, 0.8, 0.9],
    build() {
      const g = new THREE.Group();
      const base = box(2.2, 0.24, 0.88, 0xb8b2a6, 0.88, 0);
      base.position.y = 0.22;
      g.add(base);
      const back = box(2.2, 0.48, 0.2, 0xb8b2a6, 0.88, 0);
      back.position.set(0, 0.56, -0.34);
      g.add(back);
      for (const sx of [-1.0, 1.0]) {
        const arm = box(0.2, 0.36, 0.88, 0xaba497, 0.88, 0);
        arm.position.set(sx, 0.46, 0);
        g.add(arm);
      }
      for (let i = -1; i <= 1; i++) {
        const c = box(0.58, 0.14, 0.62, 0xcac4b8, 0.9, 0);
        c.position.set(i * 0.6, 0.40, 0.08);
        g.add(c);
        const bc = box(0.58, 0.34, 0.14, 0xd4cec3, 0.9, 0);
        bc.position.set(i * 0.6, 0.61, -0.2);
        bc.rotation.x = -0.14;
        g.add(bc);
      }
      for (const lx of [-0.96, 0.96]) {
        for (const lz of [-0.34, 0.34]) {
          const leg = cyl(0.025, 0.02, 0.12, 0x3b3127, 0.5, 0.1);
          leg.position.set(lx, 0.06, lz);
          g.add(leg);
        }
      }
      return g;
    },
  },
  {
    id: 'coffee_table',
    name: 'Coffee Table',
    dims: '1.10 × 0.60 × 0.42 m',
    size: [1.1, 0.42, 0.6],
    build() {
      const g = new THREE.Group();
      const top = box(1.1, 0.04, 0.6, 0x8d7253, 0.42, 0.02);
      top.position.y = 0.4;
      g.add(top);
      const shelf = box(0.92, 0.025, 0.42, 0x7b6246, 0.45, 0.02);
      shelf.position.y = 0.16;
      g.add(shelf);
      for (const lx of [-0.46, 0.46]) {
        for (const lz of [-0.22, 0.22]) {
          const leg = box(0.04, 0.38, 0.04, 0x2f3337, 0.38, 0.6);
          leg.position.set(lx, 0.19, lz);
          g.add(leg);
        }
      }
      return g;
    },
  },
  {
    id: 'tv_console',
    name: 'TV Console',
    dims: '1.80 × 0.42 × 0.48 m',
    size: [1.8, 0.48, 0.42],
    build() {
      const g = new THREE.Group();
      const body = box(1.8, 0.34, 0.42, 0x6f5a46, 0.4, 0.04);
      body.position.y = 0.31;
      g.add(body);
      const top = box(1.82, 0.025, 0.43, 0x2d3135, 0.35, 0.2);
      top.position.y = 0.49;
      g.add(top);
      for (const lx of [-0.8, 0.8]) {
        for (const lz of [-0.15, 0.15]) {
          const leg = cyl(0.018, 0.014, 0.14, 0x2b2e31, 0.35, 0.7);
          leg.position.set(lx, 0.07, lz);
          g.add(leg);
        }
      }
      // Sleek TV screen resting on console
      const screen = box(1.22, 0.69, 0.03, 0x16191d, 0.15, 0.4);
      screen.position.set(0, 0.92, -0.05);
      g.add(screen);
      const stand = box(0.42, 0.02, 0.18, 0x2c3035, 0.3, 0.8);
      stand.position.set(0, 0.51, -0.05);
      g.add(stand);
      return g;
    },
  },
  {
    id: 'dining_set',
    name: 'Dining Set (4)',
    dims: '1.40 × 0.85 × 0.75 m',
    size: [1.4, 0.75, 1.35],
    build() {
      const g = new THREE.Group();
      const top = box(1.4, 0.04, 0.85, 0x9b7e5e, 0.38, 0.02);
      top.position.y = 0.73;
      g.add(top);
      for (const lx of [-0.6, 0.6]) {
        for (const lz of [-0.34, 0.34]) {
          const leg = box(0.05, 0.71, 0.05, 0x7b6145, 0.42, 0.02);
          leg.position.set(lx, 0.355, lz);
          g.add(leg);
        }
      }
      const chairPos = [
        [-0.36, -0.58, 0],
        [0.36, -0.58, 0],
        [-0.36, 0.58, Math.PI],
        [0.36, 0.58, Math.PI],
      ];
      for (const [cx, cz, rot] of chairPos) {
        const ch = new THREE.Group();
        const seat = box(0.44, 0.04, 0.42, 0xcac4b8, 0.8, 0);
        seat.position.y = 0.45;
        ch.add(seat);
        const back = box(0.44, 0.42, 0.04, 0x866b4e, 0.44, 0);
        back.position.set(0, 0.66, -0.19);
        ch.add(back);
        for (const lx of [-0.18, 0.18]) {
          for (const lz of [-0.17, 0.17]) {
            const l = box(0.03, 0.44, 0.03, 0x6c553e, 0.45, 0);
            l.position.set(lx, 0.22, lz);
            ch.add(l);
          }
        }
        ch.position.set(cx, 0, cz);
        ch.rotation.y = rot;
        g.add(ch);
      }
      return g;
    },
  },
  {
    id: 'queen_bed',
    name: 'Queen Bed',
    dims: '1.60 × 2.10 × 0.95 m',
    size: [1.6, 0.95, 2.1],
    build() {
      const g = new THREE.Group();
      const frame = box(1.62, 0.24, 2.08, 0x7b6a58, 0.55, 0);
      frame.position.y = 0.18;
      g.add(frame);
      const head = box(1.66, 0.95, 0.09, 0x6d6358, 0.78, 0);
      head.position.set(0, 0.475, -1.01);
      g.add(head);
      const mattress = box(1.52, 0.24, 1.98, 0xf1efe9, 0.88, 0);
      mattress.position.set(0, 0.42, 0.02);
      g.add(mattress);
      const duvet = box(1.54, 0.09, 1.25, 0xc3cbd0, 0.92, 0);
      duvet.position.set(0, 0.55, 0.38);
      g.add(duvet);
      for (const px of [-0.38, 0.38]) {
        const pillow = box(0.58, 0.12, 0.36, 0xfaf9f6, 0.92, 0);
        pillow.position.set(px, 0.58, -0.7);
        g.add(pillow);
      }
      return g;
    },
  },
  {
    id: 'wardrobe',
    name: 'Wardrobe',
    dims: '1.50 × 0.60 × 2.20 m',
    size: [1.5, 2.2, 0.6],
    build() {
      const g = new THREE.Group();
      const body = box(1.5, 2.12, 0.58, 0xebe9e3, 0.45, 0.02);
      body.position.y = 1.1;
      g.add(body);
      const plinth = box(1.48, 0.06, 0.54, 0x56595c, 0.5, 0.1);
      plinth.position.y = 0.03;
      g.add(plinth);
      for (const sx of [-0.25, 0.25]) {
        const seam = box(0.008, 2.08, 0.01, 0xbab6ae, 0.6, 0);
        seam.position.set(sx, 1.1, 0.295);
        g.add(seam);
      }
      for (const hx of [-0.18, 0.18, 0.32]) {
        const handle = box(0.016, 0.22, 0.025, 0x3b3e42, 0.3, 0.7);
        handle.position.set(hx, 1.1, 0.305);
        g.add(handle);
      }
      return g;
    },
  },
  {
    id: 'desk',
    name: 'Study Desk',
    dims: '1.20 × 0.60 × 0.75 m',
    size: [1.2, 0.75, 0.6],
    build() {
      const g = new THREE.Group();
      const top = box(1.2, 0.035, 0.6, 0xa88b6b, 0.42, 0.02);
      top.position.y = 0.73;
      g.add(top);
      for (const lx of [-0.54, 0.54]) {
        for (const lz of [-0.24, 0.24]) {
          const leg = box(0.035, 0.71, 0.035, 0x2c3035, 0.35, 0.65);
          leg.position.set(lx, 0.355, lz);
          g.add(leg);
        }
      }
      const seat = box(0.46, 0.05, 0.44, 0x4b5159, 0.75, 0);
      seat.position.set(0, 0.46, 0.42);
      g.add(seat);
      const back = box(0.46, 0.4, 0.045, 0x4b5159, 0.75, 0);
      back.position.set(0, 0.68, 0.62);
      g.add(back);
      const stem = cyl(0.025, 0.025, 0.42, 0x2b2f33, 0.3, 0.8);
      stem.position.set(0, 0.24, 0.42);
      g.add(stem);
      const foot = cyl(0.24, 0.24, 0.03, 0x2b2f33, 0.3, 0.8);
      foot.position.set(0, 0.02, 0.42);
      g.add(foot);
      return g;
    },
  },
  {
    id: 'fridge',
    name: 'Refrigerator',
    dims: '0.70 × 0.70 × 1.78 m',
    size: [0.7, 1.78, 0.7],
    build() {
      const g = new THREE.Group();
      const body = box(0.7, 1.78, 0.68, 0xbec3c7, 0.28, 0.68);
      body.position.y = 0.89;
      g.add(body);
      const split = box(0.71, 0.012, 0.015, 0x3b3f44, 0.4, 0.5);
      split.position.set(0, 1.18, 0.342);
      g.add(split);
      for (const hy of [1.4, 0.96]) {
        const h = box(0.022, 0.26, 0.04, 0x5c6166, 0.25, 0.85);
        h.position.set(-0.28, hy, 0.36);
        g.add(h);
      }
      return g;
    },
  },
  {
    id: 'washer',
    name: 'Washing Machine',
    dims: '0.60 × 0.60 × 0.85 m',
    size: [0.6, 0.85, 0.6],
    build() {
      const g = new THREE.Group();
      const body = box(0.6, 0.85, 0.58, 0xeeefe9, 0.26, 0.12);
      body.position.y = 0.425;
      g.add(body);
      const drumRing = cyl(0.21, 0.21, 0.03, 0x555b62, 0.3, 0.75, 28);
      drumRing.rotation.x = Math.PI / 2;
      drumRing.position.set(0, 0.44, 0.292);
      g.add(drumRing);
      const drumGlass = cyl(0.165, 0.165, 0.035, 0x202730, 0.1, 0.3, 28);
      drumGlass.rotation.x = Math.PI / 2;
      drumGlass.position.set(0, 0.44, 0.294);
      g.add(drumGlass);
      const panel = box(0.56, 0.12, 0.015, 0x3b4046, 0.35, 0.2);
      panel.position.set(0, 0.75, 0.292);
      g.add(panel);
      return g;
    },
  },
];
