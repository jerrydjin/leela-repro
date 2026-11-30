# Upstream pin

| Field | Value |
| --- | --- |
| Repository | [hartigel/leela-logit-lens](https://github.com/hartigel/leela-logit-lens) |
| License | GPLv3 (see `upstream/LICENSE`) |
| Pinned commit | `e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f` |
| Submodule path | `upstream/` |
| Paper | arXiv [2508.21380](https://arxiv.org/abs/2508.21380) |
| Figshare | [10.6084/m9.figshare.29959928](https://doi.org/10.6084/m9.figshare.29959928) |

This reproduction vendors upstream as a git submodule. GPLv3 obligations: source remains available via this repo and the upstream remote; modifications to upstream code live only in our harness (`src/leela_repro/`, `scripts/`) unless we contribute patches back.

To refresh the submodule to this pin:

```bash
git submodule update --init upstream
cd upstream && git checkout e5b481652cabd75c8bd1ad49b185aa99ccb5cf7f
```