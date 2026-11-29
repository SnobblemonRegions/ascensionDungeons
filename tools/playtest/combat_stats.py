"""How aggressive were the enemies? Reads playtest-rigs/server.log "Combat:" lines and prints pressure numbers.

Usage: python combat_stats.py [server.log]
Only enemy attacks on the two players are logged by the server in this format; partner attacks on enemies do not appear.
"""
import collections, os, re, sys

LOG = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'playtest-rigs', 'server.log')
rx = re.compile(r'\[(\d\d):(\d\d):(\d\d)\].*Combat: (\w+) used (\w+) on (\w+) for ([\d.]+) .*-> (true|false)')
ev = []
for line in open(LOG, encoding='utf-8', errors='replace'):
    m = rx.search(line)
    if m:
        h, mi, s, att, mv, tgt, dmg, ok = m.groups()
        ev.append((int(h) * 3600 + int(mi) * 60 + int(s), att, mv, tgt, float(dmg), ok == 'true'))
if not ev:
    sys.exit('no Combat lines found in ' + LOG)
dur = max(1, ev[-1][0] - ev[0][0])
sec = collections.Counter(e[0] for e in ev)
by_species = collections.Counter(e[1] for e in ev)
print('enemy attacks: %d in %ds (%.2f/s), %d landed' % (len(ev), dur, len(ev) / dur, sum(e[5] for e in ev)))
print('peak attacks in one second: %d; seconds with >=3 attacks: %d of %d active seconds' % (max(sec.values()), sum(1 for v in sec.values() if v >= 3), len(sec)))
print('busiest species:', by_species.most_common(6))
dm = sorted(e[4] for e in ev)
print('damage per hit: median %.1f, max %.1f' % (dm[len(dm) // 2], dm[-1]))
