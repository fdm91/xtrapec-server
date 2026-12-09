"""Require candidate-native SBOM inventory and unfiltered generated-recipe scan."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from candidate_security import require, read_json, BLOCKING, SEVERITIES, MANDATORY
from native_candidate_083.rclone_input import verify_candidate as verify_rclone

def verify(out):
    verify_rclone(out)
    require((out / "native-pass.txt").read_text().strip() == "PASS", "native runtime gate absent")
    for component in ("api","web","postgres","gateway"):
        doc=read_json(out / f"{component}-sbom.cdx.json")
        components=doc["components"]
        expected={"libssl3":"3.5.10-r0","libcrypto3":"3.5.10-r0","busybox":"1.37.0-r32","busybox-binsh":"1.37.0-r32","ssl_client":"1.37.0-r32"}
        if component in ("api","gateway"):
            expected.update({"openssl":"3.5.10-r0","cryptography":"51.0.0","sqlite-libs":"3.54.1-r0"})
        if component=="api":
            expected.update(libpq="18.7-r0",pyOpenSSL="26.5.1")
        if component=="gateway":
            expected["grpcio"]="1.85.4"
        for name,version in expected.items():
            require([c["version"] for c in components if c.get("name")==name]==[version], f"{component}: wrong {name} inventory")
    doc=read_json(out / "native-recipes-scan.json")
    require(doc.get("SchemaVersion")==2 and doc.get("ArtifactType")=="filesystem" and isinstance(doc.get("Results"),list) and doc["Results"],"invalid generated-recipe scan")
    for row in doc["Results"]:
        for key in ("Vulnerabilities","Misconfigurations","Secrets"):
            items=row.get(key,[])
            require(isinstance(items,list),"invalid findings")
            for finding in items:
                require(key!="Secrets","secret in generated recipe")
                sev=finding.get("Severity","UNKNOWN")
                require(sev in SEVERITIES,"invalid severity")
                if key=="Vulnerabilities":
                    require(sev not in BLOCKING and finding.get("VulnerabilityID") not in MANDATORY and bool(finding.get("VulnerabilityID")),"blocking generated recipe finding")
                else:
                    require(sev not in BLOCKING or finding.get("Status")=="PASS","blocking generated recipe misconfiguration")
    print("PASS: native runtime marker, final SBOM inventory and raw generated-recipe scan")

if __name__=="__main__":
    verify(Path(sys.argv[1]))
