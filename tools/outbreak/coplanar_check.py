"""Lists every pair of same-facing faces that lie in one plane and overlap (z-fighting), within each part. Rotated boxes skipped."""
import sovereign as sv
B = sv.build()
AX = {'east': 0, 'west': 0, 'up': 1, 'down': 1, 'south': 2, 'north': 2}
hits = []
for i, a in enumerate(B):
    for b in B[i + 1:]:
        if a.part != b.part or a.rot or b.rot: continue
        for f, ax in AX.items():
            pos = f in ('east', 'up', 'south')
            pa = a.to[ax] if pos else a.frm[ax]; pb = b.to[ax] if pos else b.frm[ax]
            if abs(pa - pb) > 1e-6: continue
            if sv.hidden(a, f, B) or sv.hidden(b, f, B): continue
            o = [k for k in range(3) if k != ax]
            area = 1.0
            for k in o:
                lo, hi = max(a.frm[k], b.frm[k]), min(a.to[k], b.to[k]); area *= max(0.0, hi - lo)
            if area > 1e-4: hits.append((a.name, b.name, f, round(pa, 3), round(area, 3)))
for h in hits: print(h)
print(len(hits), 'z-fighting pairs')
