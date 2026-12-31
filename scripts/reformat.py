"""Render a trusted make-wiki HTML export in a second format without running its JavaScript."""
import argparse
import json
from pathlib import Path
import subprocess

import build


def extract(path):
    text = path.read_text(encoding="utf-8")
    _, marker, rest = text.partition('<script id="data" type="application/json">')
    build.require(marker, "No embedded make-wiki data.")
    data = json.loads(rest.split("</script>", 1)[0])
    plan = []
    for key, node in data["nodes"].items():
        body = "".join(part if isinstance(part, str) else f'[{part["label"]}]({part["to"]})'
                       for part in node["parts"])
        plan.append(dict(id=key, title=node["title"], body=body, sources=node["sources"]))
    checked = build.validate(plan, data)
    for key, page in checked.items():
        previous = data["nodes"][key]
        for field in ("art", "caption"):
            if field in previous:
                page[field] = previous[field]
    data["nodes"] = checked
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("--format", choices=("markdown", "git"), required=True)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    try:
        data = extract(args.input)
        data["preferences"]["format"] = args.format
        build.export(data, args.output, args.format)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
