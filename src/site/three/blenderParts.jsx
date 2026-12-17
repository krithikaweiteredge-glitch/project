// The component models built in Blender (blender/models.py -> public/models/components/*.glb).
// Each file tags what the site drives (glTF extras): `sub` (a monitored sub-part, tinted by its health), and the
// moving pieces: `spin`, `osc`, `swing` (a hinged arm), `wobble`, `flicker`, `spark`, `blink`. See blender/models.py.
import { Suspense, useLayoutEffect, useMemo } from 'react';
import { useFrame } from '@react-three/fiber';
import { useGLTF } from '@react-three/drei';
import * as THREE from 'three';
import { DRACO } from './realmodels';
import LABELS from './componentLabels.json';

export const partUrl = (file) => `./models/components/${file}.glb`;
export const partLabels = (file) => LABELS[file] || [];

function Part({ file, c }) {
  const { scene } = useGLTF(partUrl(file), DRACO);
  const { root, subs, anim } = useMemo(() => {
    const root = scene.clone(true), subs = [], anim = [];
    root.traverse((o) => {
      const u = o.userData || {};
      if (o.isMesh) {
        let m = o.material;
        if (u.sub || u.blink) m = m.clone();
        if (m.opacity < 0.99) { m.transparent = true; m.depthWrite = false; m.side = THREE.DoubleSide; }
        if (m.userData?.glow) m.toneMapped = false;
        o.material = m;
        if (u.sub) subs.push({ m, keys: String(u.sub).split('|'), base: m.emissive.clone(), bi: m.emissiveIntensity });
        if (u.blink) anim.push({ o, k: 'blink', w: +u.blink, m, i: m.emissiveIntensity });
      }
      if (u.spin) { const [a, w] = String(u.spin).split(':'); anim.push({ o, k: 'spin', a, w: +w }); }
      if (u.osc) { const [a, amp, w, ph] = String(u.osc).split(':'); anim.push({ o, k: 'osc', a, amp: +amp, w: +w, ph: +ph, base: o.position[a] }); }
      if (u.swing) { const [a, amp, w, ph] = String(u.swing).split(':'); anim.push({ o, k: 'swing', a, amp: +amp, w: +w, ph: +ph, base: o.rotation[a] }); }
      if (u.wobble) { const [amp, w] = String(u.wobble).split(':'); anim.push({ o, k: 'wobble', amp: +amp, w: +w }); }
      if (u.flicker != null) anim.push({ o, k: 'flicker', ph: +u.flicker });
      if (u.spark != null) anim.push({ o, k: 'spark', ph: +u.spark });
    });
    return { root, subs, anim };
  }, [scene]);

  // health tint of each monitored sub-part ("a|b": the first of these the part reports)
  useLayoutEffect(() => {
    for (const s of subs) {
      const col = s.keys.map((k) => c?.(k)).find(Boolean);
      if (col) { s.m.emissive.set(col); s.m.emissiveIntensity = 0.16; }
      else { s.m.emissive.copy(s.base); s.m.emissiveIntensity = s.bi; }
    }
  });

  useFrame(({ clock }) => {
    const t = clock.elapsedTime;
    for (const a of anim) {
      const o = a.o;
      if (a.k === 'spin') o.rotation[a.a] = t * a.w;
      else if (a.k === 'osc') o.position[a.a] = a.base + a.amp * Math.cos(t * a.w + a.ph);
      else if (a.k === 'swing') o.rotation[a.a] = a.base + a.amp * Math.cos(t * a.w + a.ph);
      else if (a.k === 'wobble') o.rotation.set(a.amp * Math.sin(t * a.w), 0, a.amp * Math.cos(t * a.w));
      else if (a.k === 'flicker') o.scale.setScalar(0.7 + 0.35 * Math.abs(Math.sin(t * 13 + a.ph)));
      else if (a.k === 'spark') {
        const ang = (t * 6 + a.ph) % (Math.PI * 4);
        o.scale.setScalar(0.3 + 1.2 * Math.exp(-(((ang - 0.2) * 3) ** 2)));
      } else if (a.k === 'blink') a.m.emissiveIntensity = Math.sin(t * a.w) > 0 ? a.i : a.i * 0.15;
    }
  });
  return <primitive object={root} />;
}

/** a Blender-built component; the code-built model stands in while its file loads */
export function BlenderPart({ file, Fallback, fp = {}, c }) {
  return (
    <Suspense fallback={Fallback ? <Fallback c={c} {...fp} /> : null}>
      <Part file={file} c={c} />
    </Suspense>
  );
}

export const preloadParts = (files) => files.forEach((f) => useGLTF.preload(partUrl(f), DRACO));
