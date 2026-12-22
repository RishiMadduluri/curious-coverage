#!/bin/bash
#SBATCH -J cc_ceiling
#SBATCH -p free-gpu
#SBATCH --gres=gpu:A30:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=90G
#SBATCH -t 02:00:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x_%a.out
. /pub/$USER/curious-coverage/code/cluster/env.sh; cd $P/code_long
python scripts/ceiling.py $SLURM_ARRAY_TASK_ID $P/runs 2>&1 | grep --line-buffered -v "^WARNING\|^INFO"
