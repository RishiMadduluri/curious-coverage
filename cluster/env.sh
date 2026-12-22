module load miniconda3/23.5.2
. ~/.mycondainit-23.5.2
conda activate lerobot
export P=/pub/$USER/curious-coverage S=/pub/$USER/so101-sim2real
export HF_HOME=/pub/$USER/hf HF_HUB_OFFLINE=1 MUJOCO_GL=egl MUJOCO_EGL_DEVICE_ID=0 PYTHONPATH=$S/pylibs2 OMP_NUM_THREADS=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
export SO101_DATA=$S/realhf CC_CKPT=/pub/$USER/runs/outputs/train/act_so101_block_in_bowl/checkpoints/last/pretrained_model
cd $P/code; mkdir -p $P/runs $P/logs
