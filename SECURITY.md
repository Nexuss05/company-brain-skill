# Security policy

This repository contains a Claude Code skill and plugin: Markdown instructions, vault templates, Python scripts (standard library only), Claude Code hooks and an optional read-only MCP server. It holds no secrets. Its only GitHub Actions workflow runs the test suite on macOS, Windows and Ubuntu, with read-only permissions and no secrets.

What the code does on a user's machine, so you can review it:

- **Hooks** (`hooks/hooks.json`) run `brain.py hook …` at session start, before file edits, at the end of each turn and at session end. They read `~/.company-brain/config.json`; if it does not exist they exit immediately and do nothing.
- **Worklog collection** reads only timestamps, working directories, Git branch names, ticket keys and the paths of files touched from the agent's own session logs. It never stores prompt or response text. Raw sessions stay on the machine (`~/.company-brain/`); only entries the employee confirms are written to the shared vault.
- **Git sync** runs `git pull --rebase --autostash` and, if enabled, `git commit` and `git push` inside the vault folder only.
- **Ticketing push** sends worklogs only after confirmation (unless the company sets `push: auto`), with tokens read from environment variables, never from files in the vault.
- **The MCP server** is read-only, requires a bearer token over HTTP and refuses paths outside the vault.

If you find something that could put users at risk (for example a way to leak credentials, read files outside the vault, or bypass the protected-files guard), please report it privately through **Security → Report a vulnerability** on this repository instead of opening a public issue.

Contributions are welcome as pull requests. The `main` branch is protected: changes are merged only after the owner's review.
