#!/bin/bash
#SBATCH -p free-gpu
#SBATCH --gres=gpu:A30:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=64G
#SBATCH -t 08:00:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x_%a.out
#SBATCH --open-mode=append
# Second comparison in docs/PLAN.md; resumes after preemption.   sbatch -J placed_curious --array=20-29%3 cluster/main2.sh --arm curious
. /pub/$USER/curious-coverage/code/cluster/env.sh; cd $P/code_v2; export OMP_NUM_THREADS=12
N=${SLURM_JOB_NAME}_s$SLURM_ARRAY_TASK_ID; [ -f $P/runs/$N/policy.pt ] && { echo "$N already finished"; exit 0; }
ST=$(python - <<PY
import json
f=lambda s:(lambda r:sum(r["exam"][-1])/len(r["exam"][-1]) if len(r["exam"])==7 else exit(1))(json.load(open(f"$P/runs/pilot3_uniform_{s}/run.json")))
e={s:f(s) for s in (400,1200)}; b=max(e,key=e.get); print(b if e[b]>=.35 else "gate")
PY
) || { echo "pilots incomplete"; exit 1; }
[ "$ST" = gate ] && { echo "gate not passed, not running"; exit 0; }
echo "=== steps $ST $(date) $N on $(hostname) commit $(git rev-parse --short HEAD)"
python -m cc.loop --practice placed --steps $ST --name $N --seed $SLURM_ARRAY_TASK_ID --out $P/runs --workers 11 --lr 1e-4 --resume "$@" 2>&1 | grep --line-buffered -v "^WARNING\|^INFO"
