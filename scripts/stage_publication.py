"""Export a review snapshot with historical data visualizations withheld."""

import argparse
import hashlib
import io
import json
import os
import posixpath
import re
import subprocess
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

ROOT_FILES = {
    "README.md",
    "ARCHITECTURE.md",
    "FLOW.md",
    "STATISTICS.md",
    "LICENSE",
    "CHANGELOG.md",
    "DATA_SOURCES.md",
    "THIRD_PARTY_NOTICES.md",
    "ERRATA.md",
    "AGENTS.md",
    "PROJECT_DRAFT.md",
    "pyproject.toml",
    "uv.lock",
    ".env.example",
    ".gitignore",
    ".dockerignore",
    "Dockerfile.api",
    "Dockerfile.dashboard",
    "docker-compose.yml",
    ".github/workflows/application.yml",
    ".streamlit/config.toml",
}
PUBLIC_SECTIONS = {
    "configs",
    "src",
    "dashboard",
    "scripts",
    "tests",
    "notebooks",
    "reports",
    "docs",
}
LOCAL_FILES = {
    "reports/final_research_report.md",
    "reports/data_audit/acquisition.jsonl",
}
TEXT_SUFFIXES = {".md", ".json", ".csv", ".sha256", ".yaml", ".py", ".ipynb"}
LINK = re.compile(r"!?\[([^\]\n]+)\]\(([^()\n ]+)\)")


def approved(name):
    path = PurePosixPath(name)
    if name in ROOT_FILES or name == "docs/images/demo.png":
        return True
    return (
        path.parts[0] in PUBLIC_SECTIONS
        and path.suffix in TEXT_SUFFIXES
        and not any(part.startswith(".") for part in path.parts)
        and name not in LOCAL_FILES
    )


def markdown(name, contents, selected, withheld):
    def render(match):
        label, href = match.groups()
        target = href.split("#", 1)[0]
        relative = posixpath.normpath(
            posixpath.join(posixpath.dirname(name), unquote(target))
        )
        if relative in withheld:
            return f"{label} (local research archive)"
        if relative not in selected and relative + "/README.md" in selected:
            return f"[{label}]({href}/README.md)"
        return match.group(0)

    body = LINK.sub(render, contents)
    if name == "reports/experiments/01_eda_report.md":
        body, count = re.subn(
            r"(## Extreme prices\r?\n\r?\n)```text\r?\n.*?\r?\n```",
            r"\1Timestamped example rows are retained in the local research archive.",
            body,
            count=1,
            flags=re.DOTALL,
        )
        if count != 1:
            raise ValueError("Review the timestamped EDA examples before export")
    return body


def notebook(blob):
    nb = json.loads(blob)
    nb["metadata"].pop("widgets", None)
    for cell in nb["cells"]:
        cell["metadata"].pop("execution", None)
        cell.pop("attachments", None)
        if cell["cell_type"] == "code":
            cell["execution_count"] = None
            cell["outputs"] = []
    return (json.dumps(nb, ensure_ascii=False, indent=1) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error("Choose a new output directory")
    archive = subprocess.check_output(["git", "archive", "--format=zip", "HEAD"])
    output.mkdir(parents=True)
    rows = []
    report_hashes = {}
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        files = {info.filename: info for info in bundle.infolist() if not info.is_dir()}
        selected = {name for name in files if approved(name)}
        withheld = files.keys() - selected
        for name in sorted(selected):
            info = files[name]
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f"Review symbolic link {name}")
            original = bundle.read(info)
            if name.endswith(".ipynb"):
                blob = notebook(original)
            elif name.endswith(".md"):
                blob = markdown(name, original.decode(), selected, withheld).encode()
            else:
                blob = original
            path = output / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(blob)
            if (
                name.startswith("reports/")
                and name.endswith(".md")
                and blob != original
            ):
                report_hashes[name] = hashlib.sha256(
                    blob.replace(b"\r\n", b"\n")
                ).hexdigest()
            rows.append(
                {
                    "path": name,
                    "bytes": len(blob),
                    "sha256": hashlib.sha256(blob).hexdigest(),
                    "changed_for_publication": blob != original,
                }
            )
    name = "configs/publication_reports.json"
    blob = (json.dumps(report_hashes, indent=2) + "\n").encode()
    with (output / name).open("xb") as out:
        out.write(blob)
    rows.append(
        {
            "path": name,
            "bytes": len(blob),
            "sha256": hashlib.sha256(blob).hexdigest(),
            "changed_for_publication": True,
        }
    )
    rows.sort(key=lambda row: row["path"])
    manifest = output.with_name(output.name + ".inventory.json")
    with manifest.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(
            {
                "base_commit": subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], text=True
                ).strip(),
                "files": rows,
                "withheld_tracked_paths": sorted(withheld),
            },
            f,
            indent=2,
        )
        print(file=f)
    print(
        f"Exported {len(rows)} files and {sum(r['bytes'] for r in rows)} bytes. Inventory {os.fspath(manifest)}"
    )


if __name__ == "__main__":
    main()
