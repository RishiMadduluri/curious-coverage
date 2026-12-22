#!/bin/bash
#SBATCH -J cc_pilot
#SBATCH -p free-gpu
#SBATCH --gres=gpu:A30:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=48G
#SBATCH -t 01:30:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x.out
# engine checks, base policy on the grid, how often variation rescues a failure, and three learning rates
. /pub/$USER/curious-coverage/code/cluster/env.sh
python scripts/check_policy.py; python scripts/pilot_base.py
for lr in 1e-5 3e-5 1e-4; do python -m cc.loop --name pilot_lr$lr --arm uniform --lr $lr --rounds 2 --seed 99 --out $P/runs --workers 11 2>&1 | grep --line-buffered -v "^WARNING\|^INFO"; done
