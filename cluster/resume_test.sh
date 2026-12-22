#!/bin/bash
#SBATCH -J cc_resume
#SBATCH -p free-gpu
#SBATCH --gres=gpu:A30:1
#SBATCH --cpus-per-task=12
#SBATCH --mem=48G
#SBATCH -t 00:30:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x.out
# Stop after 2 rounds, start again asking for 3: the first two rounds must be kept exactly and the third must run.
. /pub/$USER/curious-coverage/code/cluster/env.sh; cd $P/code_long; export OMP_NUM_THREADS=12; T=$P/runs/resume_test_$SLURM_JOB_ID; set -e
R="python -m cc.loop --name x --seed 98 --out $T --workers 11 --lr 1e-4 --episodes 90 --steps 60 --exam 6 --resume"
$R --rounds 2 | tail -4; cp $T/x/run.json $T/first.json; $R --rounds 3 | tail -4
python -c "import json;a,b=(json.load(open('$T/'+f)) for f in ('first.json','x/run.json'));assert b['exam'][:3]==a['exam'] and len(b['exam'])==4 and b['log'][:len(a['log'])]==a['log'] and b['maps'][:2]==a['maps'];print('resume test passed')"
