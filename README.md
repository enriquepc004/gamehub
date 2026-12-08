<div style="text-align: center;">
  <img src="https://www.uvlhub.io/static/img/logos/logo-light.svg" alt="Logo">
</div>

# uvlhub.io

Repository of feature models in UVL format integrated with Zenodo and flamapy following Open Science principles - Developed by DiversoLab

## Official documentation

You can consult the official documentation of the project at [docs.uvlhub.io](https://docs.uvlhub.io/)

## Git hooks

From the repository root, run this once per clone in Git Bash on Windows or in the Linux Dev Container:

```bash
git config --local core.hooksPath hooks
```

- `commit-msg` checks the first line of the commit message. Use a Conventional Commit such as `feat(upload): validate CSV files (#29)`. The scope and issue reference are optional, and `!` before the colon marks a breaking change. Git-generated and EGCFlow merge messages beginning with `Merge ` are accepted during merges.
- `pre-commit` blocks commits that add the <code>NO&#45;COMMIT</code> marker in staged lines. Remove it and stage the corrected file again before committing.
