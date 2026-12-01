"""Limit hosted checks for the exact private local-native integration delta only."""
import os
import subprocess

PARENT = "d4326975f956e15591b06f360b176d5be9fbac3f"
EXPECTED = set([
    ".github/workflows/ci.yaml",
    "README.md",
    "RELEASE_NOTES_0.8.3.md",
    "SECURITY.md",
    "SOURCE_SHA256SUMS.txt",
    "docs/content/en/first-release-candidate.md",
    "docs/content/en/installation.md",
    "docs/content/en/release-notes.md",
    "docs/content/en/security.md",
    "docs/content/it/first-release-candidate.md",
    "docs/content/it/installation.md",
    "docs/content/it/release-notes.md",
    "docs/content/it/security.md",
    "frontend/src/lib/i18n.ts",
    "scripts/build_private_candidate.sh",
    "scripts/candidate_security.py",
    "scripts/native_candidate_083/OPERATIONS.md",
    "scripts/native_candidate_083/local.sh",
    "scripts/native_candidate_083/prepare-inputs.sh",
    "scripts/native_candidate_083/scope.py",
    "scripts/native_candidate_083/test_native_candidate.py",
    "scripts/native_candidate_083/verify-native.sh",
    "scripts/native_candidate_083/verify-postgres.sh",
    "scripts/native_candidate_083/verify-sbom.py",
    "scripts/security_cumulative_082/cms-smoke.sh",
    "scripts/security_cumulative_082/legacy-provider-probe.py",
    "scripts/security_runtime_083/apk-lock.json",
    "scripts/security_runtime_083/combined-grpc-probe.py",
    "scripts/security_runtime_083/combined-grpc.sh",
    "scripts/security_runtime_083/fetch_combined.py",
    "scripts/security_runtime_083/lab-key-owner.sh",
    "scripts/security_runtime_083/local-combined-lock.json",
    "scripts/security_runtime_083/local-guard.sh",
    "scripts/security_runtime_083/local_combined_inputs.py",
    "scripts/security_runtime_083/local_storage.py",
    "scripts/security_runtime_083/prepare.py",
    "scripts/security_runtime_083/probe-native.py",
    "scripts/security_runtime_083/probe.py",
    "scripts/security_runtime_083/service-probe.sh",
    "scripts/security_runtime_083/unpack.py",
    "scripts/test_packaging_082.py"
])
# Exact follow-up for the locale-only inventory check, with local full QA required.
RETRY_PARENT = "51eae8244b17ae7d8b0cf06e2d3e87147d65b53f"
RETRY_EXPECTED = set(["scripts/native_candidate_083/verify-postgres.sh","scripts/native_candidate_083/test_native_candidate.py","scripts/native_candidate_083/scope.py","scripts/native_candidate_083/OPERATIONS.md","SOURCE_SHA256SUMS.txt"])
eligible = (
    os.environ.get("GITHUB_EVENT_NAME") == "push"
    and os.environ.get("GITHUB_REF") == "refs/heads/release-integration-083"
    and os.environ.get("GITHUB_REPOSITORY") == "fdm91github/xtrapec"
    and os.environ.get("REPO_ID") == "1473774976"
    and os.environ.get("PRIVATE_REPO") == "true"
    and os.environ.get("BEFORE") in (PARENT, RETRY_PARENT)
)
focused = False
if eligible:
    parent = os.environ["BEFORE"]
    result = subprocess.run(["git", "diff", "--name-only", parent, "HEAD"], capture_output=True, text=True, check=True)
    focused = set(result.stdout.splitlines()) == (EXPECTED if parent == PARENT else RETRY_EXPECTED)
with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
    out.write("local_native=" + str(focused).lower() + "\n")
print("Local native integration scope:", focused, "; full qualification pending")
