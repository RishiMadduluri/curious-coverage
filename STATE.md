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

**Update 3:00 AM ET.**
- First comparison complete, 6 seeds each (runs/first locally, `results` branch): curious minus uniform area -0.014 [-0.063, +0.035], final +0.010 [-0.053, +0.074]; curious minus random area +0.011 [-0.024, +0.047]. A tie. Ends: curious .311, uniform .301, random .267. Demonstrator 288/378 = .76.
- Ceiling: 100 demonstrator lessons -> exam .474 after 1000 steps, .460 after 3000, .534 after 6000. Lessons were the bottleneck, and more training steps may help too.
- `scripts/analyze.py runs/first` runs slowly on the Mac (log: runs/first.log); if unfinished, run it in an HPC3 job.
- Test renders are good (1080p, 96 samples, about 10 s a frame on an A30). Use ffmpeg/8.0.1 on HPC3: ffmpeg/6.1 corrupts the colours. The hero shot crops the top of the arm; pull the camera back.

**Update 3:15 AM ET.**
- Pilots (seed 99, self-placed): exam .10 -> .33 after one round (300 episodes), .455 curious / .474 uniform after four. Placing works 143/200, aimed pickup 115/143. The method is a big gain over blind practice; curious is NOT ahead of uniform in the pilots.
- Ceiling: 1000 lessons -> .52 / .65 / .70 after 1000 / 3000 / 6000 steps.
- First comparison calibration: our map Brier .126, plain GP .132, always-average .167 (162 maps). results/summary.json holds the first comparison.
- `cc_pilot4` (code_v3, tuning seeds 97-99): uniform, curious kappa 0, gap (sample in proportion to "fails now x lesson works"), curious. If one rule clearly beats uniform here, pre-register it and test on NEW seeds (30-39); never swap it into the running comparison (seeds 20-29).
