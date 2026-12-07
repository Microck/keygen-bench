"""Client for the FT2 stdio bridge (one connection per call, as the bridge serves)."""
import json, socket, os

SOCKET = os.environ.get("FT2_SOCK", "/tmp/keygen-ft2.sock")
LIMIT = 240 * 1024


def _once(tool, arguments):
    raw = json.dumps({"op": "call", "name": tool, "arguments": arguments}).encode() + b"\n"
    if len(raw) > LIMIT:
        raise ValueError("request too large (%d)" % len(raw))
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(900)
        s.connect(SOCKET)
        s.sendall(raw)
        f = s.makefile("rb")
        line = f.readline(LIMIT + 1)
    reply = json.loads(line)
    if "error" in reply:
        raise RuntimeError("%s: %s" % (tool, reply["error"]))
    return reply["result"]


def call(tool, **arguments):
    return _once(tool, arguments)


def batch(calls, progress=None):
    out = []
    for i, c in enumerate(calls):
        out.append(_once(c["name"], c.get("arguments", {})))
        if progress and (i + 1) % progress == 0:
            print("  ...%d/%d" % (i + 1, len(calls)), flush=True)
    return out


def text_of(result):
    if isinstance(result, dict) and "content" in result:
        return " | ".join(it.get("text", str(it)) for it in result["content"])
    if isinstance(result, list):
        return " | ".join(it.get("text", str(it)) if isinstance(it, dict) else str(it) for it in result)
    return str(result)


if __name__ == "__main__":
    import sys
    print(text_of(call(sys.argv[1], **json.loads(sys.argv[2] if len(sys.argv) > 2 else "{}"))))
