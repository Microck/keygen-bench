import json, subprocess, sys
def ft(calls, quiet=True):
    if isinstance(calls, dict): calls=[calls]
    js=json.dumps([{"name":c["name"],"arguments":c.get("arguments",c)} for c in calls])
    p=subprocess.run(["ft2","batch","/dev/stdin"],input=js,text=True,capture_output=True)
    if p.returncode!=0:
        print("ERR",p.stderr[-500:],p.stdout[-500:]); sys.exit(1)
    outs=[]
    for line in p.stdout.strip().splitlines():
        o=json.loads(line)
        t=" ".join(x.get("text","") for x in o.get("content",[]))
        outs.append(t)
        if o.get("isError"): print("TOOLERROR:",t)
    return outs if not quiet else outs[-1]
