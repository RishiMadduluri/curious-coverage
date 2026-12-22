#!/bin/bash
#SBATCH -J cc_bpy
#SBATCH -p free
#SBATCH --cpus-per-task=4
#SBATCH --mem=12G
#SBATCH -t 01:00:00
#SBATCH -o /pub/%u/curious-coverage/logs/%x.out
# Blender as a Python package (Blender Foundation, PyPI) in its own environment
set -e; module load miniconda3/23.5.2; . ~/.mycondainit-23.5.2; P=/pub/$USER/curious-coverage; export CONDA_PKGS_DIRS=$P/tmp/conda PIP_CACHE_DIR=$P/tmp/pip TMPDIR=$P/tmp; mkdir -p $P/tmp
[ -d $P/bpy_env ] || conda create -y -q -p $P/bpy_env -c conda-forge --override-channels python=3.13
$P/bpy_env/bin/python -m pip install -q --only-binary=:all: bpy==5.3.1
$P/bpy_env/bin/python -c "import bpy; print('blender', bpy.app.version_string)"
