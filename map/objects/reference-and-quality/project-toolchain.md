---
type: object
title: Project toolchain
description: Python/uv backend and Node/Vite frontend setup
cluster: reference-and-quality
universe: live
status: verified
verified: "2026-12-19; branch bonus/frontend; base 2b2ccc0"
entity: pyproject.toml and frontend/package.json
---

# Project toolchain

The repository combines a uv-managed Python backend with an npm-managed React
and Vite frontend.

## Why this shape

Separate manifests keep backend and browser dependencies isolated while README
commands join the two processes locally.

## Shape

- `pyproject.toml` defines supported Python versions, backend dependencies, and
  pytest discovery.
- `frontend/package.json` defines Vite dev/build/preview scripts.
- `.mise.toml` selects the already-installed Node runtime in this worktree; it
  is currently untracked and must be included if this setting should travel
  with the repository.
- Root README commands run API and Vite in separate terminals.

Citations: `../../../pyproject.toml:1`, `../../../pyproject.toml:25`,
`../../../frontend/package.json:1`, `../../../.mise.toml:2`,
`../../../README.md:35`, `../../../README.md:38`, `../../../README.md:46`.

## Connected to

- **owns:** local dependency and development command setup.
- **owned-by:** contributors' development environments.
- **joins:** HTTP API process, staff frontend, quality checks.
- **looks-like-but-is-not:** `.env` contains local secrets and is not part of the
  toolchain map's readable contents.

## If you change this

- **Hits:** install/build commands, lockfiles, runtime startup, and contributor docs.
- **Does not hit:** support business rules unless runtime versions or dependencies
  change their behavior.

## Surfaces

| Surface | Role |
|---|---|
| uv | Resolves Python dependencies and commands |
| npm/Vite | Resolves frontend dependencies and commands |
| mise | Selects Node for this current worktree |

## See

- Python manifest: [pyproject.toml](../../../pyproject.toml)
- Frontend manifest: [frontend/package.json](../../../frontend/package.json)
- Startup commands: [README.md](../../../README.md)
