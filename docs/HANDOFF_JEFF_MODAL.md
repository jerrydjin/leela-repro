# Handoff: Modal on Jeff's box

Agent store (readable on Jeff's machine):

- `/cursor/stores/bc-e0d5d348-d74d-513a-aa50-43df7ac09da5/leela-repro-8ce8340.tar.gz`
- `/cursor/stores/bc-e0d5d348-d74d-513a-aa50-43df7ac09da5/MANIFEST.txt`
- `/cursor/stores/bc-e0d5d348-d74d-513a-aa50-43df7ac09da5/leela-repro-8ce8340.tar.gz.sha256`

Extract, `git submodule update --init upstream`, `python3 scripts/fetch_figshare.py`, then Modal per `MANIFEST.txt`.