"""Run the playtest server with a file-backed console: append a line to playtest-rigs/console.in and it is sent to the server's stdin.

Usage: python server_console.py   (cwd-independent; logs to playtest-rigs/server.log)
"""
import glob, os, subprocess, sys, threading, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'playtest-rigs')
JAVA = glob.glob('C:/Program Files/Eclipse Adoptium/jdk-21*/bin/java.exe')[0]
inbox = os.path.join(OUT, 'console.in')
open(inbox, 'w').close()
log = open(os.path.join(OUT, 'server.log'), 'w', buffering=1, encoding='utf-8', errors='replace')
p = subprocess.Popen([JAVA, '-Xmx4G', '-Dascensiondungeons.debug=true'] + (['-Dlog4j.configurationFile=' + os.path.join(OUT, 'log4j-debug-connection.xml')] if os.path.exists(os.path.join(OUT, 'log4j-debug-connection.xml')) else []) + [ '-jar', 'fabric-server-launch.jar', 'nogui'], cwd=os.path.join(OUT, 'server'),
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, encoding='utf-8', errors='replace')
threading.Thread(target=lambda: [log.write(l) for l in p.stdout], daemon=True).start()
pos = 0
while p.poll() is None:
    with open(inbox, 'r', encoding='utf-8') as f:
        f.seek(pos); data = f.read(); pos = f.tell()
    for line in data.splitlines():
        if line.strip(): p.stdin.write(line.strip() + '\n'); p.stdin.flush()
    time.sleep(0.5)
sys.exit(p.returncode)
