"""Tiny client for the Blockbench MCP server: python bb.py <tool> '<json args>' [out.png]. Saves any image the tool returns."""
import base64, json, os, sys, urllib.request

URL = 'http://localhost:3000/bb-mcp'
SID_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.bbmcp.sid')


def post(body, sid=None):
    h = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
    if sid: h['mcp-session-id'] = sid
    req = urllib.request.Request(URL, json.dumps(body).encode(), h)
    with urllib.request.urlopen(req, timeout=120) as r:
        txt = r.read().decode()
        return r.headers.get('mcp-session-id'), (json.loads(txt) if txt.strip() else {})


def session():
    if os.path.exists(SID_FILE):
        sid = open(SID_FILE).read().strip()
        try:
            post({'jsonrpc': '2.0', 'id': 0, 'method': 'tools/list'}, sid); return sid
        except Exception: pass
    sid, _ = post({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'claude-code', 'version': '1'}}})
    post({'jsonrpc': '2.0', 'method': 'notifications/initialized'}, sid)
    open(SID_FILE, 'w').write(sid); return sid


def call(tool, args):
    sid = session()
    _, r = post({'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': {'name': tool, 'arguments': args}}, sid)
    return r


if __name__ == '__main__':
    res = call(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})
    out = sys.argv[3] if len(sys.argv) > 3 else None
    if 'error' in res: print('ERROR', json.dumps(res['error'])[:800]); sys.exit(1)
    n = 0
    for c in res['result'].get('content', []):
        if c['type'] == 'text': print(c['text'][:2500])
        elif c['type'] == 'image' and out:
            open(out if n == 0 else out.replace('.png', '%d.png' % n), 'wb').write(base64.b64decode(c['data'])); n += 1; print('image saved', out)
    if res['result'].get('isError'): sys.exit(2)
