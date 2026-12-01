import json, os, urllib.request
BASE='/home/user/noche_work/assets/'
def get(url, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst): return
    rq=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'}); open(dst,'wb').write(urllib.request.urlopen(rq).read())
def files(a): return json.load(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/'+a, headers={'User-Agent':'Mozilla/5.0'})))
d=files('dam_road'); get(d['hdri']['2k']['hdr']['url'], BASE+'hdri/dam_road_2k.hdr'); print('hdri ok')
for a,res in (('asphalt_02','2k'),('asphalt_04','1k'),('cliff_side','2k'),('aerial_grass_rock','2k'),('gravel_stones','1k'),('dirt','1k'),('aerial_rocks_02','2k')):
    try:
        f=files(a)
        for k,n in (('Diffuse','diff'),('nor_gl','nor'),('Rough','rough')):
            r=res if res in f[k] else '1k'; get(f[k][r]['jpg']['url'], BASE+f'tex/{a}/{n}.jpg')
        print('tex ok',a)
    except Exception as e: print('tex FALLA',a,e)
for a in ('fir_tree_01','fir_sapling_medium','boulder_01','dead_tree_trunk'):
    try:
        f=files(a)['gltf']['1k']['gltf']; get(f['url'], BASE+f'models/{a}/{a}.gltf')
        for rel,v in f['include'].items(): get(v['url'], BASE+f'models/{a}/'+rel)
        print('model ok',a)
    except Exception as e: print('model FALLA',a,e)
