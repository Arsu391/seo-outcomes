# Instructions for AI agents

This file is for agents that work **on** this repository. To use the tool on a website, read the skills in `skills/`.

- Python 3.11+, standard library only. Development tools: pytest, ruff, jsonschema.
- Check your work with `ruff check . && ruff format --check . && pytest`.
- `docs/rules.md` is generated. Edit `src/seo_outcomes/data/rules.toml`, then run `python scripts/make_docs.py`.
- Every audit rule needs a source, a planted fault and a similar correct setup in `benchsites.py`.
- Never change the benchmark to hide a mistake in the audit.
- Never invent sources, entries or results. Sample data belongs in `examples/` and is labelled as invented.
- Never commit Search Console exports, page addresses or exact traffic from real sites.
- Write in plain English. Make no promises about rankings.
