# Curious coverage

A simulated SO-101 arm that sets up its own practice. It starts with an ACT policy trained on 50 real demos in one patch of table, places the brick somewhere new by itself, remembers where it let go, and practices picking it up from there. A Gaussian process keeps a map of where the policy should succeed and how sure it is.

**Everything here is simulation** (a MuJoCo twin fitted to one real arm). Nothing has been tried on the real arm yet.

![The arm setting up a lesson](site/poster.jpg)

## Results

Exam: 378 fixed starts across brick position, rotation and light that no method practices on or sees. Intervals are 95% t intervals over seeds.

<!-- results -->
| | Practice episodes | Exam success | Seeds |
|---|---|---|---|
| Starting policy | 0 | 10% [10, 10] | 10 |
| Blind practice, even sweep, same training steps | 3,000 | 32% [25, 39] | 6 |
| Self-placed practice, even sweep | 3,000 | 65% [63, 66] | 10 |
| Self-placed practice, random places | 3,000 | 65% [62, 67] | 10 |
| Self-placed practice, curious | 3,000 | 63% [61, 65] | 10 |

The demonstrator the lessons are bent from solves 76% of the same exam.

| Comparison, paired by seed | Difference |
|---|---|
| Self-placed minus blind, final (matched control) | +32.8 points [+25.1, +40.6] |
| Curious minus even sweep, area under the curve (primary) | -1.0 points [-2.7, +0.8] |
| Curious minus random, area under the curve (primary) | +0.5 points [-1.1, +2.0] |
| First comparison (blind practice): curious minus even sweep, area | -1.4 points [-6.3, +3.5] |

By distance from the arm's base (exploratory, three self-placed arms pooled):

| | 19 cm | 22 cm | 25 cm | 29 cm | 32 cm | 35 cm |
|---|---|---|---|---|---|---|
| Demonstrator | 100% | 100% | 100% | 100% | 57% | 0% |
| Starting policy | 0% | 11% | 16% | 23% | 10% | 0% |
| After 3,000 episodes | 76% | 78% | 74% | 63% | 67% | 26% |

**Demo requests: no answer yet.** Over 4 runs the arm asked for a demo 35 times, always at the far edge of the table, and the simulated demonstrator failed at every one of those places. No requested demo was delivered (25 of 40 at random places were), so the planned comparison does not test whether asking helps, and its difference is not reported as a result. The numbers are in `results/followups.json`.

- **Self-placing is what worked.** Blind practice (shifted versions of the policy's own plan) succeeds 5% of the time. A brick the arm placed itself is easy to aim at, because the arm remembers where it let go.
- **Curiosity did not beat an even sweep.** Choosing lesson places by expected coverage gain was the original idea. It tied with uniform and random practice in two separate comparisons, and none of the other choosing rules tried on tuning seeds beat uniform.
- **The map is still informative.** It ranks the starts the policy will solve well above the ones it will not (exploratory; the split was chosen after seeing results).

[docs/PLAN.md](docs/PLAN.md) has the analysis plan, with every change dated and written before the runs it covers.

## Simplifications to know about

- Each lesson begins with the brick at a spot from the demos, with 3 mm / 3 degrees of error the arm is not told about.
- Placing and practice pickups are the demos' own motions, bent to the new spot by inverse kinematics. The policy then learns from the camera images of the pickups that worked.
- A failed or tipped placement is detected from the simulator state and skipped (it still costs an episode). A real desk would need a camera check.
- Resets are free in simulation.

## Run it

```bash
python -m cc.loop --practice placed --arm uniform --steps 1200 --lr 1e-4 --seed 20     # one run, roughly half an hour on an A30
python scripts/analyze.py runs/second results/second.json                              # one comparison
python scripts/followups.py runs/hpc                                                   # control, longer budget, demo requests
python scripts/readme.py                                                                # the tables above
python site/build.py runs/hpc/placed_curious_s27/run.json site/index.html film.mp4     # the page
```

`cc/` holds the loop, map, policy and simulator wrapper; `film/` the Blender shots; `cluster/` the HPC jobs; `base/` a frozen copy of the parts of `so101-sim2real` it builds on.

## Credits

Demos, arm and direction: Rishi Madduluri. Arm model: `robotstudio_so101` from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie). Policy: ACT in [LeRobot](https://github.com/huggingface/lerobot). Film rendered in [Blender](https://www.blender.org). Code and page written with Claude.

Closest earlier work: [Reverse to Advance](https://arxiv.org/abs/2607.13455) (hard skills from reversed easy ones), [MEDAL++](https://arxiv.org/abs/2303.01488) and [RADAR](https://arxiv.org/abs/2603.11811) (robots that reset their own scene), [AIMS-VLA](https://arxiv.org/abs/2612.08215) (a Gaussian process choosing where to try next for a frozen policy).
