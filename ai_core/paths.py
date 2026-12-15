from functools import lru_cache
from pathlib import Path
ROOT=Path(__file__).resolve().parent/"weights"
def weight_path(name):
    path=ROOT/name
    if not path.exists(): raise FileNotFoundError(path)
    return str(path)

@lru_cache(maxsize=None)
def load_yolo(name):
    # Model nặng được nạp một lần và dùng chung cho mọi phiên thi.
    from ultralytics import YOLO
    return YOLO(weight_path(name), task="detect")

@lru_cache(maxsize=None)
def load_shape_predictor():
    import dlib
    return dlib.shape_predictor(weight_path("shape_predictor_68_face_landmarks.dat"))
