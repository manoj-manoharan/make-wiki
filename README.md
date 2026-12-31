# make-wiki

Turn books, documents, papers and conversations into a wiki for a specific purpose. Pick a structure in chat, follow a link to explore an idea and check any paragraph against the supplied texts.

**[Download the skill](https://github.com/manoj-manoharan/make-wiki/releases/latest/download/make-wiki.zip)** · **[Explore seven Apollo 13 wikis](https://github.com/manoj-manoharan/make-wiki/releases/latest/download/apollo-13.zip)**

![Interactive reference wiki showing the Apollo 13 spacecraft systems, reading order, source pages and navigation controls](examples/apollo-13/preview.png)

## Try it

Install the skill, attach a document and ask your agent to “Make a wiki from this.” It reads the material first, suggests purposes specific to the text and offers a separate option for your own intent. Choose defaults, a saved preset, a new preset or one-time customization. The agent skips questions you already answered.

You can also provide everything in one request.

> Use make-wiki on the attached handbook and meeting notes. Help new volunteers explain the current borrowing rules. Make a reference wiki in HTML. Keep exceptions with each rule.

For recurring work, ask the agent to save the settings and optionally the purpose.

> Save this as Volunteer Handbook. Remember the purpose too.

> Apply Volunteer Handbook to the revised manual. Give me Markdown this time.

## Pick a format

| Output | What you receive |
| --- | --- |
| **1. Markdown** | One document with a linked outline, source links under every paragraph and all supplied texts in a final appendix. Use a viewer that supports HTML anchors. |
| **2. HTML** | One offline file with search, mobile breadcrumbs, source highlights and reading history. Open in a browser with JavaScript enabled. |
| **3. Git** | A new local repository with independently readable pages, an index, illustrations when supplied, verbatim source files and an initial commit. No remote is created. |

**Sharing a wiki shares all its source texts.** For a book or scan the agent needs access to text extraction or OCR. The builder accepts UTF-8 text. With a PDF supplied alongside the text, HTML and Git can retain the scan. Markdown contains the extracted text. Check extraction gaps before relying on a result.

## Choose by example

[Download the gallery](https://github.com/manoj-manoharan/make-wiki/releases/latest/download/apollo-13.zip), extract it and open `apollo-13/index.html`. A full clone also includes the gallery at `examples/apollo-13/index.html`. Each HTML example opens independently and includes the full report. GitHub may show HTML as code. Download the file to read it.

All seven use one source and one purpose. How did the crew and ground teams respond to the failure and bring Apollo 13 home?

| Structure | Try finding… | First branch |
| --- | --- | --- |
| [Reference](examples/apollo-13/reference.html) | What supplied electricity? | Service module |
| [Conceptual](examples/apollo-13/conceptual.html) | How did power use affect water consumption? | Time and supplies |
| [Decision record](examples/apollo-13/decisions.html) | Why change the landing area? | Change the landing area |
| [Comparison](examples/apollo-13/comparison.html) | Which module supplied power and which stored it for entry? | Electrical power |
| [Argument](examples/apollo-13/summary.html) | What did NASA conclude and what remained uncertain? | Why the landing was lost |
| [Timeline](examples/apollo-13/timeline.html) | When did the return route change? | Hours 61 to 80 |
| [Procedure](examples/apollo-13/guide.html) | How did the crew adapt spare cartridges? | Maintain cabin air |

Use a custom structure or combine patterns if useful. The examples are historical accounts. See [source details and reproduction instructions](examples/apollo-13/README.md).

## Install with any agent

Extract the skill ZIP into your working directory or clone the full repository.

```sh
git clone https://github.com/manoj-manoharan/make-wiki.git
```

Ask an agent with file and shell access to read `make-wiki/SKILL.md`. For automatic discovery, place the `make-wiki` folder in one of the following locations and start a new session.

| Agent | Project location | Personal location |
| --- | --- | --- |
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| OpenCode | `.opencode/skills/` | `~/.config/opencode/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Oh My Pi | `.omp/skills/` | `~/.omp/agent/skills/` |

The portable skill uses [SKILL.md](SKILL.md), `references/`, `scripts/`, `assets/` and `LICENSE`. Examples are a separate optional download. Python 3.9+ and the standard library build the output. Git output additionally needs Git 2.28+. With a chat-only model, follow the [two-command workflow](references/build.md). The model writes the plan and the local builder checks the links, reference IDs and graph.

## How it works

The **purpose** determines which information deserves attention. The **template** determines how to find it. The **source texts** establish what a page can say. The **style** and **format** control how the result reads and travels.

The agent targets ASD-STE100 Simplified Technical English by default. You can select plain English, the source style or your own style. The tool does not certify compliance with the [official writing rules and controlled dictionary](https://www.asd-ste100.org/STE_faq.html). It preserves direct quotes and original texts.

Each page has a short paragraph with direct references. The links form a directed acyclic graph. The reader can keep a stable place in the outline while taking a different path through the material. Back and Forward retrace visits. Previous and Next follow the outline. Search includes uncited material. The builder cannot determine whether the cited passages support the claims. The agent must check them.

See the [design principles and evaluation guide](references/principles.md) and [rendering and preset instructions](references/build.md). To convert a trusted HTML wiki without another model call, run the following command from the repository root.

```sh
python3 scripts/reformat.py examples/apollo-13/reference.html --format markdown reference.md
```

## License

The skill, renderer and original example writing are available under the [MIT license](LICENSE). The exported HTML includes the software notice. Source materials retain their existing terms. The example report is a US government work. [NASA catalog entry](https://ntrs.nasa.gov/citations/19710003598)
