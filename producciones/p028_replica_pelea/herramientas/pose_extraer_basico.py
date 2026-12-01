import mediapipe as mp, numpy as np, json, glob, cv2, sys
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
opts = vision.PoseLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/home/user/ref_work/pose/pose_heavy.task'), running_mode=vision.RunningMode.IMAGE, num_poses=2, min_pose_detection_confidence=0.3, min_pose_presence_confidence=0.3, min_tracking_confidence=0.3)
det = vision.PoseLandmarker.create_from_options(opts)
out = []
for f in sorted(glob.glob('/home/user/ref_work/fr_all_*.jpg')):
    img = mp.Image.create_from_file(f); r = det.detect(img); h, w = img.height, img.width
    people = []
    for lm, wl in zip(r.pose_landmarks, r.pose_world_landmarks):
        people.append({'img': [[p.x, p.y, p.z, p.visibility] for p in lm], 'world': [[p.x, p.y, p.z, p.visibility] for p in wl]})
    out.append(people)
json.dump(out, open('/home/user/ref_work/pose/pose_raw.json', 'w'))
print('frames', len(out), 'personas por cuadro:', np.bincount([len(x) for x in out]))
