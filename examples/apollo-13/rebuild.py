"""Rebuild the seven offline examples from local files. No network access."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import build


def main():
    source = HERE / "input.json"
    for plan in sorted((HERE / "plans").glob("*.json")):
        config = build.settings(dict(build.load(source), wiki_type=plan.stem))
        data = build.read_inputs(source, config)
        data["nodes"] = build.validate(build.load(plan), data, plan.parent)
        target = HERE / (plan.stem + ".html")
        temp = target.with_suffix(".new.html")
        build.export(data, temp, "html")
        temp.replace(target)
        print(target.name, len(data["nodes"]), "pages")


if __name__ == "__main__":
    main()
