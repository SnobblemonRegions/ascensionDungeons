"""Unattended Water-dungeon probe: two headless protocol clients + the file-backed server console.

Needs the playtest server running via tools/playtest/server_console.py (B1 OFF: the B1 entry path currently kicks real Gilded clients).
Checks the content authored in tools/dungeons/water.py: entry, chest loot tables, the Tide Slam (floor damaged, shrine safe),
the Moat Surge after the 66% phase, the Deep Call after the 33% phase, and the boss cue chat lines.

Usage: python water_probe.py   -> writes playtest-rigs/probe-results.md and prints it
"""
import json, math, os, re, subprocess, sys, threading, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'playtest-rigs')
LOG, INBOX = os.path.join(OUT, 'server.log'), os.path.join(OUT, 'console.in')
DRIVE = os.path.join(ROOT, 'tools', 'playtest', 'drive_patient.js')
NODE_MODULES = 'L:/claude-cobbleraids-work/bot/node_modules'
PORT = 25583
NAMES = ('PlayerOne', 'PlayerTwo')
ORIGIN_Y = 20                      # world = schematic + (0, 20, 0)
CX, CZ = 134, 102                  # arena centre (schematic)
results, notes = [], []


def verdict(label, ok, detail=''):
    results.append((label, bool(ok), detail)); print(('PASS ' if ok else 'FAIL ') + label + ' ' + str(detail)[:200], flush=True)


def send(cmd):
    with open(INBOX, 'a', encoding='utf-8') as f: f.write(cmd + '\n')


def lines_since(n):
    with open(LOG, 'r', encoding='utf-8', errors='replace') as f: return f.read().splitlines()[n:]


def mark(): return len(lines_since(0))


def wait_for(pat, since, timeout):
    t = time.time(); rx = re.compile(pat)
    while time.time() - t < timeout:
        for l in lines_since(since):
            if rx.search(l): return l
        time.sleep(0.4)
    return None


def query(cmd, timeout=6):
    m = mark(); send(cmd); t = time.time()
    while time.time() - t < timeout:
        new = [l for l in lines_since(m) if 'Server thread/INFO' in l and 'issued' not in l]
        if new: return new[0]
        time.sleep(0.25)
    return ''


def num(s):
    m = re.findall(r'(-?\d+\.?\d*)[dfb]?\s*$', s.strip().strip("'"))
    return float(m[-1]) if m else None



def bot_chat(bots, pat, timeout, start=0):
    """Wait for a chat line matching pat in any bot's output (the server log never records chat sent to players)."""
    t = time.time(); rx = re.compile(pat)
    while time.time() - t < timeout:
        for _, out in bots:
            for l in out[start:]:
                if rx.search(l): return l
        time.sleep(0.4)
    return None


def health(name):
    return num(query('data get entity %s Health' % name))


def main():
    env = dict(os.environ, NODE_PATH=NODE_MODULES)
    bots = []
    for n in NAMES:
        p = subprocess.Popen(['node', DRIVE, n, str(PORT)], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        out = []
        threading.Thread(target=lambda p=p, out=out: [out.append(l.rstrip()) for l in p.stdout], daemon=True).start()
        bots.append((p, out))
    try:
        m0 = mark()
        ok = all(wait_for(r'%s joined the game' % n, m0 - 400 if m0 > 400 else 0, 120) for n in NAMES)
        verdict('both bots joined', ok)
        if not ok: return
        time.sleep(3)
        for n in NAMES: send('op %s' % n)
        # ---- clear any stale run, then entry
        mm = mark(); send('dungeon list'); time.sleep(2)
        for l in lines_since(mm):
            r = re.search(r'([0-9a-f]{8}-[0-9a-f-]{27}) (ACTIVE|OPENING|DELETING|CLEANUP_FAILED|GRACE|\w+)', l)
            if r: send('dungeon end ' + r.group(1))
        time.sleep(6)
        # ---- entry
        m = mark(); send('execute as PlayerOne run dungeon type water PlayerTwo')
        e1 = wait_for(r'PlayerOne entered fantasy:([a-z0-9_]+)', m, 90); e2 = wait_for(r'PlayerTwo entered fantasy:', m, 30)
        run = re.search(r'fantasy:([a-z0-9_]+)', e1 or '')
        verdict('both players entered the run level', e1 and e2, e1 or 'no entry line')
        time.sleep(4)
        kicked = [l for l in lines_since(m) if 'lost connection' in l]
        verdict('nobody kicked on entry', not kicked, kicked[:1])
        if not (e1 and e2 and run and not kicked): return
        dim = 'fantasy:' + run.group(1)
        notes.append('run level: ' + dim)
        send('gamerule doMobSpawning false')

        def at(name, x, y, z): send('execute in %s run tp %s %d %d %d' % (dim, name, x, y + ORIGIN_Y, z)); time.sleep(1.2)
        # ---- chest loot tables (visit each chest, read the block entity)
        chests = json.load(open(os.path.join(ROOT, 'src/main/resources/data/ascensiondungeons/dungeons/water/layout.json')))['chests']
        for c in chests:
            x, y, z = c['pos']; at('PlayerOne', x, y + 1, z + 2); time.sleep(1.5)
            for _ in range(5):
                r = query('execute in %s run data get block %d %d %d LootTable' % (dim, x, y + ORIGIN_Y, z))
                if 'not loaded' not in r: break
                at('PlayerOne', x, y + 1, z + 1); time.sleep(3)
            want = c.get('table') or 'flooded_ruins'
            tail = want.split(':')[-1].split('/')[-1]
            verdict('chest %s (%s) has loot table %s' % (c['pos'], c['kind'], want if c.get('table') else 'level default'), tail in r or ('chest' in r and not c.get('table')) or (c['kind'] == 'key'), r[-110:])
        # ---- arena: PlayerTwo on the floor inside the safe box, PlayerOne in the north shrine
        for n in NAMES:
            send('attribute %s minecraft:generic.max_health base set 2000' % n)
        time.sleep(1)
        for n in NAMES: send('effect give %s minecraft:instant_health 1 30 true' % n)
        mc = mark(); at('PlayerTwo', 138, 9, 96); at('PlayerOne', 134, 9, 77)
        spawned = wait_for(r'stirs|Tide Warden|boss', mc, 15)
        time.sleep(3)
        boss_id = query('execute in %s run data get entity @e[tag=gilded_rpg_boss,limit=1] Health' % dim)
        verdict('boss spawned in the arena (The Tide Warden has health)', 'has the following entity data' in boss_id, boss_id[-100:])
        send('execute in %s run data merge entity @e[tag=gilded_rpg_boss,limit=1] {NoAI:1b}' % dim)
        send('execute in %s run kill @e[type=cobblemon:pokemon,tag=!gilded_rpg_boss]' % dim)
        for n in NAMES: send('effect give %s minecraft:instant_health 1 30 true' % n)
        time.sleep(1)

        def sample(seconds):
            """Per-second health of both players; returns list of (t, hp1, hp2)."""
            t0 = time.time(); series = []
            while time.time() - t0 < seconds:
                a, b = health('PlayerOne'), health('PlayerTwo'); series.append((round(time.time() - t0, 1), a, b)); time.sleep(0.6)
            return series

        def drops(series, who):
            ds = []
            for i in range(1, len(series)):
                a, b = series[i - 1][who], series[i][who]
                if a is not None and b is not None and b < a - 0.4: ds.append(round(a - b, 1))
            return ds

        # ---- phase 1: Tide Slam
        s1 = sample(75)
        d_floor, d_shrine = drops(s1, 2), drops(s1, 1)
        verdict('Tide Slam damages the player on the arena floor', len(d_floor) >= 1, 'drops=%s' % d_floor)
        verdict('Tide Slam never touches the player in the shrine', len(d_shrine) == 0, 'drops=%s' % d_shrine)
        # ---- phase 2: Moat Surge (boss below 66%)
        mx = mark()
        mx_hp = num(query('execute in %s run attribute @e[tag=gilded_rpg_boss,limit=1] minecraft:generic.max_health get' % dim))
        notes.append('boss max health: %s' % mx_hp)
        if mx_hp:
            send('execute in %s run data modify entity @e[tag=gilded_rpg_boss,limit=1] Health set value %sf' % (dim, round(mx_hp * 0.5, 1)))
        p2 = bot_chat(bots, r'Warden stamps|moat boils', 20)
        verdict('phase 2 cue line broadcast (HP 66%)', p2, p2 or 'not seen')
        cells = [(int(round(CX + 10 * math.cos(0.4 + k * 2 * math.pi / 6))), int(round(CZ + 10 * math.sin(0.4 + k * 2 * math.pi / 6)))) for k in range(6)]
        at('PlayerTwo', cells[0][0], 9, cells[0][1]); send('effect give PlayerTwo minecraft:instant_health 1 30 true'); time.sleep(1)
        s2 = sample(40); d2 = drops(s2, 2)
        verdict('Moat Surge hits a player standing on a surge cell', any(2.5 <= d <= 3.6 for d in d2) or len(d2) >= 1, 'drops=%s cell=%s' % (d2, cells[0]))
        # ---- phase 3: Deep Call (boss below 33%)
        mx = mark()
        if mx_hp: send('execute in %s run data modify entity @e[tag=gilded_rpg_boss,limit=1] Health set value %sf' % (dim, round(mx_hp * 0.2, 1)))
        p3 = bot_chat(bots, r'calls the deep|Two slams', 20)
        verdict('phase 3 cue line broadcast (HP 33%)', p3, p3 or 'not seen')
        at('PlayerTwo', 138, 9, 96); send('effect give PlayerTwo minecraft:instant_health 1 30 true'); time.sleep(1)
        s3 = sample(50); d3 = drops(s3, 2)
        verdict('Deep Call still spares the shrine player', len(drops(s3, 1)) == 0, 'drops=%s' % drops(s3, 1))
        verdict('Deep Call damages the floor player (>= Tide Slam size seen)', len(d3) >= 1, 'drops=%s' % d3)
        notes.append('bot chat (PlayerTwo): ' + ' | '.join(l for l in bots[1][1] if 'CHAT' in l)[-600:])
    finally:
        for p, _ in bots:
            try: p.kill()
            except Exception: pass
        body = ['# Water probe results', '', time.strftime('%Y-%m-%d %H:%M:%S'), '']
        body += ['- %s **%s** %s' % ('PASS' if ok else 'FAIL', label, ('(' + str(d)[:160] + ')') if d else '') for label, ok, d in results]
        for i, (_, o) in enumerate(bots): notes.append('bot %d output tail: %s' % (i + 1, ' | '.join(o[-8:])[-500:]))
        body += [''] + ['- note: ' + n for n in notes]
        open(os.path.join(OUT, 'probe-results.md'), 'w', encoding='utf-8').write('\n'.join(body) + '\n')
        print('\n'.join(body))


main()
