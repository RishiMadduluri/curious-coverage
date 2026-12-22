#!/bin/bash
# Put finished runs' small result files on the private "results" branch (git only; nothing is copied through the login node).
set -e; P=/pub/$USER/curious-coverage; cd $P
[ -d results ] || { git clone -q --no-checkout $(git -C code remote get-url origin) results; cd results; git ls-remote --exit-code origin results >/dev/null 2>&1 && git checkout -q results || { git checkout -q --orphan results; git rm -rfq --cached . 2>/dev/null || true; }; cd ..; }
cd results; for d in $P/runs/*_s[0-9] $P/runs/*_s[0-9][0-9] $P/runs/pilot[34]_*; do [ -f $d/policy.pt ] && { mkdir -p $(basename $d); cp -u $d/run.json $(basename $d)/; }; done; [ -f $P/runs/reference.json ] && cp -u $P/runs/reference.json .
git add -A; git diff --cached --quiet && { echo "nothing new"; exit 0; }
git -c user.name="$1" -c user.email="$2" commit -qm "Finished runs"; git push -q origin results; echo "pushed: $(ls -d */ | wc -l) runs"
