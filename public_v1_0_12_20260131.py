
import warnings; warnings.filterwarnings('ignore')
import cv2 as cv
import numpy as np
import os
from datetime import datetime as systime

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def cmp_deg(V1,V2): # compute: vector 1 & vector 2
    v_dot=np.einsum('ij,ij->i',V1,V2) # Efficient row-wise dot product
    v1=np.linalg.norm(V1,axis=1)
    v2=np.linalg.norm(V2,axis=1)
    with np.errstate(divide='ignore',invalid='ignore'):
        deg_cos=np.where((v1*v2)==0,1.0,v_dot/(v1*v2))
    deg_cos=np.clip(deg_cos,-1.0,1.0)
    deg=np.degrees(np.arccos(deg_cos))  # Convert from radians to degrees
    deg=np.round(deg,3)
    return deg

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def cmp_dict(OLD,NEW): # compare
    for PLATFORM,CAM in OLD.items():
        if PLATFORM not in NEW: return False
        if set(CAM)!=set(NEW[PLATFORM]): return False
    for PLATFORM in NEW:
        if PLATFORM not in OLD: return False
    return True

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def dstamp(): # day or date stamp for file naming
    date=systime.now()
    time=f'{date.year:04d}{date.month:02d}{date.day:02d}'
    return time

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def get_file_list(file_path):
    dir_list=os.listdir(file_path)
    if not dir_list: return
    else:
        dir_list=sorted(os.listdir(file_path))
        return dir_list

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def init_class(OBJECT):
    attrs=[attr for attr in dir(OBJECT) 
           if not attr.startswith('__') 
           and not callable(getattr(OBJECT,attr,None))]
    for attr in attrs:
        try: val=getattr(OBJECT,attr)
        except AttributeError: continue
        if val is None:
            setattr(OBJECT,attr,[])
            continue
        elif hasattr(val,'__dict__'):
            init_class(val)
            continue

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def plot(OBJ,WinName=' ',mnt=None): # rely on lib screeninfo and cv2
    try:
        from screeninfo import get_monitors as monitor
        mnt=monitor()
    except Exception: return
    if mnt:
        cv.namedWindow(WinName,cv.WINDOW_GUI_NORMAL)
        cv.imshow(WinName,OBJ)
        mini=min(mnt,key=lambda m:m.width_mm*m.height_mm,default=None)
        hi,wi=OBJ.shape[:2] # i=image
        wm,hm=mini.width,mini.height
        margin=max(wm,hm)/10
        scale=min((wm-margin*2)/wi,(hm-margin*2)/hi)
        w,h=int(wi*scale),int(hi*scale)
        x,y=int(margin/2),(hm-h)//2
        cv.resizeWindow(WinName,w,h)
        cv.moveWindow(WinName,x,y)
    return

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def subplot(OBJECT,WinName=' '):
    obj=OBJECT
    if isinstance(np.sqrt(len(obj)),float) and np.sqrt(len(obj)).is_integer():
        rows=int(np.sqrt(len(obj)))
        cols=int(np.sqrt(len(obj)))
    elif isinstance(np.sqrt(len(obj)),int):
        rows=np.sqrt(len(obj))
        cols=np.sqrt(len(obj))
    else:
        def isprime(n):
            if n<=1: return False
            for i in range(2,int(n**0.5)+1):
                if n%i==0: return False
            return True
        if not isprime(len(obj)):
            for i in range(2,int(np.sqrt(len(obj)))+1):
                if len(obj)%i==0.0:
                    rows=int(i)
                    cols=int(len(obj)/i)
            if np.mean([rows,cols])>np.sqrt(len(obj)):
                temp=int(np.sqrt(len(obj)))+1
                rows=int(np.sqrt(len(obj)))
                while temp*rows<len(obj): rows+=1
                if temp>=rows: cols=temp
                else: cols=rows; rows=temp
        else: # when the number of all the image frames is a prime
            temp=int(np.sqrt(len(obj)))+1
            rows=int(np.sqrt(len(obj)))
            while temp*rows<len(obj): rows+=1
            if temp>=rows: cols=temp
            else: cols=rows; rows=temp
    # Standardize all images to 3-channel format
    STD_img=[] # standardized image list
    MAX_FH,MAX_FW=0,0 # F=Frame, H=Height, W=Width
    for img in obj:
        if img.ndim==2:  # Grayscale or binary
            img=cv.cvtColor(img,cv.COLOR_GRAY2BGR)
        elif img.ndim==3 and img.shape[2]==1:  # Single-channel grayscale
            img=cv.cvtColor(img[:,:,0],cv.COLOR_GRAY2BGR)
        STD_img.append(img)
        # changing from max to min will make bigger image(s) lose details.
        MAX_FH=max(MAX_FH,img.shape[0])
        MAX_FW=max(MAX_FW,img.shape[1])
    canvas=np.zeros((rows*MAX_FH,cols*MAX_FW,3),dtype=np.uint8)
    for i,img in enumerate(STD_img):
        row=i//cols
        col=i%cols
        resized_img=cv.resize(img,(MAX_FW,MAX_FH))
        canvas[row*MAX_FH:(row+1)*MAX_FH,col*MAX_FW:(col+1)*MAX_FW]=resized_img
    plot(canvas,WinName)
    return

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def taq(): # time acquisition
    date=systime.now()
    is_apm='AM' if date.hour<12 else 'PM'
    hour=date.hour if 1<=date.hour<=12 else abs(date.hour-12)
    hour=12 if hour==0 else hour
    time=f'{date.year:04d}{date.month:02d}{date.day:02d}{is_apm}{hour:02d}{date.minute:02d}'
    return time

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

def tstamp(): # only time stamp for data recording
    date=systime.now()
    time=f'{date.hour:02d}:{date.minute:02d}:{date.second:02d}'
    return time


