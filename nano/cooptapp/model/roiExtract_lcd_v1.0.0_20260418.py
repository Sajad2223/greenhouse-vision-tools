
import warnings; warnings.filterwarnings('ignore')
import builtins
def clearvar(vars_pres=None):
    preserve=set(dir(builtins))
    if vars_pres: preserve|=set(vars_pres)
    for var in (globals(),locals()):
        for cand in list(var):
            if cand not in preserve and not cand.startswith('_'):
                var.pop(cand,None)
clearvar()
class subcls: pass
import cv2 as cv
import numpy as np; TSP=np.uint8(3)
import random; import shutil; import zipfile
from datetime import datetime as systime
from pathlib import Path

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
name_dataset='train_detect_lcd_r2_v1.0.0_20260418'
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

class File:
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    class Image:
        def __init__(self,):
            self.ext={'.bmp','.jpeg','.jpg','.png','.webp',}
            self.folder=['train','valid',]
            self.name='roi_lcd_'
            date=systime.now()
            date=f'{date.year:04d}{date.month:02d}{date.day:02d}{date.hour:02d}{date.minute:02d}{date.second:02d}'
            self.name+=date
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    def __init__(self,):
        self.img=self.Image()
        self.path=Path(__file__).resolve().parent
        folder=globals().get('name_dataset',None); path=None
        if folder:
            path=self.path/folder
            if path.exists():
                target=['images/train','labels/train',
                        'images/val','labels/val',]; i=None
                for i in range(len(target)):
                    if not (path/target[i]).exists(): break
                if i and (i+1)%2==0:
                    for k in range((i+1)//2):
                        path_img=path/target[2*k]
                        path_lbl=path/target[2*k+1]
                        if 'train' in target[2*k]:
                            path_out=self.path/self.img.name/'train'
                        else:
                            path_out=self.path/self.img.name/'valid'
                        path_out.mkdir(parents=True,exist_ok=True)
                        for file_img in path_img.iterdir():
                            if file_img.suffix.lower() in self.img.ext:
                                file_lbl=path_lbl/(file_img.stem+'.txt')
                                if file_lbl.exists():
                                    img=cv.imread(str(file_img))
                                    if img is not None:
                                        h,w=img.shape[:2]
                                        with open(file_lbl,'r',encoding='utf-8') as f:
                                            for line in f:
                                                line=line.strip()
                                                if line:
                                                    data=line.split()
                                                    if len(data)>=7 and (len(data)-1)%2==0:
                                                        pts=np.array(list(map(float,data[1:])),dtype=float).reshape(-1,2)
                                                        pts[:,0]*=w
                                                        pts[:,1]*=h
                                                        x1=max(0,int(np.floor(np.min(pts[:,0]))))
                                                        y1=max(0,int(np.floor(np.min(pts[:,1]))))
                                                        x2=min(w,int(np.ceil(np.max(pts[:,0]))))
                                                        y2=min(h,int(np.ceil(np.max(pts[:,1]))))
                                                        if x2>x1 and y2>y1:
                                                            cv.imwrite(str(path_out/file_img.name),img[y1:y2,x1:x2])
                                                        break

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

f=File()

