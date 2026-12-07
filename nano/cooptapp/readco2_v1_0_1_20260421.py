import cv2 as cv
import numpy as np; TSP=np.uint8(3)
import logging
import torch
# import pytesseract
# pytesseract.pytesseract.tesseract_cmd = r'E:\Development\IDE\env\py\tesseract.exe'
from pathlib import Path
from ultralytics import YOLO as yolo

class Model:
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    class CAM:
        def __init__(self,):
            self.init=False
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    class Demo: # optional: for local validation only
        def __init__(self,mod_t,):
            self.mod=mod_t
            self.ext=['*.bmp','*.jpeg','*.jpg','*.png','*.tif','*.tiff',]
            self.folder='fig'
            self.name=['train_detect_lcd_r1_20260414',
                       'train_detect_lcd_r2_20260414',]
        def DEBUG(self,i):
            path=self.mod.path/self.folder/self.name[i]
            if path.exists():
                img=[]
                for cand in self.ext:
                    img+=list(path.glob(cand))
                img=sorted(img)
                for cand in img:
                    frame=cv.imread(str(cand))
                    if frame is None: continue
                    roi=self.mod.pred(frame)
                    cv.imshow('roi',roi)
                    key=cv.waitKey(0)
                    if key==13: break
                    read=self.mod.readPPM(roi)
                    # print(read)
                    break
            return
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    class File:
        def __init__(self,path_t,):
            self.ext='.pt' # file extension
            self.folder='pt_readco2'
            # self.path=Path(__file__).resolve().parent
            self.name=['roi_lcd',
                       'roi_read',] # this must be in the operational sequencce
            if not (path_t/self.folder).exists():
                self.folder=None
                print('model does not exist')
                return
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    def __init__(self,):
        self.path=Path(__file__).resolve().parent
        self.demo=self.Demo(mod_t=self,)
        self.file=self.File(path_t=self.path,)
        self.conf=[]
        self.round=[] # model executation sequence
        if self.file.folder:
            for cand in self.file.name:
                path=self.path/self.file.folder/f'{cand}{self.file.ext}'
                if path.exists():
                    self.conf.append(float(1/TSP))
                    self.round.append(yolo(path)) # assume all the models are detect, not obb or segmentation
# - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #
    def pred(self,img,):
        for i,cand in enumerate(self.round):
            result=cand(img,conf=self.conf[i],verbose=False)
            if not result: return None
            bb=result[0].boxes
            if bb is None or len(bb)==0: return None
            xyxy=bb.xyxy.detach().cpu().numpy()
            conf=bb.conf.detach().cpu().numpy()
            idx=int(np.argmax(conf))
            img=self.roi_detect(img,xyxy[idx],)
            if img is None: return None
        return img
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    def readPPM(self,img,):
        if len(self.round)==0: return None
        if img is None: return None
        # result=self.round[-1](img,conf=self.conf[-1],verbose=False)
        # if not result: return None
        # bb=result[0].boxes
        # if bb is None or len(bb)==0: return None
        # xyxy=bb.xyxy.detach().cpu().numpy()
        # cls=bb.cls.detach().cpu().numpy().astype(np.int32)
        # conf=bb.conf.detach().cpu().numpy()
        # data=[]
        # for i in range(len(cls)):
        #     x0=xyxy[i][0]
        #     data.append([x0,int(cls[i]),float(conf[i])])
        # data.sort(key=lambda x:x[0])
        # read=''
        # for cand in data: read+=str(cand[1])
        gray = cv.cvtColor(img, cv.COLOR_BGR2GRAY)

        # 二值化（简单粗暴版）
        _, th = cv.threshold(gray, 0, 255, cv.THRESH_BINARY_INV + cv.THRESH_OTSU)

        # 垂直投影
        col_sum = np.sum(th, axis=0)

        digits = []
        in_digit = False
        start = 0
        
        for i, v in enumerate(col_sum):
            if v > 0 and not in_digit:
                in_digit = True
                start = i
            elif v == 0 and in_digit:
                in_digit = False
                end = i
                if end - start > 5:  # 防噪声
                    digits.append(th[:, start:end])
                
# 最后一段
        if in_digit:
            end = len(col_sum)
            if end - start > 5:
                digits.append(th[:, start:end])

        return digits
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    def roi_detect(self,img,bb,): # bb=bounding box, only for yolo detect
        h,w=img.shape[:2]
        x0,y0,xn,yn=bb
        x0=max(0,min(w-1,int(round(x0))))
        y0=max(0,min(h-1,int(round(y0))))
        xn=max(0,min(w,int(round(xn))))
        yn=max(0,min(h,int(round(yn))))
        if xn<=x0 or yn<=y0: return None
        return img[y0:yn,x0:xn].copy()
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

mod=Model()
mod.demo.DEBUG(0)


