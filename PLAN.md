# Analysis plan (written 2026-12-21, before any full run)

**Question.** Starting from Rishi's ACT policy and a handful of his demos, does choosing practice starts by expected coverage gain raise success across the whole task space faster than uniform or random practice, for the same number of practice episodes?

- **Everything is simulation** (MuJoCo twin of the real SO-101).
- **Exam:** a fixed grid of 378 starts (6 x 7 positions, 3 rotations, 3 light levels). No method ever sees its results, and nobody practises on it on purpose. Success = at the last step the brick is in the bowl and the gripper is not touching it.
- **Arms:** curious (expected gain), uniform (even Sobol sweep), random. Ablations: uncertain (information gain only), failure (practise where success looks least likely).
- **Same for every arm:** starting policy, seed demos, practice episodes per round, attempts per start, how actions are varied, training steps, learning rate, exam.
- **Primary outcome:** mean exam success over the practice budget (area under the coverage curve), curious minus uniform and curious minus random, paired by seed. **Secondary:** final exam success; success on cells far from the demos; calibration (Brier, log loss) of our map vs a plain GP.
- **Intervals:** 95% t intervals over seeds (the unit of replication is the seed, not the episode).
- **Tuning:** the learning rate is picked on uniform practice with seed 99, which is not used in the comparison.
- **Demo requests** are a separate comparison: ask where stuck vs the same number of demos at random places. In the twin a "demo" is one of Rishi's real demos bent to the new start by inverse kinematics; it uses the true brick position, as a person's eyes would.
- If curious does not win, that is the result we report.
