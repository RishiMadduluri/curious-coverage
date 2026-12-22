#!/bin/bash
#SBATCH -J long
#SBATCH -p free-gpu
#SBATCH --gres=gpu:A30:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=80G
#SBATCH -t 12:00:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x_%a.out
#SBATCH --open-mode=append
# Follow-up in docs/PLAN.md. A preempted run resumes from its last finished round when resubmitted.   sbatch -J long_curious --array=10-15%3 cluster/long.sh --arm curious
. /pub/$USER/curious-coverage/code/cluster/env.sh; cd $P/code_long; export OMP_NUM_THREADS=12
N=${SLURM_JOB_NAME}_s$SLURM_ARRAY_TASK_ID; [ -f $P/runs/$N/policy.pt ] && { echo "$N already finished"; exit 0; }
echo "=== $(date) $N on $(hostname) commit $(git rev-parse --short HEAD)"; set -o pipefail
python -m cc.loop --name $N --seed $SLURM_ARRAY_TASK_ID --out $P/runs --workers 11 --lr 1e-4 --rounds 20 --resume "$@" 2>&1 | grep --line-buffered -v "^WARNING\|^INFO"
