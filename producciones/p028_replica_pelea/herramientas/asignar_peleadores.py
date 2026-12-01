import json, numpy as np, cv2
M=json.load(open('/home/user/ref_work/pose/pose_multi.json'))
def col(img,p):
    h,w=img.shape[:2]; n=p['img'][0]; l=p['img'][7]; r=p['img'][8]
    cx,cy=n[0]*w,n[1]*h; sz=max(abs(l[0]-r[0])*w,40)*1.6
    y0=int(max(cy-sz*1.1,0)); y1=int(max(cy-sz*0.1,1)); x0=int(max(cx-sz,0)); x1=int(min(cx+sz,w))
    roi=img[y0:y1,x0:x1]
    if roi.size==0: return 0,0
    hsv=cv2.cvtColor(roi,cv2.COLOR_BGR2HSV); H,S,V=hsv[...,0],hsv[...,1],hsv[...,2]; m=(S>110)&(V>70)
    return int(((H>100)&(H<130)&m).sum()), int((((H<8)|(H>170))&m).sum())
def score(p): v=np.array([q[3] for q in p['img']]); return float(v[[0,11,12,23,24]].mean()+0.3*v.mean())
tracks={'B':[None]*284,'R':[None]*284}
for i,cands in enumerate(M):
    im=cv2.imread(f'/home/user/ref_work/fr_all_{i+1:03d}.jpg'); lst=[]
    for p in cands:
        b,r=col(im,p); tot=b+r
        if tot<150: continue
        lst.append(('B' if b>r else 'R',score(p)*(1 if tot>400 else 0.7),p))
    for k in 'BR':
        c=[x for x in lst if x[0]==k]
        if c: tracks[k][i]=max(c,key=lambda x:x[1])[2]
for k in 'BR': print(k,'cobertura',sum(1 for x in tracks[k] if x),'/284')
json.dump(tracks,open('/home/user/ref_work/pose/tracks.json','w'))
