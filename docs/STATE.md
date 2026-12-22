# Where things stand (2026-12-22, 3 PM ET)
**Finished:** README with all results, short clips and charts; film (`media/film.mp4`). The HTML page was removed on request. All results are simulation.
1. Self-placed practice: exam 10% -> 63-65% in 3,000 episodes (10 seeds each); blind practice with the same training 32% (6 seeds); demonstrator 76%.
2. Curiosity ties with an even sweep and with random places, in both comparisons.
3. Demo requests: every request was at the far edge, where the simulated demonstrator fails too, so none was delivered. `placed_ask` against `placed_rdemo` does not test asking (note in PLAN.md).

**Left:** the last longer run, `plong_curious` seed 44 (seed 42 and `placed_rdemo` 20 are in). When it finishes:
1. On HPC3: `cd code_film; bash cluster/publish.sh "<name>" "<email>"`. Then here: `git fetch -q origin results; git archive origin/results | tar x -C runs/hpc`.
2. `scripts/followups.py runs/hpc`, `scripts/figures.py`, `scripts/readme.py`. The long-run rows appear by themselves; check the takeaways still match.
3. Look at the README, commit, push.

Rules: no file copies through the HPC3 login node, no Duo prompts, nothing public, commits as Rishi only, Mac load light.
