import mediapipe as mp, numpy as np, json, glob, cv2
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
opts = vision.PoseLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/home/user/ref_work/pose/pose_heavy.task'), running_mode=vision.RunningMode.IMAGE, num_poses=1, min_pose_detection_confidence=0.2, min_pose_presence_confidence=0.2, min_tracking_confidence=0.2)
det = vision.PoseLandmarker.create_from_options(opts)
def prep(im):
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB); l,a,b=cv2.split(lab); l=cv2.createCLAHE(3.0,(8,8)).apply(l); im=cv2.cvtColor(cv2.merge([l,a,b]),cv2.COLOR_LAB2BGR)
    g=(np.power(im/255.0,0.65)*255).astype(np.uint8); return g
def run(crop):
    r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(crop,cv2.COLOR_BGR2RGB)))
    if not r.pose_landmarks: return None
    return {'img':[[p.x,p.y,p.z,p.visibility] for p in r.pose_landmarks[0]],'world':[[p.x,p.y,p.z,p.visibility] for p in r.pose_world_landmarks[0]]}
out=[]
for f in sorted(glob.glob('/home/user/ref_work/fr_all_*.jpg')):
    im=prep(cv2.imread(f)); h,w=im.shape[:2]; res=[]
    # ventanas: izquierda, derecha, centro, completa (cada una cuadrada alrededor)
    for name,(x0,x1) in {'full':(0,w),'izq':(0,int(w*0.62)),'der':(int(w*0.38),w),'cen':(int(w*0.2),int(w*0.8))}.items():
        c=im[:,x0:x1]; r=run(c)
        if r:
            cw=x1-x0
            for p in r['img']: p[0]=(p[0]*cw+x0)/w
            res.append({'ventana':name,**r})
    out.append(res)
json.dump(out,open('/home/user/ref_work/pose/pose_multi.json','w'))
import collections
print('cuadros con >=1 detección:',sum(1 for x in out if x),'/',len(out),'| ventanas:',collections.Counter(d['ventana'] for x in out for d in x))
