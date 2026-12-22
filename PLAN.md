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

**Change after the engine pilot, before any comparison run (2026-12-21).** The starting policy solved 3 of 60 random starts and a varied attempt worked 1.7% of the time, so the budget is now 10 rounds x 300 episodes with up to 6 attempts per start (was 8 x 100 and 4). The stand-in demonstrator solved 45 of 60 random starts, so 100% is not reachable for a method that learns from it; its score on the exam grid is reported as a reference line.

**Follow-up, written 2026-12-22 after an interim look at the main comparison (seeds 0, 1, 2, 4), before any follow-up run.** The interim look showed no clear difference on the primary outcome (curious minus uniform -0.4 points, 95% interval -3.1 to +2.3), but curious was still climbing at the end while uniform was flattening, and it did better on the far side of the table (y >= 0.05 m). Those two observations came from looking at the data, so they are tested on new seeds:
- **Runs:** curious and uniform, seeds 10-15, 20 rounds x 300 episodes, everything else unchanged. (The code gains resume-after-preemption and a faster solver; the map's predictions agree with the old code to 4e-6.)
- **Primary:** final exam success after 6,000 episodes, curious minus uniform, paired by seed, 95% t interval. **Secondary:** area under the curve; final success on exam cells with y >= 0.05.
- The main comparison above keeps its own primary outcome and is reported whatever this shows.

**Second comparison: self-placed practice (written 2026-12-22, before any pilot or comparison result with this method).** The first comparison's interim tie led to a diagnosis: once lifted, the brick reaches the bowl 78-88% of the time, but only 7% of varied attempts lift it, and they use 71% of practice. The change: the arm now places the brick itself. It takes the brick from an easy demo spot (dropped there with 3 mm / 3 degree error it is not told about), runs a pickup backwards to set it down at the chosen place, and aims the next pickup from the pose it remembers letting go at. It is never given the true resting pose.
- **Cost:** a placement is one episode, whether or not it works, and the attempt that follows is another; so 300 episodes a round are 30 probes (the policy tries alone, same starts rule for every arm; these teach the map) and 120 lessons.
- **Runs:** curious, uniform, random; seeds 20-29; 10 rounds x 300 episodes. Same exam. Only the choice of lesson places differs between arms.
- **Tuning:** seed 99 only. Training steps per round (400 or 1200) = whichever uniform pilot ends with the better exam. Gate: the comparison runs only if that pilot reaches 35% after 6 rounds.
- **Primary:** area under the coverage curve, curious minus uniform and curious minus random, paired by seed, 95% t intervals. **Secondary:** final exam success; calibration.
- The first comparison is reported as it came out. The longer follow-up of the old method (seeds 10-15) is on hold, not run.
- Known simplifications: the easy-spot pickup replays a demo; a placement that fails or tips the brick is detected from the simulator state and skipped (still charged).

**Follow-ups to the second comparison (written 2026-12-22, 7 AM ET, after seeing the second comparison and before any of these runs).** The second comparison came out as: self-placed practice takes the exam from 10% to 63-65% in all three arms; curious minus uniform area -1.0 points [-2.7, +0.8]; curious minus random +0.5 [-1.1, +2.0]. Choosing places did not help. Tuning runs (seeds 97-99) found no other choosing rule that clearly beats uniform, so none is taken forward.
- **Matched control.** The blind-practice comparison used 400 training steps a round and the self-placed one 1200, so the two cannot be compared directly. New runs: blind uniform practice, 1200 steps, seeds 20-25, 10 rounds x 300, against the self-placed uniform runs with the same seeds. Primary: final exam success, self-placed minus blind, paired, 95% t interval.
- **Longer budget.** Self-placed, uniform and curious, seeds 40-44, 30 rounds x 300 (9,000 episodes). Question: does it approach the demonstrator's 76%, and does curious pull ahead late? Primary: final exam success, reported per arm and paired.
- **Demo requests with self-placed practice.** Curious plus one demo a round where the robot is stuck, against curious plus one demo a round at a random place; seeds 20-24. Primary: final exam success, paired. The request rule may never fire if lessons work everywhere; if so, that is reported.
- **Exploratory, not pre-registered:** whether the map's confidence picks out the starts the policy will solve (exam success in the most and least trusted quarter of cells).

## Outcome note on demo requests (2026-12-22, written after seeing four of five seeds)
Every request landed 33-35 cm from the base, where the simulated demonstrator fails (exam: 100% up to 29 cm, 57% at 32 cm, 0% at 35 cm). No requested demo was delivered, so `placed_ask` is in effect curious practice without demos, and `placed_ask` minus `placed_rdemo` does not test asking. It stays in `results/followups.json` and is not presented as a test of asking. The table of success by distance is exploratory.
