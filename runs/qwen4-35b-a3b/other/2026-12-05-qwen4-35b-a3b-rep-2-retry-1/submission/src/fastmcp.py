"""Direct JSON-RPC client to a private ft2-clone --mcp process (persistent stdio)."""
import json, subprocess, sys, itertools, os, threading

class FastMCP:
    def __init__(self, binary='/usr/local/bin/ft2-clone', cwd='/workspace'):
        self.p = subprocess.Popen([binary, '--mcp'], cwd=cwd, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        self.id = itertools.count(1)
        self._send({'jsonrpc':'2.0','id':next(self.id),'method':'initialize','params':
                    {'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'agent','version':'1'}}})
        r = self._recv()
        assert 'result' in r, r
    def _send(self, msg):
        self.p.stdin.write((json.dumps(msg)+'\n').encode()); self.p.stdin.flush()
    def _recv(self):
        line = self.p.stdout.readline()
        if not line: raise RuntimeError('server closed: %s' % line)
        return json.loads(line)
    def call(self, tool, **args):
        self._send({'jsonrpc':'2.0','id':next(self.id),'method':'tools/call',
                    'params':{'name':tool,'arguments':args}})
        while True:
            r = self._recv()
            if r.get('id') is not None:
                return r
    def close(self):
        try:
            self.p.stdin.close(); self.p.wait(timeout=5)
        except Exception:
            self.p.kill()

def text_of(result):
    if isinstance(result, dict):
        if 'result' in result:
            res = result['result']
            if isinstance(res, dict) and 'content' in res:
                return ' | '.join(c.get('text','') for c in res['content'])
            return json.dumps(res)
        return json.dumps(result)
    return str(result)

if __name__ == '__main__':
    import time
    m = FastMCP()
    t0=time.time()
    for i in range(200):
        r = m.call('pattern_set_cell', pattern=0, row=i%64, channel=0, note='C-4', instrument=0, volume=64)
    print('200 cells in %.2fs'%(time.time()-t0), text_of(r))
    t0=time.time()
    r = m.call('module_info')
    print(text_of(r), '%.3fs'%(time.time()-t0))
    m.close()
