#!/bin/bash
#SBATCH -J cc_sheet
#SBATCH -p free
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH -t 00:15:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x.out
# Contact sheet of the test stills, or the finished clips, onto the private results branch.   sheet.sh stills|clips "<name>" "<email>"
. /pub/$USER/curious-coverage/code/cluster/env.sh; F=$P/film/v1; cd $P/results; set -e; git pull -q --ff-only origin results; mkdir -p film
if [ $1 = stills ]; then python - $F/s film/sheet.jpg <<'PY'
import sys, glob, cv2, numpy as np
f = sorted(glob.glob(sys.argv[1] + "/*.png")); I = []
for p in f: i = cv2.resize(cv2.imread(p), (640, 360), interpolation=cv2.INTER_AREA); cv2.putText(i, p.split("/")[-1], (10, 350), 0, .6, (0, 0, 200), 2); I.append(i)
I += [np.full_like(I[0], 255)] * (-len(I) % 4); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(I[k:k + 4]) for k in range(0, len(I), 4)]), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(len(f))
PY
else mkdir -p film/clips; cp $F/clips/*.mp4 film/clips/; fi
git add film; git -c user.name="$2" -c user.email="$3" commit -qm "Film $1"; git push -q origin results; echo pushed
