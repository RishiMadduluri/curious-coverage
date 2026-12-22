#!/bin/bash
#SBATCH -J cc_reference
#SBATCH -p free-gpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=32G
#SBATCH -t 01:00:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x.out
. /pub/$USER/curious-coverage/code/cluster/env.sh
python scripts/reference.py $P/runs/reference.json
