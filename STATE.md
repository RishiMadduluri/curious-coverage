# Where things stand (2026-12-22, 2:40 AM ET)
**Finding so far.** Blind self-practice: 10% -> about 30%; curious vs uniform is a tie (interim). Bottleneck is aim. Fix: self-placed practice (`--practice placed`), 11 of 16 end to end in a small local test vs 5% for blind tries.

**On HPC3** (`/pub/$USER/curious-coverage`; code = first comparison, code_long = pilots, code_v2 = second comparison)
- Seeds curious 3, uniform 5, random 3 finish the first comparison; curious_ask / curious_random = demo requests; uncertain / failure = ablations (low priority).
- `cc_ceiling` = how far many good lessons take the policy; `cc_pilot3` = new method on seed 99 (0 curious 400, 1 uniform 400, 2 curious 1200, 3 uniform 1200 steps).
- `placed_curious|uniform|random` seeds 20-29 start by themselves if the pilots pass the gate in PLAN.md, with two resume passes for preempted runs.
- Blender 5.3.1 is in bpy_env; `cc_filmtest` renders three test stills into film/.

**Next**
1. `bash code/cluster/publish.sh "<name>" "<email>"` on HPC3 (adapt its glob if needed), fetch the `results` branch, extract to runs/hpc, run scripts/analyze.py (must learn to keep the two comparisons apart: args.practice, seeds 20-29).
2. If the gate failed or the pilots are weak: read cc_ceiling first, it says whether lessons or learning is the limit.
3. Film: textures + export + studio on HPC3, bring only the final video back through git. Show placing backwards, then the aimed pickup, with the map filling in.
4. Page (site/build.py, template ready), README, read arXiv 2607.13455, 2303.01488, 2603.11811, 2612.08215 before claiming novelty.
Rules: no file copies through the HPC3 login node, no Duo prompts, nothing public, commits as Rishi only, Mac load light.
