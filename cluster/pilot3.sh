#!/bin/bash
#SBATCH -J cc_pilot3
#SBATCH -p free-gpu
#SBATCH --gres=gpu:A30:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=90G
#SBATCH -t 04:00:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x_%a.out
# Self-placed practice, seed 99 only (tuning). 0: curious, 400 steps; 1: uniform, 400; 2: curious, 1200; 3: uniform, 1200
. /pub/$USER/curious-coverage/code/cluster/env.sh; cd $P/code_long; export OMP_NUM_THREADS=12
A=(curious uniform curious uniform); S=(400 400 1200 1200); i=$SLURM_ARRAY_TASK_ID
[ $i = 0 ] && python scripts/check_place.py 200 11 2>&1 | grep -v "^WARN\|^INFO"
python -m cc.loop --arm ${A[$i]} --practice placed --steps ${S[$i]} --name pilot3_${A[$i]}_${S[$i]} --seed 99 --rounds 6 --out $P/runs --workers 11 --lr 1e-4 --resume 2>&1 | grep --line-buffered -v "^WARNING\|^INFO"
