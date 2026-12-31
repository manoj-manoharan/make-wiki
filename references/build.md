# Build protocol

Use Python 3.9+ with its standard library. Git output needs Git 2.28+. Locate [build.py](../scripts/build.py) relative to this skill, even when the skill is read-only. Use a writable private work directory for inputs and plans. Examples below use paths from the skill root. Quote paths with spaces.

With no command access, give the caller the indexing command and ask for the numbered passages. Send the verified JSON plan without code fences when the caller needs machine-readable output. The caller can run the same build locally. Report exactly which steps you completed.

## Inputs

Copy text directly. Use a UTF-8 file path relative to the input file, or inline text. A document may also have `"pdf": "scan.pdf"` and `"pages": true` for text split by form feeds, one section per PDF page. Verify page counts first. The HTML embeds the scan and Git keeps a copy. Single Markdown includes the supplied text only. Disclose extraction limitations.

```json
{
  "purpose": "Help a visitor return seeds.",
  "wiki_type": "guide",
  "format": "html",
  "texts": [
    {"title":"Handbook","text":"Bring saved seeds to the desk in a labeled envelope.\n\nWrite the variety and harvest year on the envelope."}
  ]
}
```

```sh
python3 scripts/build.py input.json
```

For long inputs, redirect the listing to a private file and review every section in parts. Keep the input unchanged after numbering. The full text is retained even for uncited passages.

## Plan

Create a JSON array. Use lowercase IDs starting with a letter, then letters, digits or hyphens. Reserve `original` and `topics` for navigation. Use `[phrase](id)` in reading order. Square brackets are reserved for links. Cite every passage needed for each page using document.section strings.

```json
[
  {"id":"home","title":"Return seeds","body":"Bring the seeds to the desk in a [labeled envelope](label).","sources":["1.1"]},
  {"id":"label","title":"Envelope label","body":"Write the variety and harvest year on the envelope.","sources":["1.2"]}
]
```

Optional `art` takes a path to a trusted, self-contained, script-free SVG, under 300 KB, relative to the plan or absolute. For stdin plans use the working directory. Use `caption` when needed. Keep essential information in the paragraph for mobile and text-only readers. Cite the basis for diagrams and label schematics. Some Markdown applications hide embedded data images.

## Render

Choose a fresh output path. Use one command for each requested representation.

```sh
python3 scripts/build.py input.json plan.json wiki.md --format markdown
python3 scripts/build.py input.json plan.json wiki.html --format html
python3 scripts/build.py input.json plan.json wiki-folder --format git
```

Replace `plan.json` with `-` for stdin. The builder never calls a model. It cannot infer a template or check semantic support. Choose the template when writing the plan. Format flags override the input and preset. The Git renderer creates a new repository on main with a local initial commit and no remote. It uses a local tool identity for that commit. Use no existing folder.

To reuse an HTML export from this version, run the following command on a trusted local file. This reads the embedded data without executing the HTML.

```sh
python3 scripts/reformat.py wiki.html --format git another-folder
```

## Preferences and presets

Use the same preference keys in input JSON and preset JSON. The template IDs are `reference`, `conceptual`, `decisions`, `comparison`, `summary` (argument), `timeline`, `guide` (procedure), `custom` and `auto`. For a hybrid or custom template include `structure` in the reader's own terms. Resolve auto in the plan. The format is `markdown`, `html` or `git`. The remaining fields `audience`, `depth`, `style`, `illustrations` and `interpretation` are free text for the agent to apply.

For a named preset, first read the JSON and apply its instructions when preparing the plan. Check the project’s `.make-wiki/presets/` or the reader’s specified location. Create the directory if needed. Use a fresh filename. The current request overrides the preset, which overrides defaults. Apply temporary changes to the input only. Exclude the purpose unless the user asks to remember it.

```sh
python3 scripts/build.py input.json --save-preset review.json --remember-purpose
python3 scripts/build.py next-input.json --preset review.json
python3 scripts/build.py next-input.json next-plan.json review.md --preset review.json --format markdown
```

A preset can be created from preferences alone. A saved purpose can supply an omitted input purpose. When correcting content, rerender to a new output. Do not rewrite the original sources.
