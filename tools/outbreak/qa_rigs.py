"""Quality gate for animated chest rigs: the rule is no z-fighting and no clipping, checked on every chest before it is shown or packed.

    python qa_rigs.py [out_dir]          (Blockbench must be running with its MCP plugin on localhost:3000)

1. Builds every rig with rigkit.write(), which refuses to export any z-fighting (overlapping same-facing coplanar faces, across parts
   and between equally-rotated boxes), out-of-range or inverted box.
2. Loads each rig in Blockbench and plays every animation at 60 fps; every third frame, any vertex of a moving part inside a cube of
   the base (treasure excepted) is a clipping failure.
Exits non-zero on any failure.
"""
import json, os, sys
import rigkit as rk
import bbmcp

HERE = os.path.dirname(os.path.abspath(__file__))


def designs():
    import water_loot, water_timer, water_strongbox, water_outbreak
    out = [water_loot.WaterLoot(r) for r in water_loot.RARITIES]
    out += [water_timer.WaterTimer(), water_strongbox.WaterStrongbox()]
    out += [water_outbreak.WaterOutbreak(r) for r in water_outbreak.RARITIES]
    return out


CLIP_JS = r'''(() => {
  const out = {};
  Modes.options.animate.select();
  const base = Group.all.find(g => g.name == 'base');
  const inBase = c => { let p = c.parent; while (p && p !== 'root') { if (p === base) return true; p = p.parent; } return false; };
  const verts = c => { c.mesh.updateMatrixWorld(true); const a = c.mesh.geometry.attributes.position, v = new THREE.Vector3(), r = [];
    for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i).applyMatrix4(c.mesh.matrixWorld); r.push([v.x, v.y, v.z]); } return r; };
  const boxOf = c => { const vs = verts(c); const mn = [1e9,1e9,1e9], mx = [-1e9,-1e9,-1e9];
    vs.forEach(p => { for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], p[k]); mx[k] = Math.max(mx[k], p[k]); } }); return [mn, mx]; };
  const statics = Cube.all.filter(c => inBase(c) && !c.name.startsWith('treasure') && !c.rotation.some(r => r));
  const movers = Cube.all.filter(c => !inBase(c));
  for (const a of Animation.all) {
    a.select(); const N = Math.round(a.length * 60); const clip = {};
    for (let i = 0; i <= N; i += 3) {
      Timeline.setTime(i / 60); Animator.preview();
      const body = statics.map(c => [c.name, boxOf(c)]);
      for (const c of movers) for (const p of verts(c))
        for (const [n, [mn, mx]] of body) if (p[0] > mn[0] + .06 && p[0] < mx[0] - .06 && p[1] > mn[1] + .06 && p[1] < mx[1] - .06 && p[2] > mn[2] + .06 && p[2] < mx[2] - .06) {
          const k = c.name + ' in ' + n; clip[k] = clip[k] || +(i / 60).toFixed(2); break; }
    }
    out[a.name] = clip;
  }
  Modes.options.edit.select();
  return JSON.stringify(out);
})()'''


def clip_check(path):
    path = path.replace('\\', '/')
    load = ('(() => { const fs=require("fs"); const p="%s"; const d=JSON.parse(fs.readFileSync(p,"utf8")); '
            'while (ModelProject.all.length) { ModelProject.all[0].close(true); } Codecs.project.load(d,{path:p}); return 1; })()' % path)
    bbmcp.call('risky_eval', {'code': load})
    r = bbmcp.call('risky_eval', {'code': CLIP_JS})['result']['content'][0]['text']
    return json.loads(json.loads(r) if r.startswith('"') else r)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'water')
    failed = 0
    for d in designs():
        try:
            boxes, _ = rk.write(d, out)
        except ValueError as e:
            print('FAIL %-26s export refused: %s' % (d.name, e)); failed += 1; continue
        clips = clip_check(os.path.join(out, d.name + '.bbmodel'))
        bad = {a: c for a, c in clips.items() if c}
        if bad:
            failed += 1
            for a, c in bad.items(): print('FAIL %-26s %s: %s' % (d.name, a, ', '.join('%s @%ss' % kv for kv in list(c.items())[:4])))
        else:
            print('ok   %-26s %4d cubes, %d animations, no z-fighting, no clipping' % (d.name, len(boxes), len(clips)))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
