#!/bin/bash
# README clips from the finished film: gifs.sh media/film.mp4 media    (frame ranges follow the shots in cut.py)
set -e; P="fps=12,scale=800:-1:flags=lanczos"; D="palettegen=max_colors=200:stats_mode=diff[p];[y][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle"
T() { echo "[0:v]trim=start_frame=${1}:end_frame=${2},setpts=(PTS-STARTPTS)/${3}[${4}]"; }
ffmpeg -y -loglevel error -threads 4 -i "$1" -filter_complex "$(T 200 420 2 a);$(T 436 585 2 b);$(T 601 825 2 c);$(T 1337 1560 2 d);[a][b][c][d]concat=n=4,$P,split[x][y];[x]$D" "$2/short.gif"
ffmpeg -y -loglevel error -threads 4 -i "$1" -filter_complex "$(T 837 1325 2.5 a);[a]$P,split[x][y];[x]$D" "$2/map.gif"
