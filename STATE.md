# Where things stand (2026-12-22, 7:20 AM ET)
**Findings (all simulation).**
1. Second comparison finished, 10 seeds each: self-placed practice takes the exam from 10% to 63-65% in 3,000 episodes (demonstrator 76%). Curious minus uniform area -1.0 points [-2.7, +0.8], curious minus random +0.5 [-1.1, +2.0]: choosing places did not help. No rule tried on tuning seeds beat uniform.
2. First comparison (blind practice): tie, about 30%.
3. The map ranks starts well: most trusted quarter 79%, least 34% (exploratory).

**Running on HPC3** (`main2.sh`, code_v2; three passes each)
- `blind1200` seeds 20-25: matched control. `plong_uniform|curious` seeds 40-44: 30 rounds. `placed_ask|placed_rdemo` seeds 20-24: demo requests.
- `cc_render` (16 parts, then a resume pass) -> `cc_clips` encodes to film/v1/clips.

**To finish**
1. `cluster/sheet.sh clips "<name>" "<email>"` pushes the clips to the `results` branch; fetch, then `film/cut.py <clips> runs/hpc/placed_curious_s27/run.json site/film.mp4 <frames to save>` and look at the saved frames.
2. `publish.sh`, fetch, `scripts/followups.py runs/hpc`, `site/build.py runs/hpc/placed_curious_s27/run.json site/index.html film.mp4` (wording follows the results), fill the results block in README.md.
3. A self-placed log entry costs two episodes: use `textures.per_round`, never `args.episodes`, to index the log.
Rules: no file copies through the HPC3 login node, no Duo prompts, nothing public, commits as Rishi only, Mac load light. HPC3 login lasts until early afternoon.
