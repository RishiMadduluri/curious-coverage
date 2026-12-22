"""Rendered frames -> one clean H.264 clip per shot.  encode.py <frames dir> <clips dir>     (PyAV, because HPC3's ffmpeg has no x264)"""
import sys, glob, os, av, cv2
from multiprocessing import Pool
def one(s):
    with av.open(f"{sys.argv[2]}/{s}.mp4", "w") as c:
        v = c.add_stream("libx264", rate=30); v.pix_fmt = "yuv420p"; v.options = dict(crf="15", preset="slow"); F = sorted(glob.glob(f"{sys.argv[1]}/{s}_*.png"))
        for i, p in enumerate(F):
            im = cv2.imread(p)[..., ::-1]; v.height, v.width = im.shape[:2]; [c.mux(q) for q in v.encode(av.VideoFrame.from_ndarray(im.copy(), "rgb24"))]
        [c.mux(q) for q in v.encode()]
    return s, len(F)
if __name__ == "__main__":
    os.makedirs(sys.argv[2], exist_ok=True)
    with Pool(8) as q: print(q.map(one, sorted({os.path.basename(p).rsplit("_", 1)[0] for p in glob.glob(sys.argv[1] + "/*.png")})))
