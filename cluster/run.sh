#!/bin/bash
#SBATCH -J cc_run
#SBATCH -p free-gpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=48G
#SBATCH -t 08:00:00
#SBATCH --requeue
#SBATCH -o /pub/%u/curious-coverage/logs/%x_%a.out
#SBATCH --open-mode=append
# sbatch -J curious --array=0-5%2 cluster/run.sh --arm curious        (array index = seed; finished seeds are skipped)
. /pub/$USER/curious-coverage/code/cluster/env.sh
N=${SLURM_JOB_NAME}_s$SLURM_ARRAY_TASK_ID; [ -f $P/runs/$N/policy.pt ] && { echo "$N already finished"; exit 0; }
echo "=== $(date) $N on $(hostname) commit $(git rev-parse --short HEAD)"
python -m cc.loop --name $N --seed $SLURM_ARRAY_TASK_ID --out $P/runs --workers 11 "$@" 2>&1 | grep --line-buffered -v "^WARNING\|^INFO"
