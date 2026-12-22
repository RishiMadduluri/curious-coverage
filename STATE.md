# Where things stand (2026-12-22, noon ET)
**Finished:** film (`site/film.mp4`), page (`site/index.html`), README. All results are simulation.
1. Self-placed practice: exam 10% -> 63-65% in 3,000 episodes (10 seeds each); blind practice with the same training 32% (6 seeds); demonstrator 76%.
2. Curiosity ties with an even sweep and with random places, in both comparisons.
3. Demo requests: every request was at the far edge, where the simulated demonstrator fails too, so none was delivered. `placed_ask` against `placed_rdemo` does not test asking (note in PLAN.md).

**Left:** the last longer runs (`plong_curious` 41-44) and `placed_ask` 23, `placed_rdemo` 20. When they finish:
1. On HPC3: `cd code_film; bash cluster/publish.sh "<name>" "<email>"`. Then here: `git fetch -q origin results; git archive origin/results | tar x -C runs/hpc`.
2. `scripts/followups.py runs/hpc`, `scripts/readme.py`, `site/build.py runs/hpc/placed_curious_s27/run.json site/index.html film.mp4`. The long-run sentence and rows appear by themselves.
3. Look at the page, commit, push.

Rules: no file copies through the HPC3 login node, no Duo prompts, nothing public, commits as Rishi only, Mac load light.
