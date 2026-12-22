#!/bin/bash
#SBATCH -J cc_pilot2
#SBATCH -p free-gpu
#SBATCH --gres=gpu:A30:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=48G
#SBATCH -t 01:30:00
#SBATCH --array=0-2
#SBATCH -o /pub/%u/curious-coverage/logs/%x_%a.out
# seed 99 only: learning rates at the full per-round budget (uniform), and a dry run of the curious arm
. /pub/$USER/curious-coverage/code/cluster/env.sh
A=("--arm uniform --lr 3e-5" "--arm uniform --lr 1e-4" "--arm curious --lr 1e-4"); N=(u3e-5 u1e-4 c1e-4)
python -m cc.loop --name pilot2_${N[$SLURM_ARRAY_TASK_ID]} ${A[$SLURM_ARRAY_TASK_ID]} --rounds 4 --seed 99 --out $P/runs --workers 11 2>&1 | grep --line-buffered -v "^WARNING\|^INFO"
