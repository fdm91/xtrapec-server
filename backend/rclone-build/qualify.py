"""Private lab: allow only the six pinned security module updates from upstream."""
import json
import sys
from pathlib import Path

TARGET = {
    "golang.org/x/crypto": ("v0.58.0", "v0.60.0"),
    "golang.org/x/net": ("v0.62.0", "v0.64.0"),
    "golang.org/x/sys": ("v0.49.0", "v0.50.0"),
    "golang.org/x/term": ("v0.47.0", "v0.48.0"),
    "golang.org/x/text": ("v0.43.0", "v0.44.0"),
    "golang.org/x/sync": ("v0.24.0", "v0.25.0"),
}
LEGACY = "golang.org/x/crypto/openpgp"
RCLONE_MANDATORY = {"GO-2026-5932", "CVE-2026-97044", "CVE-2026-97047", "CVE-2026-97048", "CVE-2026-97049", "CVE-2026-97050", "CVE-2026-97053"}
def require(ok, message):
    if not ok:
        raise ValueError(message)

def mod_delta(old, new):
    def split(doc):
        other = dict(doc)
        req = other.pop("Require")
        result = {x["Path"]: x for x in req}
        require(len(result) == len(req), "duplicate requirement")
        return other, result
    a, ar = split(old)
    b, br = split(new)
    require(a == b and ar.keys() == br.keys(), "unexpected go.mod structure change")
    for name in ar:
        expected = dict(ar[name])
        if name in TARGET:
            require(expected["Version"] == TARGET[name][0], "unexpected baseline " + name)
            expected["Version"] = TARGET[name][1]
        require(br[name] == expected, "unexpected requirement change " + name)
    require(TARGET.keys() <= ar.keys(), "missing required target")

def sum_delta(old, new):
    def parse(value):
        rows = [line.split() for line in value.splitlines() if line.strip()]
        require(all(len(r) == 3 and r[2].startswith("h1:") for r in rows), "malformed sum")
        result = {(m, v): h for m, v, h in rows}
        require(len(result) == len(rows), "duplicate sum")
        return result
    a, b = parse(old), parse(new)
    require(all(b.get(k) == v for k, v in a.items()), "old checksum removed or modified")
    allowed = {(m, v + suffix) for m, (_, v) in TARGET.items() for suffix in ("", "/go.mod")}
    require(set(b) - set(a) <= allowed and allowed <= set(b), "unexpected checksum delta or missing target sum")

def graph(text):
    result = {}
    for line in text.splitlines():
        row = line.split()
        require(len(row) in (1, 2), "unexpected module graph row")
        name = row[0]
        require(name not in result and name != LEGACY and not name.startswith(LEGACY + "/"), "duplicate or legacy module")
        result[name] = row[1] if len(row) == 2 else ""
    require("github.com/rclone/rclone" in result, "missing main module")
    return result

def graph_delta(old, new):
    a, b = graph(old), graph(new)
    require(a.keys() == b.keys(), "unexpected module graph additions/removals")
    for name in a:
        if name in TARGET:
            require((a[name], b[name]) == TARGET[name], "wrong target graph version " + name)
        else:
            require(a[name] == b[name], "unapproved graph change " + name)
    require(TARGET.keys() <= a.keys(), "missing target graph module")

def binary(text):
    deps = {}
    for line in text.splitlines():
        row = line.split()
        if row and row[0] == "=>":
            raise ValueError("binary module replacement")
        if row and row[0] == "dep":
            require(len(row) >= 3 and row[1] not in deps, "invalid binary dependency")
            deps[row[1]] = row[2]
    for name in ("golang.org/x/crypto", "golang.org/x/net"):
        require(deps.get(name) == TARGET[name][1], "wrong binary security module version: " + name)
    require(not any(m == LEGACY or m.startswith(LEGACY + "/") for m in deps), "legacy binary module")
    for name, (_, target) in TARGET.items():
        require(name not in deps or deps[name] == target, "wrong linked version " + name)

def scan(report, source, sbom):
    require(report.get("ArtifactType") == "container_image", "missing image scan identity")
    results = report.get("Results")
    require(isinstance(results, list) and results, "empty image scan")
    go = [r for r in results if r.get("Type") == "gobinary" and r.get("Target", "").lstrip("/") == "usr/local/bin/rclone"]
    require(len(go) == 1, "rclone scan inventory absent")
    for name, version in {"stdlib":"1.27.5", "golang.org/x/net":"0.64.0", "golang.org/x/crypto":"0.60.0"}.items():
        require([p["Version"].removeprefix("v") for p in go[0].get("Packages", []) if p.get("Name") == name] == [version], "scanner did not identify expected version: " + name)
    require(not any(p.get("Name", "") == LEGACY or p.get("Name", "").startswith(LEGACY + "/") for p in go[0].get("Packages", [])), "legacy module in scan")
    for name in ("golang.org/x/net", "golang.org/x/crypto"):
        require(any(c.get("purl", "").split("?")[0] == "pkg:golang/" + name + "@" + TARGET[name][1] for c in sbom.get("components", [])), "security module absent from SBOM: " + name)
    findings = []
    for r in results + (source.get("Results") or []):
        for v in r.get("Vulnerabilities") or []:
            if v.get("VulnerabilityID") in RCLONE_MANDATORY or v.get("Severity", "UNKNOWN") in ("HIGH", "CRITICAL", "UNKNOWN"):
                findings.append(v.get("VulnerabilityID", "unknown"))
        for v in r.get("Misconfigurations") or []:
            if v.get("Status") == "FAIL" and v.get("Severity") in ("HIGH", "CRITICAL", "UNKNOWN"):
                findings.append(v.get("ID", "misconfiguration"))
        if r.get("Secrets"):
            findings.append("secret")
    require(not findings, "blocking raw findings: " + ", ".join(findings))

def main():
    mode, *paths = sys.argv[1:]
    if mode == "locks":
        d = Path(paths[0])
        read = lambda n: (d / n).read_text()
        mod_delta(json.loads(read("before-mod.json")), json.loads(read("after-mod.json")))
        sum_delta(read("before.go.sum"), read("after.go.sum"))
        graph_delta(read("before-graph.txt"), read("after-graph.txt"))
    elif mode == "binary":
        binary(Path(paths[0]).read_text())
    elif mode == "scan":
        scan(*(json.loads(Path(p).read_text()) for p in paths))
    else:
        raise ValueError("unknown qualification mode")
    print("PASS: " + mode + " (private experiment only)")

if __name__ == "__main__":
    main()
