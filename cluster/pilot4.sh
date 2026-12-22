#!/bin/bash
#SBATCH -J cc_pilot4
#SBATCH -p free-gpu
#SBATCH --gres=gpu:A30:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=64G
#SBATCH -t 02:00:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x_%a.out
#SBATCH --open-mode=append
# Tuning seeds 97-99 only: which rule for choosing lesson places is worth testing properly?  index = 3 * rule + seed offset
. /pub/$USER/curious-coverage/code/cluster/env.sh; cd $P/code_v3; export OMP_NUM_THREADS=12
i=$SLURM_ARRAY_TASK_ID; R=("--arm uniform" "--arm curious --kappa 0" "--arm gap" "--arm curious"); L=(uniform kappa0 gap curious); k=$((i / 3)); s=$((97 + i % 3))
[ -f $P/runs/pilot4_${L[$k]}_$s/policy.pt ] && exit 0
python -m cc.loop ${R[$k]} --practice placed --steps 400 --name pilot4_${L[$k]}_$s --seed $s --rounds 8 --out $P/runs --workers 11 --lr 1e-4 --resume 2>&1 | grep --line-buffered -v "^WARNING\|^INFO"
