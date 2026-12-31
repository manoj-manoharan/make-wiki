"""Number source passages or package a model-authored plan as an offline wiki."""
import argparse
import base64
import html
import subprocess
from collections import deque
import json
import re
import sys
from graphlib import TopologicalSorter
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "reader.html"
WIKI_TYPES = {
    "auto": "Wiki home",
    "reference": "Reference",
    "guide": "Procedure",
    "timeline": "Timeline",
    "decisions": "Decision record",
    "comparison": "Comparison",
    "summary": "Argument",
    "conceptual": "Conceptual",
    "custom": "Custom",
}
LINK = re.compile(r"\[([^\[\]]+)\]\(([a-z][a-z0-9-]*)\)")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and value.strip()


def load(path):
    return json.loads(path.read_bytes().decode("utf-8-sig"))


def split_text(text):
    """Retain separators verbatim, including CRLF. Bound very long unbroken passages."""
    for block in re.split(r"(?<=\n\n)(?=\S)|(?<=\r\n\r\n)(?=\S)", text):
        if not block:
            continue
        while len(block) > 1500:
            cut = block.rfind(". ", 700, 1500) + 2
            if cut < 700:
                cut = block.rfind(" ", 700, 1500) + 1 or 1500
            yield block[:cut]
            block = block[cut:]
        yield block


DEFAULTS = {
    "wiki_type": "auto", "style": "ASD-STE100 Simplified Technical English",
    "depth": "balanced", "audience": "general", "illustrations": "when useful",
    "interpretation": "source only", "structure": "", "format": "html"
}


def settings(raw, preset=None):
    require(isinstance(raw, dict), "Expected an input object.")
    result = {**DEFAULTS, **(preset or {}), **raw}
    for key in DEFAULTS:
        require(nonempty(result[key]) or (key == "structure" and result[key] == ""),
                f"Invalid preference {key}")
    require(result["wiki_type"] in WIKI_TYPES, f"Choose a wiki_type from {', '.join(WIKI_TYPES)}.")
    require(result["wiki_type"] != "custom" or result["structure"].strip(), "Describe the custom structure.")
    require(result["format"] in ("markdown", "html", "git"), "Choose markdown, html or git.")
    return result


def write_preset(path, config, remember=False):
    keys = list(DEFAULTS) + (["purpose"] if remember else [])
    if remember:
        require(nonempty(config.get("purpose")), "Supply a purpose to save it.")
    data = {k: config[k] for k in keys}
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def read_inputs(path, raw=None):
    if raw is None:
        raw = settings(load(path))
    require(isinstance(raw, dict) and nonempty(raw.get("purpose")), "Supply a purpose.")
    wiki_type = raw["wiki_type"]
    texts = raw.get("texts")
    require(isinstance(texts, list) and texts, "Supply at least one text.")
    documents = []
    for i, item in enumerate(texts, 1):
        require(isinstance(item, dict) and nonempty(item.get("title")), f"Text {i} needs a title.")
        require(("text" in item) != ("path" in item), f"Text {i} needs either text or path.")
        body = (path.parent / item["path"]).read_bytes().decode("utf-8") if "path" in item else item["text"]
        require(nonempty(body), f"Text {i} is empty.")
        if item.get("pages"):
            # Form feeds are page boundaries. Retain them in the original.
            sections = [m.group() for m in re.finditer(r"[^\f]*\f|[^\f]+$", body)]
        else:
            sections = list(split_text(body))
        require("".join(sections) == body, f"Text {i} changed during indexing.")
        documents.append({"title": item["title"], "sections": sections,
                          "pages": bool(item.get("pages"))})
        if item.get("pdf"):
            pdf = (path.parent / item["pdf"]).read_bytes()
            require(pdf.startswith(b"%PDF-"), "Expected a PDF scan.")
            documents[-1]["pdf"] = base64.b64encode(pdf).decode("ascii")
    return {"purpose": raw["purpose"], "texts": documents,
            "preferences": {key: raw[key] for key in DEFAULTS},
            "wiki_type": wiki_type, "type_label": WIKI_TYPES[wiki_type]}


def passages(data):
    for i, text in enumerate(data["texts"], 1):
        for j, section in enumerate(text["sections"], 1):
            yield f"{i}.{j}", text["title"], section


def load_art(value, base, key):
    require(isinstance(value, str) and value.strip(), f"Invalid art on {key}")
    path = Path(value) if Path(value).is_absolute() else base / value
    require(path.suffix.lower() == ".svg", f"Art on {key} must be an .svg file")
    require(path.is_file(), f"Missing art file {path} on {key}")
    svg = path.read_bytes().decode("utf-8-sig")
    require(len(svg.encode("utf-8")) <= 300_000, f"Art on {key} is too large")
    require("<script" not in svg.lower(), f"Art on {key} contains a script")
    start, end = svg.find("<svg"), svg.rfind("</svg>")
    require(start != -1 and end != -1, f"Art on {key} is not an SVG")
    svg = svg[start:end + 6]
    require(not re.search(r'(?:href\s*=\s*["\'](?!#)|@import|url\(\s*[^#]|<foreignObject|\son\w+\s*=)', svg, re.I),
            f"Use a self-contained static SVG on {key}.")
    return svg


def validate(plan, data, base=Path(".")):
    valid_refs = {ref for ref, _, _ in passages(data)}
    require(isinstance(plan, list) and plan, "The plan must be a nonempty array.")
    graph = {}
    nodes = {}
    for n in plan:
        require(isinstance(n, dict), "Each plan entry must be an object.")
        key = n.get("id")
        require(nonempty(key) and re.fullmatch("[a-z][a-z0-9-]*", key), f"Invalid ID {key!r}")
        require(key not in graph and key not in {"original", "topics"}, f"Duplicate or reserved ID {key}")
        require(nonempty(n.get("title")) and nonempty(n.get("body")), f"Missing title or body on {key}")
        body = n["body"]
        require(not re.search(r"[\r\n]", body), f"Use one paragraph on {key}")
        refs = n.get("sources")
        require(isinstance(refs, list) and refs, f"Missing foot links on {key}")
        for ref in refs:
            require(isinstance(ref, str) and ref in valid_refs, f"Unknown source {ref!r} on {key}")
        parts, links, start = [], [], 0
        for m in LINK.finditer(body):
            label, dest = m.groups()
            require(label.strip(), f"Empty link on {key}")
            parts.extend([body[start:m.start()], {"label": label, "to": dest}])
            links.append(dest)
            start = m.end()
        parts.append(body[start:])
        require(not any(re.search(r"[\[\]]", s) for s in parts if isinstance(s, str)),
                f"Malformed link on {key}. Use [phrase](id).")
        graph[key] = set(links)
        nodes[key] = {"title": n["title"], "parts": parts, "sources": list(dict.fromkeys(refs))}
        if n.get("art") is not None:
            nodes[key]["art"] = load_art(n["art"], base, key)
            caption = n.get("caption")
            if caption is not None:
                require(nonempty(caption), f"Empty caption on {key}")
                nodes[key]["caption"] = caption
    require("home" in graph, "Missing wiki home page (id 'home').")
    missing = set().union(*graph.values()) - graph.keys()
    require(not missing, f"Broken links to {sorted(missing)}")
    order = list(TopologicalSorter(graph).static_order())
    reachable = {"home"}
    for key in reversed(order):
        if key in reachable:
            reachable.update(graph[key])
    extra = graph.keys() - reachable
    require(not extra, f"Unreachable pages {sorted(extra)}")
    return nodes


def outline(nodes):
    """Assign the shortest stable breadcrumb, then walk in reading order."""
    parents, tree = {"home": None}, {key: [] for key in nodes}
    queue = deque(["home"])
    while queue:
        key = queue.popleft()
        for part in nodes[key]["parts"]:
            if isinstance(part, dict) and part["to"] not in parents:
                child = part["to"]
                parents[child] = key
                tree[key].append(child)
                queue.append(child)
    stack = [("home", [])]
    while stack:
        key, path = stack.pop()
        yield key, path
        stack.extend((k, path + [key]) for k in reversed(tree[key]))


def md(value):
    return re.sub(r"([\\\[\]*_`~|])", r"\\\1", html.escape(value, quote=False).replace("\n", " "))


def source_block(doc, i):
    chunks = [f'## {md(doc["title"])}']
    for j, text in enumerate(doc["sections"], 1):
        # Fences longer than any run in the original keep Markdown inert.
        fence = "`" * max([3] + [len(m)+1 for m in re.findall(r"`+", text)])
        chunks.append(f'<a id="s{i}-{j}"></a>\n\n**§ {i}.{j}**\n\n{fence}text\n{text}\n{fence}')
    return "\n\n".join(chunks) + "\n"


def render_markdown(data, folder=None):
    nodes = data["nodes"]
    paths = list(outline(nodes))
    index, sections = [], []
    for i, (key, path) in enumerate(paths):
        n = nodes[key]
        prefix = "../" if folder and path else ""

        def target(dest):
            if not folder:
                return "#wiki-" + dest
            return prefix + ("README.md" if dest == "home" else f"pages/{dest}.md")

        def link(dest):
            return f'[{md(nodes[dest]["title"])}]({target(dest)})'

        def cite(ref):
            doc, j = ref.split(".")
            base = f"{prefix}sources/{doc}.md" if folder else ""
            return f"[§ {ref}]({base}#s{doc}-{j})"

        # Both the index and the overview are at the repository root.
        index_link = link(key)
        if folder and path:
            index_link = f'[{md(n["title"])}](pages/{key}.md)'
        index.append("  " * len(path) + "- " + index_link)
        block = []
        if folder and path:
            block.append(" › ".join(map(link, path)) + " › " + md(n["title"]))
        if not folder:
            block.append(f'<a id="wiki-{key}"></a>')
        block.append(("# " if folder or not path else "## ") + md(n["title"]))
        if not path:
            block.append(f'**{md(data["type_label"])}** · {md(data["purpose"])}')
        block.append("".join(md(p) if isinstance(p, str) else
                             f'[{md(p["label"])}]({target(p["to"])})' for p in n["parts"]))
        block.append("**Sources** " + " · ".join(map(cite, n["sources"])))
        if n.get("art"):
            svg = n["art"].encode()
            if folder:
                (folder / "assets" / f"{key}.svg").write_bytes(svg)
                url = f"{prefix}assets/{key}.svg"
            else:
                url = "data:image/svg+xml;base64," + base64.b64encode(svg).decode()
            block.append(f'![{md(n.get("caption", n["title"]))}]({url})')
        if folder:
            nav = []
            if i:
                nav.append(f"← Previous · {link(paths[i-1][0])}")
            nav.append(f"[All pages]({prefix}INDEX.md)")
            if i+1 < len(paths):
                nav.append(f"Next · {link(paths[i+1][0])} →")
            block.append("---\n\n" + " | ".join(nav))
            if path:
                (folder / "pages" / f"{key}.md").write_text("\n\n".join(block)+"\n", encoding="utf-8")
        sections.append("\n\n".join(block))
    contents = "## Contents\n\n" + "\n".join(index)
    if folder:
        sources = []
        for i, doc in enumerate(data["texts"], 1):
            sources.append(f'- [{md(doc["title"])}](sources/{i}.md) · [Verbatim text](sources/{i}.txt)')
            if doc.get("pdf"):
                (folder / "sources" / f"{i}.pdf").write_bytes(base64.b64decode(doc["pdf"]))
                sources[-1] += f" · [Scan](sources/{i}.pdf)"
            (folder / "sources" / f"{i}.md").write_text(
                "[All pages](../INDEX.md)\n\n"+source_block(doc, i), encoding="utf-8")
            (folder / "sources" / f"{i}.txt").write_bytes("".join(doc["sections"]).encode())
        contents += "\n\n## Original texts\n\n" + "\n".join(sources) + "\n"
        (folder / "INDEX.md").write_text(contents, encoding="utf-8")
        (folder / "README.md").write_text(sections[0]+"\n\n"+contents, encoding="utf-8")
        return
    sections.insert(1, contents)
    sections.append("# Original texts")
    sections.extend(source_block(doc, i) for i, doc in enumerate(data["texts"], 1))
    return "\n\n".join(sections)


def render_git(data, folder):
    folder.mkdir()
    for name in ("pages", "assets", "sources"):
        (folder / name).mkdir()
    render_markdown(data, folder)
    write_preset(folder / "wiki-config.json", dict(data["preferences"], purpose=data["purpose"]), True)

    def git(*args):
        subprocess.run(["git", "-C", str(folder), *args], check=True, timeout=30)

    git("init", "-q", "-b", "main")
    git("add", "--force", "--", "README.md", "INDEX.md", "pages", "assets", "sources", "wiki-config.json")
    git("-c", "user.name=make-wiki", "-c", "user.email=make-wiki@localhost",
        "commit", "-qm", "Create linked wiki with original texts", "--no-gpg-sign")


def export(data, output, fmt):
    require(not output.exists(), f"Output already exists: {output}")
    if fmt == "git":
        render_git(data, output)
        return
    if fmt == "markdown":
        require(output.suffix.lower() == ".md", "Choose an .md output.")
        content = render_markdown(data)
    else:
        require(output.suffix.lower() == ".html", "Choose an .html output.")
        payload = json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
        content = TEMPLATE.read_text(encoding="utf-8").replace("__READER_DATA__", payload)
    with output.open("x", encoding="utf-8", newline="") as out:
        out.write(content)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path)
    cli.add_argument("plan", nargs="?", type=Path, help="JSON plan file or - for standard input")
    cli.add_argument("output", nargs="?", type=Path)
    cli.add_argument("--format", choices=["markdown", "html", "git"])
    cli.add_argument("--preset", type=Path)
    cli.add_argument("--save-preset", type=Path)
    cli.add_argument("--remember-purpose", action="store_true")
    args = cli.parse_args()
    if bool(args.plan) != bool(args.output):
        cli.error("Supply input.json alone, or input.json plan.json output")
    try:
        preset = load(args.preset) if args.preset else {}
        require(isinstance(preset, dict) and set(preset) <= set(DEFAULTS) | {"purpose"},
                "Invalid preset. Use only preference fields and optional purpose.")
        config = settings(load(args.input), preset)
        if args.format:
            config["format"] = args.format
        if args.save_preset:
            write_preset(args.save_preset, config, args.remember_purpose)
            if not args.plan:
                return
        data = read_inputs(args.input, config)
        if not args.plan:
            for ref, title, text in passages(data):
                print(f"[{ref}] {title} | {text.strip()}")
            return
        base = Path.cwd() if args.plan == Path("-") else args.plan.resolve().parent
        plan = json.load(sys.stdin.buffer) if args.plan == Path("-") else load(args.plan)
        data["nodes"] = validate(plan, data, base)
        export(data, args.output, config["format"])
        print(f"{args.output} · {len(data['nodes'])} pages · {len(data['texts'])} original texts")
    except (OSError, TypeError, ValueError, subprocess.SubprocessError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
