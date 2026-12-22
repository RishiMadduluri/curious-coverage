#!/bin/bash
#SBATCH -p free-gpu
#SBATCH --gres=gpu:A30:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH -t 02:00:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x_%a.out
#SBATCH --open-mode=append
#SBATCH --requeue
# sbatch -J cc_shots film.sh shots <run>    then    sbatch -J cc_render --array=0-11 film.sh render [stills]    then    sbatch -J cc_clips film.sh clips
. /pub/$USER/curious-coverage/code/cluster/env.sh; cd $P/code_film; set -e; F=$P/film/v1; mkdir -p $F/f
if [ $1 = shots ]; then python film/shots.py $P/runs/$2 $F 2>&1 | grep -v "^WARNING\|^INFO"
elif [ $1 = ink ]; then rm -f $F/ink/ink_*.png; python film/textures.py $P/runs/$2/run.json $F/ink 50
elif [ $1 = render ]; then
  export PART=$SLURM_ARRAY_TASK_ID PARTS=$SLURM_ARRAY_TASK_COUNT; mkdir -p $F/lesson $F/last; cp -u $F/ink/ink_0049.png $F/lesson/;   # the map as it stood before the round of the lesson shown
  cp -u $(ls $F/ink/ink_*.png | tail -1) $F/last/
  B="$P/bpy_env/bin/python film/studio.py --"; O=$F/f; ST=1; [ "$2" = stills ] && { O=$F/s; mkdir -p $O; ST=60; }
  r() { $B $F/$1.npz $([ $2 = - ] && echo - || echo $F/$2) $O/${6:-$1} $3 0 9999 $ST $4 $5 | grep -i "error" || true; echo "${6:-$1} $(ls $O/${6:-$1}_*.png | wc -l) $(date)"; }
  r place lesson low 72 100; r aimed lesson low 72 100; r lapse ink top 72 100
  for j in 0 1 2 3; do r before$j - quad 72 50; r after$j last quad 72 50; done; r after0 last hero 72 100 hero
else
  module load ffmpeg/8.0.1; mkdir -p $F/clips; for s in hero place aimed lapse before0 before1 before2 before3 after0 after1 after2 after3; do ffmpeg -y -loglevel error -framerate 30 -i $F/f/${s}_%04d.png -c:v libx264 -crf 15 -preset slow -pix_fmt yuv420p $F/clips/$s.mp4; done; ls -la $F/clips
fi
