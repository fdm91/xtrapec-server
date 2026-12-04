"""Only the exact first native API integration delta uses the targeted CI route."""
import os
import subprocess
from pathlib import Path

PARENT = "2b26b69f3796271cc8b741b7755510127531a5b8"
EXPECTED = {
    "backend/Dockerfile",
    "backend/rclone-build/scan-runtime.sh",
    "scripts/native_crypto_083/check-runtime.sh",
    "scripts/test_packaging_082.py",
    ".github/workflows/ci.yaml",
    "SECURITY.md",
    "docs/content/it/security.md",
    "docs/content/en/security.md",
    "RELEASE_NOTES_0.8.3.md",
    "docs/content/it/release-notes.md",
    "docs/content/en/release-notes.md",
    "SOURCE_SHA256SUMS.txt",
    "backend/psycopg-build/locked_inputs.py",
    "backend/psycopg-build/locked-inputs.json",
    "backend/psycopg-build/test_locked_inputs.py",
    "scripts/native_crypto_083/prepare-locked-api.py",
    "scripts/native_crypto_083/scope-locked-api.py",
}


def main():
    focused = False
    if (os.environ.get("GITHUB_EVENT_NAME") == "push" and
            os.environ.get("GITHUB_REF") == "refs/heads/release-integration-083" and
            os.environ.get("BEFORE") == PARENT and os.environ.get("PRIVATE_REPO") == "true" and
            os.environ.get("GITHUB_REPOSITORY") == "fdm91github/xtrapec"):
        changed = subprocess.check_output(["git", "diff", "--name-only", PARENT, "HEAD"], text=True).splitlines()
        focused = set(changed) == EXPECTED
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as out:
        out.write("focused=" + str(focused).lower() + "\n")
    print("Exact locked API transition:", focused)


if __name__ == "__main__":
    main()
