#!/bin/bash
#SBATCH -J cc_filmtest
#SBATCH -p free-gpu
#SBATCH --gres=gpu:A30:1
#SBATCH --cpus-per-task=6
#SBATCH --mem=24G
#SBATCH -t 00:30:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x.out
# One kept success from a finished run, exported and rendered as three stills with real ink maps
. /pub/$USER/curious-coverage/code/cluster/env.sh; cd $P/code_long; set -e; F=$P/film; mkdir -p $F; R=$P/runs/curious_s1
I=$(python -c "import json;L=json.load(open('$R/run.json'))['log'];print(max((i for i,h in enumerate(L) if h['ok'] and h['x'][1]>.05),key=lambda i:L[i]['round']))"); echo "episode $I"
python film/export.py $R/actions.npz $I $F/test.npz; python film/textures.py $R/run.json $F/ink_s1 1
for s in hero top low; do time $P/bpy_env/bin/python film/studio.py -- $F/test.npz $F/ink_s1 $F/test_$s $s 0 449 200 96 100; done; ls -la $F
