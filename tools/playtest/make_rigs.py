"""Create a scratch Water-dungeon playtest: one offline Fabric 1.21.1 server and two offline client instances.

Everything is generated under playtest-rigs/ (gitignored scratch). Nothing in the Modrinth/Minecraft launcher profiles is modified:
the clients only READ the already-cached 1.21.1 client jar, libraries, assets and Java 21 runtime.

Usage: python make_rigs.py [--server-jar JAR] [--gilded-jar JAR] [--port 25583]
Then: playtest-rigs/start-server.cmd, playtest-rigs/start-rig-one.cmd, playtest-rigs/start-rig-two.cmd
"""
import argparse, glob, hashlib, json, os, shutil, sys, uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'playtest-rigs')
APPDATA = os.environ['APPDATA']
MC = os.path.join(APPDATA, '.minecraft')
META = os.path.join(APPDATA, 'ModrinthApp', 'meta')
TESTSERVER = os.path.join(ROOT, 'testserver')
JDK21 = glob.glob('C:/Program Files/Eclipse Adoptium/jdk-21*/bin/java.exe')
ZULU = glob.glob(os.path.join(META, 'java_versions', 'zulu21*', '**', 'java.exe'), recursive=True)
CLIENT_MODS = ('Cobblemon-fabric', 'fabric-api', 'fabric-language-kotlin', 'architectury', 'cloth-config', 'owo-lib', 'accessories-fabric',
               'midnightlib', 'lootr-fabric', 'cobblemon-cards-fabric', 'lootrmon-fabric')
NAMES = ('PlayerOne', 'PlayerTwo')


def offline_uuid(name):
    h = bytearray(hashlib.md5(('OfflinePlayer:' + name).encode()).digest())
    h[6] = (h[6] & 0x0F) | 0x30; h[8] = (h[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(h)))


def allowed(lib):
    rules = lib.get('rules')
    if not rules: return True
    ok = False
    for r in rules:
        os_ = r.get('os', {}).get('name')
        if os_ is None or os_ == 'windows': ok = (r['action'] == 'allow')
    return ok


def client_classpath():
    vj = json.load(open(os.path.join(MC, 'versions', '1.21.1', '1.21.1.json')))
    cp = []
    for lib in vj['libraries']:
        a = lib.get('downloads', {}).get('artifact')
        if not a or not allowed(lib): continue
        for base in (os.path.join(META, 'libraries'), os.path.join(MC, 'libraries')):
            p = os.path.join(base, a['path'])
            if os.path.exists(p): cp.append(p); break
        else:
            sys.exit('missing library ' + a['path'])
    # Cobblemon, Gilded and Lootr need Fabric Loader >= 0.17.2, so use the loader the test server already carries (the launcher cache only has 0.16.x)
    fab = [os.path.join(TESTSERVER, 'libraries', p) for p in (
        'net/fabricmc/fabric-loader/0.19.5/fabric-loader-0.19.5.jar', 'net/fabricmc/sponge-mixin/0.17.4+mixin.0.8.7/sponge-mixin-0.17.4+mixin.0.8.7.jar',
        'org/ow2/asm/asm/9.10.1/asm-9.10.1.jar', 'org/ow2/asm/asm-analysis/9.10.1/asm-analysis-9.10.1.jar', 'org/ow2/asm/asm-commons/9.10.1/asm-commons-9.10.1.jar',
        'org/ow2/asm/asm-tree/9.10.1/asm-tree-9.10.1.jar', 'org/ow2/asm/asm-util/9.10.1/asm-util-9.10.1.jar')]
    fab.append(os.path.join(TESTSERVER, 'libraries', 'net', 'fabricmc', 'intermediary', '1.21.1', 'intermediary-1.21.1.jar'))
    for p in fab:
        if not os.path.exists(p): sys.exit('missing ' + p)
    return fab + cp + [os.path.join(MC, 'versions', '1.21.1', '1.21.1.jar')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--server-jar', default=os.path.join(ROOT, 'build', 'water-vigil-verification', 'libs', 'AscensionDungeons-0.0.9-open-graveyard-gilded-receipts.jar'))
    ap.add_argument('--gilded-jar', default='L:/Codex/GildedTooltips/build/libs/GildedTooltips-0.12.0-damage-receipts-preview.jar')
    ap.add_argument('--port', type=int, default=25583)
    ap.add_argument('--clients-only', action='store_true', help='leave playtest-rigs/server untouched (e.g. while it is running)')
    a = ap.parse_args()
    for p in (a.server_jar, a.gilded_jar):
        if not os.path.exists(p): sys.exit('missing jar ' + p)
    if not JDK21: sys.exit('need a JDK 21 (java.exe) for the server and the clients')
    if a.clients_only:
        for r in glob.glob(os.path.join(OUT, 'rig-*')): shutil.rmtree(r)
        for f in glob.glob(os.path.join(OUT, 'start-rig-*.cmd')): os.remove(f)
    else:
        if os.path.exists(OUT): shutil.rmtree(OUT)
        os.makedirs(OUT)
    # ---- server
    if not a.clients_only:
        sv = os.path.join(OUT, 'server'); os.makedirs(os.path.join(sv, 'mods')); os.makedirs(os.path.join(sv, 'config'))
        shutil.copy(os.path.join(TESTSERVER, 'fabric-server-launch.jar'), sv)
        for d in ('libraries', 'versions'): shutil.copytree(os.path.join(TESTSERVER, d), os.path.join(sv, d))
        for m in os.listdir(os.path.join(TESTSERVER, 'mods')):
            if not m.startswith('AscensionDungeons'): shutil.copy(os.path.join(TESTSERVER, 'mods', m), os.path.join(sv, 'mods', m))
        shutil.copy(a.server_jar, os.path.join(sv, 'mods')); shutil.copy(a.gilded_jar, os.path.join(sv, 'mods'))
        shutil.copytree(os.path.join(TESTSERVER, 'config'), os.path.join(sv, 'config'), dirs_exist_ok=True)
        cfg = {'maxActiveRuns': 2, 'maxPartySize': 4, 'durationTicks': 36000, 'prewarmRadiusChunks': 3, 'authoredRpgB1': True}
        json.dump(cfg, open(os.path.join(sv, 'config', 'ascensiondungeons.json'), 'w'), indent=2)
        open(os.path.join(sv, 'eula.txt'), 'w').write('eula=true\n')
        open(os.path.join(sv, 'server.properties'), 'w').write(
            'server-port=%d\nonline-mode=false\nlevel-type=minecraft:flat\nspawn-monsters=false\nspawn-animals=false\nspawn-npcs=true\n'
            'view-distance=10\nsimulation-distance=8\nmax-tick-time=-1\ndifficulty=normal\nspawn-protection=0\nallow-flight=true\nmotd=Water playtest\n' % a.port)
        json.dump([{'uuid': offline_uuid(n), 'name': n, 'level': 4, 'bypassesPlayerLimit': False} for n in NAMES], open(os.path.join(sv, 'ops.json'), 'w'), indent=2)
        open(os.path.join(OUT, 'start-server.cmd'), 'w').write('@echo off\r\ncd /d "%%~dp0server"\r\n"%s" -Xmx4G -Dascensiondungeons.debug=true -jar fabric-server-launch.jar nogui\r\n' % JDK21[0].replace('/', '\\'))
    # ---- clients
    cp = client_classpath()
    for i, name in enumerate(NAMES, 1):
        gd = os.path.join(OUT, 'rig-%d' % i); os.makedirs(os.path.join(gd, 'mods'))
        for m in os.listdir(os.path.join(TESTSERVER, 'mods')):
            if m.startswith(CLIENT_MODS): shutil.copy(os.path.join(TESTSERVER, 'mods', m), os.path.join(gd, 'mods', m))
        shutil.copy(a.gilded_jar, os.path.join(gd, 'mods'))
        open(os.path.join(gd, 'options.txt'), 'w').write('onboardAccessibility:false\ntutorialStep:none\nresourcePacks:["vanilla","fabric"]\nlang:en_us\nrenderDistance:10\nmaxFps:60\n')
        args = ['-Xmx3G', '-cp', ';'.join(cp), 'net.fabricmc.loader.impl.launch.knot.KnotClient', '--username', name, '--version', '1.21.1',
                '--gameDir', gd, '--assetsDir', os.path.join(META, 'assets'), '--assetIndex', '17', '--uuid', offline_uuid(name),
                '--accessToken', '0', '--userType', 'legacy', '--quickPlayMultiplayer', 'localhost:%d' % a.port]
        # an @argfile avoids the cmd.exe line-length limit; java reads quoted args and treats backslashes as escapes, so use forward slashes
        quote = lambda x: '"%s"' % x.replace(os.sep, '/') if (' ' in x or ';' in x) else x
        open(os.path.join(gd, 'launch.args'), 'w').write('\n'.join(quote(x) for x in args) + '\n')
        java = JDK21[0].replace('/', os.sep)       # java.exe (not javaw) so launch errors land in launch.log
        open(os.path.join(OUT, 'start-rig-%s.cmd' % ('one' if i == 1 else 'two')), 'w').write(
            '@echo off\r\ncd /d "%s"\r\n"%s" @launch.args > launch.log 2>&1\r\n' % (gd.replace('/', os.sep), java))
    print('rigs written to', OUT)
    if not a.clients_only: print('server mods:', sorted(os.listdir(os.path.join(OUT, 'server', 'mods'))))
    print('client mods:', sorted(os.listdir(os.path.join(OUT, 'rig-1', 'mods'))))


main()
