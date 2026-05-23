# Contributing

## Adding a new skill

Each skill lives in `skills/<skill-name>/` and follows this structure:

```
skills/<skill-name>/
├── SKILL.md          # Claude Code skill definition (loaded as /<skill-name>)
├── runbook.md        # Operating guide: how to run it, modes, quality checks
├── prompts/          # Prompt templates used by the skill
│   └── *.md
├── scripts/          # Supporting scripts (partition, export, etc.)
│   └── *.py
└── examples/         # Sample inputs/outputs for calibration
    └── *.md
```

### SKILL.md format

The `SKILL.md` is what Claude Code loads when the slash command is invoked. It should:

1. Define the argument grammar (what arguments the skill accepts)
2. List the execution steps in order
3. Document the DB schema it reads/writes
4. Specify the lock/log pattern
5. Reference the prompt files by relative path

Keep SKILL.md focused on **what to do** and **in what order**. Move the **how** into prompt files.

### Prompt files

Each prompt file encodes a specific judgment task:
- `profile.md` — how to write a lead profile
- `fit-score.md` — how to score fit
- `contact-person.md` — how to extract a contact

Prompt files should be self-contained: a reader (or agent) should be able to follow them without reading SKILL.md first.

### Runbook

The runbook is for human operators, not agents. It covers:
- Quick-start commands
- Operating modes (interactive, loop, parallel)
- Quality checks and how to interpret output
- Failure recovery

### Scripts

Supporting Python scripts for data operations the agent can't do efficiently:
- Partitioning large datasets
- Exporting results
- Deduplication

Scripts should be standalone, well-commented, and have a `--help` flag.

## Naming conventions

- Skill folder: `kebab-case` matching the slash command (`lead-enrichment` → `/enrich`)
- Prompt files: `kebab-case.md`
- Scripts: `kebab-case.py`
- Log files: `<skill>-<ISO-timestamp>.jsonl`

## Design principles to follow

1. **Commit after every record.** Never batch writes.
2. **No hallucination.** If a fact can't be verified, omit it or flag it.
3. **Auditable.** Every run writes a JSONL log. Every DB write includes `updated_at`.
4. **Parallelizable.** Design for multiple concurrent agents from the start.
5. **Configurable.** Replace product-specific values with `YOUR_X` placeholders.
6. **Human-in-the-loop for irreversible actions.** Sending emails, deleting records — always require explicit approval.

## Checklist before opening a PR

- [ ] `SKILL.md` has argument grammar, execution steps, and lock/log pattern
- [ ] `runbook.md` covers quick start, operating modes, and quality checks
- [ ] All prompt files have anti-hallucination rules
- [ ] `YOUR_X` placeholders used for all product/project-specific values
- [ ] At least one example in `examples/`
- [ ] Skill added to the table in root `README.md`
