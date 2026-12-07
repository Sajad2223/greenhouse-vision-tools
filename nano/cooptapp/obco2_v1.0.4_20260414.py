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
import glob; import importlib; import numpy as np; import os
class subcls: pass
TSP=np.uint8(3); tmp=subcls(); tmp.lib=subcls()
tmp.lib.path=os.path.dirname(os.path.abspath(__file__))
tmp.lib.SELF=['public',]
def load_libself(path,pref):
    mods={}
    for cand in pref:
        files=glob.glob(os.path.join(path,f'{cand}_*.py'))
        if not files: continue
        file=max(files,key=os.path.getmtime)
        name=os.path.splitext(os.path.basename(file))[0]
        mod=importlib.import_module(name)
        importlib.reload(mod)
        mods[cand]=mod
        for key in dir(mod):
            if not key.startswith('_'):
                globals()[key]=getattr(mod,key)
    return mods
tmp.mod=load_libself(tmp.lib.path,tmp.lib.SELF)
del tmp
import cv2 as cv
import time
from datetime import datetime as systime
from picamera2 import Picamera2

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

class File:
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    class CAM:
        def __init__(self,file_t,):
            self.f=file_t
            self.fps=np.uint8(15)
            self.frame=[]
            self.pipeline=[Picamera2(),]
            self.pixel=(640,480)
# - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #
            self.fps=min(30,self.fps)
            fps_ms=int(1/self.fps*(1e3)**2)
            for cand in self.pipeline:
                cand.configure(cand.create_video_configuration(
                main={'format':'RGB888','size':self.pixel,},
                controls={'FrameDurationLimits':(fps_ms,fps_ms)},
                buffer_count=TSP,))
                self.frame.append(None)
# - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #
        def ob(self,i=0): # recording, default the first one
            i=int(i)
            if i<0 or i>len(self.pipeline)-1: return
            try:
                self.pipeline[i].start()
                while True:
                    self.frame[i]=self.pipeline[i].capture_array()
                    plot(self.frame[i],f'csi cam{i+1}')
                    key=cv.waitKey(1) & 0xFF
                    if key==13: # press "enter"
                        path=self.f.gptstamp(i)
                        # print(path)
                        cv.imwrite(path,self.frame[i])
                    # if key==ord('q'): break
                    elif key in [8,127]: break # backspace
                # plot(self.frame[i],f'csi cam{i+1}')
                # cv.imshow(f'csi cam{i+1}',self.frame[i])
                # if cv.waitKey(1) & 0xFF==13:
                    # self.pipeline[i].stop()
                    # break
            # try: cv.destroyAllWindows()
            except KeyboardInterrupt:
                print('\nObservation terminated.')
            finally:
                try: self.pipeline[i].stop()
                except Exception: pass
                try: cv.destroyAllWindows()
                except Exception: pass
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    class Data:
        def __init__(self,):
            self.date=None
            self.dt=int(60*(15)) # unit: second
            self.ext='.jpg'
            self.name='co2_ppm'
            self.path=os.path.dirname(os.path.abspath(__file__))
            self.path=os.path.join(self.path,'fig')
            os.makedirs(self.path,exist_ok=True)
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    def __init__(self,):
        # self.cam=self.CAM()
        self.dat=self.Data()
        self.cam=self.CAM(file_t=self)
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    def gptstamp(self,i=0):
        t_t=systime.now()
        date=f'{t_t.year:04d}{t_t.month:02d}{t_t.day:02d}'
        if not self.dat.date==date:
            self.dat.date=date
            os.makedirs(os.path.join(self.dat.path,self.dat.date),exist_ok=True)
        t_hms=f'{t_t.hour:02d}{t_t.minute:02d}{t_t.second:02d}'
        path=os.path.join(self.dat.path,self.dat.date,self.dat.name+f'{i+1}_'+t_hms+self.dat.ext)
        print(f'{self.dat.date}_{t_hms}')
        return path
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    def save(self,i=0):
        i=int(i)
        if i<0 or i>len(self.cam.pipeline)-1: return
        try:
            while True:
                t0=time.perf_counter()
                self.cam.pipeline[i].start()
                time.sleep(0.5) # explosure time
                # t_t=systime.now()
                # date=f'{t_t.year:04d}{t_t.month:02d}{t_t.day:02d}'
                # if not self.dat.date==date:
                    # self.dat.date=date
                    # os.makedirs(os.path.join(self.dat.path,self.dat.date),exist_ok=True)
                # t_hms=f'{t_t.hour:02d}{t_t.minute:02d}{t_t.second:02d}'
                # path=os.path.join(self.dat.path,self.dat.date,self.dat.name+f'{i+1}_'+t_hms+self.dat.ext)
                # print(f'{self.dat.date}_{t_hms}')
                path=self.gptstamp(i)
                self.cam.frame[i]=self.cam.pipeline[i].capture_array()
                self.cam.pipeline[i].stop()
                cv.imwrite(path,self.cam.frame[i])
                dt=self.dat.dt-(time.perf_counter()-t0)
                if dt>0: time.sleep(dt)
        except KeyboardInterrupt:
            try: self.cam.pipeline[i].stop()
            except Exception: pass

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

f=File()
f.cam.ob()
# f.save()


