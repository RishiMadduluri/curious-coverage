# Curious Coverage: Practice Through Exploration

![A simulated robot arm misses four starts, sets up its own practice, then solves the same four](media/short.gif)

**[Watch the full film (1 minute)](media/film.mp4)**

A robot arm that sets up its own practice. It starts with a policy trained on 50 real demos in one patch of table, places the brick somewhere new by itself, remembers where it let go, and practices picking it up from there. It also keeps a map of where it expects to succeed and how sure it is.

**Everything here is simulation**, in a MuJoCo twin fitted to one real SO-101 arm. Nothing has been tried on the real arm yet.

## Main takeaways

- **Setting up its own practice works.** The arm goes from solving 10% of unseen starts to about 64% in 3,000 practice episodes, with no new demos. Blind practice with the same training reaches 32%. With 9,000 episodes on an even sweep it reaches 74%, close to the 76% of the demonstrator its lessons come from.
- **Where it practices mattered less than how.** Letting the map choose the places tied with an even sweep and with random places. The likely reason is that lessons work about equally well almost everywhere the arm can reach, so there was little to choose between. [More on why](#why-choosing-places-made-no-difference).
- **The map knows what the arm can do.** The arm solves 79% of the quarter of starts the map trusts most, and 34% of the quarter it trusts least.
- **It found where its teacher stops.** When stuck, the arm asked for demos only at the far edge of the table, where the simulated demonstrator fails too. Practice still took the farthest row from 0% to 26%.

## How it works

1. The arm picks the brick up from an easy spot near the demos and plays a pickup backwards to set it down somewhere new.
2. It remembers where it let go, so it knows where to aim the next pickup.
3. If that pickup works, its camera images become a training example for the policy (ACT).
4. A Gaussian process turns the arm's own test attempts into a map of expected success over brick position, rotation and light.

![The arm's map of itself filling in over 3,000 practice episodes](media/map.gif)

*Blue: expects to succeed. Gray dots: unsure. Green: a lesson that worked. Both clips on this page are sped up.*

## Results

The exam is 378 fixed starts across brick position, rotation and light. No method practices on them or sees them. Shaded bands and brackets are 95% intervals over seeds.

![Self-placed practice reaches 65% of unseen starts, blind practice 32%](media/self_placed_vs_blind.png)

Blind practice tries shifted versions of the policy's own plan, and 5% of those tries work. A brick the arm placed itself is easy to aim at: placing works 69% of the time, and the pickup after it 83%.

![Curious, even sweep and random practice end at 63%, 65% and 65%](media/choosing_places.png)

Choosing places by expected gain tied with both alternatives in two separate comparisons. None of the other choosing rules tried on tuning seeds beat an even sweep.

### Why choosing places made no difference

- **There was little to choose between.** Up to 32 cm from the base, 71% to 76% of lessons worked, wherever they were. A smart choice pays off when some places teach much more than others.
- **Curiosity spent more on the hardest edge.** It put 28% of its lessons beyond 32 cm, against 20% for the other two, and only about 4% of lessons work out there. It ended each run with about 640 successful lessons, against about 710.

This is the most likely explanation from the logs, worked out after seeing the results. It has not been tested on its own.

![Success by distance for the demonstrator and the arm, and by how much the map trusts a start](media/distance_and_trust.png)

These last two charts are exploratory: the splits were chosen after seeing results.

### All the numbers

<!-- results -->
| | Practice episodes | Exam success | Seeds |
|---|---|---|---|
| Starting policy | 0 | 10% [10, 10] | 10 |
| Blind practice, even sweep, same training steps | 3,000 | 32% [25, 39] | 6 |
| Self-placed practice, even sweep | 3,000 | 65% [63, 66] | 10 |
| Self-placed practice, random places | 3,000 | 65% [62, 67] | 10 |
| Self-placed practice, curious | 3,000 | 63% [61, 65] | 10 |
| Self-placed practice, even sweep, longer | 9,000 | 74% [73, 76] | 5 |
| Self-placed practice, curious, longer | 9,000 | 73% [70, 76] | 4 |

The demonstrator the lessons are bent from solves 76% of the same exam.

| Comparison, paired by seed | Difference | Seeds |
|---|---|---|
| Self-placed minus blind, final (matched control) | +32.8 points [+25.1, +40.6] | 6 |
| Curious minus even sweep, area under the curve (primary) | -1.0 points [-2.7, +0.8] | 10 |
| Curious minus random, area under the curve (primary) | +0.5 points [-1.1, +2.0] | 10 |
| Curious minus even sweep, final, longer budget | -1.8 points [-5.0, +1.4] | 4 |
| First comparison (blind practice): curious minus even sweep, area | -1.4 points [-6.3, +3.5] | 6 |

By distance from the arm's base (exploratory, three self-placed arms pooled):

| | 19 cm | 22 cm | 25 cm | 29 cm | 32 cm | 35 cm |
|---|---|---|---|---|---|---|
| Demonstrator | 100% | 100% | 100% | 100% | 57% | 0% |
| Starting policy | 0% | 11% | 16% | 23% | 10% | 0% |
| After 3,000 episodes | 76% | 78% | 74% | 63% | 67% | 26% |

**Demo requests: no answer yet.** Over 5 runs the arm asked for a demo 44 times, always at the far edge of the table, and the simulated demonstrator failed at every one of those places. No requested demo was delivered (35 of 50 at random places were), so the planned comparison does not test whether asking helps, and its difference is not reported as a result. The numbers are in `results/followups.json`.
<!-- /results -->

## Simplifications to know about

- Each lesson begins with the brick at a spot from the demos, with 3 mm / 3 degrees of error the arm is not told about.
- Placing and practice pickups are the demos' own motions, bent to the new spot by inverse kinematics. The policy then learns from the camera images of the pickups that worked.
- A failed or tipped placement is detected from the simulator state and skipped (it still costs an episode). A real desk would need a camera check.
- Resets are free in simulation, and the task is one brick and one bowl.

## Run it

```bash
python -m cc.loop --practice placed --arm uniform --steps 1200 --lr 1e-4 --seed 20     # one run, roughly half an hour on an A30
python scripts/analyze.py runs/second results/second.json                              # one comparison
python scripts/followups.py runs/hpc                                                   # control, longer budget, demo requests
python scripts/figures.py && python scripts/readme.py                                  # the charts and tables above
```

`cc/` holds the loop, map, policy and simulator wrapper; `film/` the Blender shots and the cut; `cluster/` the HPC jobs; `base/` a frozen copy of the parts of `so101-sim2real` it builds on.

## Related work and inspirations

[Reverse to Advance](https://arxiv.org/abs/2607.13455) learns hard skills from reversed easy ones. [MEDAL++](https://arxiv.org/abs/2303.01488) and [RADAR](https://arxiv.org/abs/2603.11811) let robots reset their own scene. [AIMS-VLA](https://arxiv.org/abs/2612.08215) uses a Gaussian process to choose where to try next, for a frozen policy.

Built with the `robotstudio_so101` model from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie), ACT in [LeRobot](https://github.com/huggingface/lerobot), and [Blender](https://www.blender.org).

All visuals and parts of the code were made with the help of Claude.
