#!/usr/bin/env python3
"""Deploy Worker and auto cache-bust README image URLs by content hash."""
import hashlib, json, pathlib, re, subprocess
root = pathlib.Path(__file__).parent
code = (root / "worker.js").read_text()
version = hashlib.sha256(code.encode()).hexdigest()[:8]
js = """async () => { const code=%s; const form=new FormData();
form.append("metadata",new Blob([JSON.stringify({main_module:"worker.js",compatibility_date:"2026-12-26"})],{type:"application/json"}));
form.append("worker.js",new Blob([code],{type:"application/javascript+module"}),"worker.js");
const put=await cloudflare.request({method:"PUT",path:`/accounts/${accountId}/workers/scripts/xvsvt-contributions`,body:form});
return {put:put.success}; }""" % json.dumps(code)
out = subprocess.run(["/opt/hatch/bin/cloudflare", "execute", "--arguments-json",
                      json.dumps({"code": js})], capture_output=True, text=True, timeout=120)
assert "put" in out.stdout and "true" in out.stdout, out.stdout + out.stderr
for readme in root.glob("README*.md"):
    text = readme.read_text()
    text = re.sub(r"(xvsvt-contributions\.shjjkkmju\.workers\.dev/(?:stars)?)\?v=[A-Za-z0-9]+",
                  rf"\1?v={version}", text)
    readme.write_text(text)
print(f"deployed, version {version}")
