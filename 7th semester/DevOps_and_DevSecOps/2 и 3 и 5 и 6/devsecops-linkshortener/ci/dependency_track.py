"""Submit a CycloneDX BOM and export Dependency-Track findings for this run."""

import base64
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import UUID


def main() -> None:
    bom_path, project, output_dir = sys.argv[1:]
    project = str(UUID(project))
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    api = os.environ["DTRACK_URL"].rstrip("/") + "/api/v1"
    if urlsplit(api).scheme not in {"http", "https"}:
        sys.exit("DTRACK_URL must use HTTP or HTTPS")
    api_key = os.environ["DTRACK_API_KEY"]

    def request(path: str, payload: dict[str, str] | None = None) -> dict[str, Any]:
        headers = {"X-Api-Key": api_key, "Accept": "application/json"}
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode()
        req = Request(api + path, data=body, headers=headers, method="PUT" if body else "GET")  # noqa: S310
        try:
            with urlopen(req, timeout=30) as response:  # noqa: S310
                return json.load(response)
        except HTTPError as error:
            sys.exit(f"Dependency-Track {req.method} {path}: HTTP {error.code}")

    project_path = f"/project/{project}"
    previous_import = request(project_path).get("lastBomImport")
    bom = Path(bom_path).read_bytes()
    components = json.loads(bom)["components"]
    if not components:
        sys.exit("Refusing to upload an empty SBOM")
    upload = request("/bom", {"project": project, "bom": base64.b64encode(bom).decode("ascii")})
    token = str(UUID(upload["token"]))
    deadline = time.monotonic() + 600

    while time.monotonic() < deadline:
        processing = request(f"/event/token/{token}")["processing"]
        if processing is False:
            imported = request(project_path).get("lastBomImport")
            if imported and imported != previous_import:
                break
        time.sleep(5)
    else:
        sys.exit("Dependency-Track did not confirm a new BOM import and completed analysis")

    report = request(f"/finding/project/{project}/export")
    findings = report["findings"]
    counts = Counter(finding["vulnerability"].get("severity") or "UNKNOWN" for finding in findings)
    summary = {
        "commit": os.environ.get("CI_COMMIT_SHA"),
        "pipeline": os.environ.get("CI_PIPELINE_URL"),
        "project": project,
        "last_bom_import": imported,
        "sbom_components": sum(component["type"] != "file" for component in components),
        "findings": len(findings),
        "unique_advisory_ids": len(
            {(finding["vulnerability"].get("source"), finding["vulnerability"]["vulnId"]) for finding in findings}
        ),
        "findings_by_severity": dict(sorted(counts.items())),
    }
    (output / "findings.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    sys.stdout.write(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
