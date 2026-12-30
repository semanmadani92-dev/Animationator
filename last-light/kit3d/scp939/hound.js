// SCP-939, an original low-poly design: a lean, eyeless, raw-red pack hunter with a long split jaw of needle teeth.
// Procedural parts on named pivots (so the same rig can be exported to glTF and posed in Blender), animated in code.
// Faces +z. About 2.2 m nose to tail, shoulder height about 0.85 m.
import { THREE } from '../kit3d.js';

export function makeHound(seed = 9) {
  let sd = seed; const R = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
  const rough = (g, a) => { g = g.toNonIndexed(); const p = g.attributes.position, map = {};
    for (let i = 0; i < p.count; i++) { const k = [p.getX(i), p.getY(i), p.getZ(i)].map(v => Math.round(v * 1000)).join(); map[k] = map[k] || [(R() - .5) * a, (R() - .5) * a, (R() - .5) * a]; p.setXYZ(i, p.getX(i) + map[k][0], p.getY(i) + map[k][1], p.getZ(i) + map[k][2]); }
    g.computeVertexNormals(); return g; };
  const tint = (g, base, v, vein = 0) => { const n = g.attributes.position.count, c = new Float32Array(n * 3), b = new THREE.Color(base), s = new THREE.Color(0x3a0606);
    for (let f = 0; f < n; f += 3) { const k = 1 + (R() - .5) * v, col = R() < vein ? s : b; for (let j = 0; j < 3; j++) c.set([col.r * k, col.g * k, col.b * k], (f + j) * 3); }
    g.setAttribute('color', new THREE.BufferAttribute(c, 3)); return g; };
  const skin = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true });
  skin.name = 'HoundSkin';
  const mesh = (name, g, base = 0x9a1a14, v = .3, vein = .12, a = .03) => { const m = new THREE.Mesh(tint(rough(g, a), base, v, vein), skin); m.name = name; return m; };
  const mat = (name, c) => { const m = new THREE.MeshLambertMaterial({ color: c, flatShading: true }); m.name = name; return m; };
  const TOOTH = mat('HoundTooth', 0xe8dcc4), GUM = mat('HoundGum', 0x3a0808), DARK = mat('HoundRidge', 0x4a0a08);
  const grp = (name, parent, x = 0, y = 0, z = 0) => { const g = new THREE.Group(); g.name = name; g.position.set(x, y, z); parent.add(g); return g; };

  const root = new THREE.Group(); root.name = 'SCP939';
  const body = grp('body', root, 0, .78, 0);
  // ribcage-forward torso: deep chest, pinched waist (two barrels)
  const chest = mesh('chest', new THREE.CylinderGeometry(.27, .2, .95, 9, 3), 0xa31c15, .3, .15, .04); chest.rotation.x = Math.PI / 2; chest.scale.set(.85, 1, 1.15); chest.position.set(0, .02, .32); body.add(chest);
  const waist = mesh('waist', new THREE.CylinderGeometry(.19, .16, .75, 8, 2), 0x951812, .3, .15, .03); waist.rotation.x = Math.PI / 2; waist.scale.set(.85, 1, 1); waist.position.set(0, .04, -.45); body.add(waist);
  // ribs showing through the translucent skin
  for (let i = 0; i < 6; i++) for (const sx of [-1, 1]) {
    const rib = new THREE.Mesh(new THREE.TorusGeometry(.24, .014, 3, 7, Math.PI * .55), mat('HoundRib', 0xd06a5a)); rib.name = 'rib';
    rib.position.set(sx * .015, .0, .05 + i * .1); rib.rotation.set(0, Math.PI / 2, sx > 0 ? -.2 : Math.PI + .2); body.add(rib);
  }
  // dorsal ridge: a row of short dark spines
  for (let i = 0; i < 11; i++) { const sp = new THREE.Mesh(new THREE.ConeGeometry(.025, .07 + R() * .06, 4), DARK); sp.name = 'spine'; sp.position.set(0, .26 - Math.abs(i - 4) * .006, .7 - i * .14); sp.rotation.x = -.6; body.add(sp); }
  // neck and the long eyeless skull
  const neck = grp('neck', body, 0, .1, .78);
  const nm = mesh('neckm', new THREE.CylinderGeometry(.12, .19, .5, 8, 2), 0xa01b14); nm.rotation.x = Math.PI / 2 - .5; nm.position.set(0, .1, .2); neck.add(nm);
  const head = grp('head', neck, 0, .22, .42);
  const skull = mesh('skull', new THREE.CylinderGeometry(.13, .07, .62, 7, 3), 0xa81e16, .25, .1, .02); skull.rotation.x = Math.PI / 2; skull.scale.set(1.1, 1, .8); skull.position.set(0, .05, .28); head.add(skull);
  const brow = mesh('brow', new THREE.SphereGeometry(.15, 8, 6), 0x8e1711, .25, .2, .02); brow.scale.set(1, .7, 1.1); brow.position.set(0, .09, .02); head.add(brow);
  // no eyes: smooth, sunken pits where eyes would be
  for (const sx of [-1, 1]) { const pit = new THREE.Mesh(new THREE.SphereGeometry(.035, 6, 4), mat('HoundPit', 0x5a0c0a)); pit.name = 'pit'; pit.scale.set(1, .6, 1.4); pit.position.set(sx * .11, .1, .14); head.add(pit); }
  // upper teeth: two rows of needles along the skull
  for (let i = 0; i < 12; i++) for (const sx of [-1, 1]) { const tt = new THREE.Mesh(new THREE.ConeGeometry(.011, .07 + R() * .05, 4), TOOTH); tt.name = 'tooth'; tt.position.set(sx * (.07 - i * .003), -.02, .04 + i * .046); tt.rotation.x = Math.PI + .15; head.add(tt); }
  const palate = new THREE.Mesh(new THREE.BoxGeometry(.12, .015, .56), GUM); palate.name = 'palate'; palate.position.set(0, -.015, .3); head.add(palate);
  const tip = grp('tip', head, 0, .02, .62);            // the snout tip (for contact checks)
  // the jaw: long, hinged far back, opens very wide
  const jaw = grp('jaw', head, 0, -.04, -.02);
  const jm = mesh('jawm', new THREE.CylinderGeometry(.1, .05, .62, 7, 2), 0x8f1812, .3, .15, .02); jm.rotation.x = Math.PI / 2; jm.scale.set(1.05, 1, .55); jm.position.set(0, -.04, .3); jaw.add(jm);
  const tongue = new THREE.Mesh(new THREE.BoxGeometry(.09, .02, .5), GUM); tongue.name = 'tongue'; tongue.position.set(0, .0, .28); jaw.add(tongue);
  for (let i = 0; i < 12; i++) for (const sx of [-1, 1]) { const tt = new THREE.Mesh(new THREE.ConeGeometry(.01, .06 + R() * .05, 4), TOOTH); tt.name = 'tooth'; tt.position.set(sx * (.06 - i * .003), .02, .05 + i * .045); jaw.add(tt); }
  // legs: long thin forelegs, digitigrade hind legs, hooked claws
  const legs = [];
  [[-.17, .5, 1], [.17, .5, 1], [-.15, -.72, 0], [.15, -.72, 0]].forEach(([x, z, front], k) => {
    const hip = grp(`hip${k}`, body, x, -.02, z);
    const up = mesh(`thigh${k}`, new THREE.CylinderGeometry(front ? .07 : .1, .05, .44, 6), 0x9a1a14); up.position.set(0, -.2, front ? 0 : -.05); up.rotation.x = front ? 0 : .25; hip.add(up);
    const knee = grp(`knee${k}`, hip, 0, -.42, front ? 0 : -.1);
    const lo = mesh(`shin${k}`, new THREE.CylinderGeometry(.045, .03, .4, 6), 0x8a1610); lo.position.set(0, -.18, front ? .02 : .05); lo.rotation.x = front ? -.1 : -.35; knee.add(lo);
    const foot = grp(`foot${k}`, knee, 0, -.36, front ? .04 : .12);
    const pad = mesh(`pad${k}`, new THREE.BoxGeometry(.08, .03, .12), 0x701210, .2, 0, .01); pad.position.set(0, -.02, .03); foot.add(pad);
    for (let c = 0; c < 3; c++) { const cl = new THREE.Mesh(new THREE.ConeGeometry(.012, .09, 4), DARK); cl.name = 'claw'; cl.position.set((c - 1) * .03, -.03, .11); cl.rotation.x = Math.PI / 2 + .5; foot.add(cl); }
    legs.push({ hip, knee, foot, front, side: Math.sign(x) });
  });
  // whip tail
  const tail = []; let parent = body;
  for (let i = 0; i < 6; i++) { const seg = grp(`tail${i}`, parent, 0, i === 0 ? .02 : 0, i === 0 ? -.82 : -.2);
    const r = .07 * (1 - i / 7); const m = mesh(`tailm${i}`, new THREE.CylinderGeometry(r * .75, r, .22, 6), 0x951812, .3, .1, .01); m.rotation.x = Math.PI / 2; m.position.z = -.1; seg.add(m); tail.push(seg); parent = seg; }
  root.traverse(n => { if (n.isMesh) { n.castShadow = true; n.receiveShadow = true; } });
  return { root, body, neck, head, jaw, legs, tail, tip };
}

// state: { walk 0..1 (gait speed), crouch 0..1, jaw 0..1, sniff 0..1, lookYaw, lookPitch, lunge 0..1, breathe 0..1 }
export function poseHound(h, t, s) {
  const walk = s.walk || 0, cr = s.crouch || 0, ph = (s.phase ?? t * 7) ;
  const br = Math.sin(t * (2 + 3 * (s.breathe || 0))) * (.008 + .012 * (s.breathe || 0));
  h.body.position.y = .78 - .22 * cr + Math.abs(Math.sin(ph)) * .025 * walk + br;
  h.body.rotation.x = .06 * cr - .12 * (s.lunge || 0);
  h.body.rotation.z = Math.sin(ph) * .04 * walk;
  const sn = (s.sniff || 0) * Math.sin(t * 13) * .06;
  h.neck.rotation.x = .25 * cr - (s.lookPitch || 0) * .5 + sn + .12 * (s.lunge || 0);
  h.neck.rotation.y = (s.lookYaw || 0) * .55;
  h.head.rotation.x = -(s.lookPitch || 0) * .4 + sn * .5 - .1 * (s.jaw || 0);
  h.head.rotation.y = (s.lookYaw || 0) * .45;
  h.jaw.rotation.x = (s.jaw || 0) * .95 + (s.breathe || 0) * Math.max(0, Math.sin(t * 5)) * .06;
  h.legs.forEach((l, k) => {
    const off = [0, Math.PI, Math.PI * .5, Math.PI * 1.5][k];
    const sw = Math.sin(ph + off) * walk, lift = Math.max(0, Math.cos(ph + off)) * walk;
    l.hip.rotation.x = sw * (l.front ? .55 : .5) + (l.front ? -.35 : .45) * cr - (l.front ? .3 : -.2) * (s.lunge || 0);
    l.knee.rotation.x = l.front ? -lift * .5 + .7 * cr : lift * .6 - .55 * cr;
    l.foot.rotation.x = -(l.hip.rotation.x + l.knee.rotation.x) * .8;
  });
  h.tail.forEach((sg, i) => { sg.rotation.y = Math.sin(t * 2.2 - i * .7) * (.1 + .12 * walk); sg.rotation.x = (i === 0 ? -.25 : .06) + .05 * Math.sin(t * 1.7 - i); });
}
