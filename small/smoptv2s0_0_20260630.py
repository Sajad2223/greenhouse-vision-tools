import warnings; warnings.filterwarnings('ignore')
import builtins
def clearvar(vars_pres=None):
    preserve=set(dir(builtins))
    if vars_pres: preserve|=set(vars_pres)
    for var in (globals(),locals()):
        for cand in list(var):
            if cand not in preserve and not cand.startswith('_'):
                var.pop(cand,None)
clearvar(); TSP=int(3)
class subcls: pass
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
DEBUG=[
        # 'calc', # mode='calc', calculate
       ]
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
import sys; from pathlib import Path
import inspect
import numpy as np
import platform
import re
import subprocess
import threading
import time
from datetime import datetime as systime
from datetime import timedelta

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

def timer(unit_t=''):
    date=systime.now()
    H,M,S=date.hour,date.minute,date.second
    t_flag=False
    t_stamp=f'{H:02d}:{M:02d}:{S:02d}'
    if hasattr(unit_t,'__dict__'):
        if hasattr(unit_t,'flag') and hasattr(unit_t,'T'):
            s=np.uint32(3600*H+60*M+S)
            try: # step 1: no false in flag pool, image taking mission completed
                if not np.any(~unit_t.flag):
                    return t_flag,t_stamp,unit_t
                # step 2: find all the time stamps in the pool that have passed
                cand=np.where(unit_t.T[1]<=s)[0]
                if cand.size==0: # mission completed
                    return t_flag,t_stamp,unit_t
                idx=cand[-1] # return the cloest time stamp index
                # step 3: set all the time stamps' flags to true if specific task(s) not executed
                if not unit_t.flag[idx]:
                    unit_t.flag[:idx+1]=True
                    t_flag=True
            except Exception: pass
    else: unit_t=subcls()
    return t_flag,t_stamp,unit_t

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

class Crop:
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class MTPP: # multi threading & parallel processing
        def __init__(self,):
            self.evt=[]
            self.gpt=[]
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def endMTPP(self,crop_t,dev_t,pin_t): # safe quit
            analog_t=pin_t.analog; digital_t=pin_t.digital
            mtpp_t=crop_t.mtpp
            analogWrite=pin_t.dr.analogWrite
            term=dev_t.term.mod or ''
            for cand in mtpp_t.gpt: cand.set()
            for cand in mtpp_t.evt:
                if cand.is_alive(): cand.join()
            for cand in analog_t.light: analogWrite(cand,1)
            if pin_t.init:
                if 'NVIDIA' in term and 'Jetson' in term:
                    for cand in digital_t.light: gpio.output(cand,gpio.LOW)
                    for cand in digital_t.valve: gpio.output(cand,gpio.HIGH)
                    for cand in pin_t.debug[0]: gpio.output(cand,gpio.LOW)
                    gpio.cleanup()
                elif 'Raspberry Pi' in term:
                    for cand in pin_t.digital.light:
                        cand.set_value(0); cand.release()
                    for cand in pin_t.digital.valve:
                        cand.set_value(1); cand.release()
                    for cand in pin_t.debug[0]:
                        cand.set_value(0); cand.release()
                    pin_t.chip.close()
                pin_t.init=False
            for cand in pin_t.debug[1]: analogWrite(cand,0)
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def init_coopt(self,crop_t,dev_t,pin_t,):
            # tbd
            return
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def initMTPP(self,crop_t,dev_t,pin_t,):
            self.gpt.append(threading.Event())
            self.evt.append(threading.Thread(
                target=self.Freset,
                args=(self.gpt[-1],dev_t,),
                daemon=True))
            self.gpt.append(threading.Event())
            self.evt.append(threading.Thread(
                target=self.Fcam,
                args=(self.gpt[-1],dev_t.cam,),
                daemon=True))
            self.gpt.append(threading.Event())
            self.evt.append(threading.Thread(
                target=self.Fnutr,
                args=(self.gpt[-1],dev_t,pin_t,),
                daemon=True))
            self.gpt.append(threading.Event())
            self.evt.append(threading.Thread(
                target=self.Fppfd,
                args=(self.gpt[-1],crop_t,dev_t,pin_t,),
                daemon=True))
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def Fcam(self,gpt_t,cam_t,):
            T=time.perf_counter()
            try:
                while not gpt_t.is_set():
                    try: flag,_,cam_t=timer(cam_t)
                    except Exception: flag=False
                    if flag and cam_t.runfile:
                        try:
                            subprocess.run(
                                [sys.executable,cam_t.runfile,'--caller',
                                 str(Path(__file__).resolve().parent),],
                                timeout=cam_t.freq[0],)
                        except subprocess.TimeoutExpired:
                            print('Image acquisition process frozen, terminated by force.')
                        except Exception: pass
                    T+=cam_t.freq[1]
                    if gpt_t.wait(max(0.0,T-time.perf_counter())): break
            except Exception: pass
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def Fnutr(self,gpt_t,dev_t,pin_t,): # nutrient, in hydroponic system, nutrient+=water
            try:
                valve=tuple((name,obj) 
                            for name,obj in dev_t.act.__dict__.items() 
                            if isinstance(obj,dev_t.act.Valve))
                term=dev_t.term.mod
                digital_t=pin_t.digital
                if 'NVIDIA' in term and 'Jetson' in term:
                    def digitalWrite(i,stat):
                        gpio.output(digital_t.valve[i],gpio.LOW if stat else gpio.HIGH)
                elif 'Raspberry Pi' in term:
                    def digitalWrite(i,stat):
                        digital_t.valve[i].set_value(0 if stat else 1)
                else:
                    def digitalWrite(i,stat): pass
                while not gpt_t.is_set():
                    T=time.perf_counter()
                    for i,(name,valve_t) in enumerate(valve):
                        dT=T%valve_t.T
                        stat=(dT<valve_t.dt)
                        if stat!=valve_t.flag:
                            digitalWrite(i,stat)
                            valve_t.flag=stat
                    if gpt_t.wait(TSP): break # change the inspection freq as required
            except Exception: pass
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def Fppfd(self,gpt_t,crop_t,dev_t,pin_t,):
            T=time.perf_counter()
            self.Frecover(crop_t,dev_t,pin_t,)
            light=tuple((name,getattr(dev_t.act,name)) 
                        for name in dev_t.act.pref 
                        if hasattr(dev_t.act,name) 
                        and isinstance(getattr(dev_t.act,name),dev_t.act.Light))
            adc_t=pin_t.dr.adc[0]
            dt=adc_t.freq[0]
            try:
                while not gpt_t.is_set():
                    crop_t.dat=[]; crop_t.dat.append(timer()[1])
                    crop_t.dat.append(pin_t.ppfdRead())
                    print(f'   Average PPFD: {crop_t.dat[-1]} µmol/m²/s\n') # optional
                    for name,light_t in light:
                        light_t=timer(light_t)[2]
                        if light_t.flag[0]:
                            ppfdWrite=0.0
                            if light_t.dli<crop_t.dli:
                                ppfdWrite=max(0,crop_t.ppfd[1]-crop_t.dat[1])
                            elif light_t.pp<3600*crop_t.pp:
                                ppfdWrite=max(0,crop_t.ppfd[0]-crop_t.dat[1])
                            light_t.ppf[0]=min(ppfdWrite,light_t.ppf[1])
                            light_t.pp+=dt
                        else: light_t.ppf[0]=0.0
                        pwmWrite=dev_t.act.ppfd2pwm(light_t)
                        ddliWrite=crop_t.dat[1]+light_t.ppf[0]
                        ddliWrite=min(ddliWrite,crop_t.ppfd[1])
                        light_t.dli+=ddliWrite*dt
                        light_t.dli=round(light_t.dli,TSP)
                        crop_t.dat.extend([light_t.ppf[0],
                                           light_t.dli,
                                           light_t.pp,])
                        if name=='led_FluenceBioEng_VYPR2P':
                            pin_t.dr.analogWrite(pin_t.analog.light[0],pwmWrite)
                            pin_t.dr.analogWrite(pin_t.analog.light[1],pwmWrite)
                    crop_t.fileWrite(crop_t.dat) # save data into file
                    T+=dt
                    if gpt_t.wait(max(0.0,T-time.perf_counter())): break
            except Exception: pass
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def Frecover(self,crop_t,dev_t,pin_t,):
            func_tmpl_time=dev_t.TMPL_time
            light=tuple((name,getattr(dev_t.act,name)) 
                        for name in dev_t.act.pref 
                        if hasattr(dev_t.act,name) 
                        and isinstance(getattr(dev_t.act,name),dev_t.act.Light))
            adc_t=pin_t.dr.adc[0]
            dt=adc_t.freq[0]
            # step 1: if system has status, do not recover
            for name,light_t in light:
                if getattr(light_t,'dli',0.0)!=0.0: return
                if getattr(light_t,'pp',0.0)!=0.0: return
            # step 2: check today's file
            fname=crop_t.paq()
            # if not os.path.isfile(fname): return
            if not fname.is_file(): return
            try:
                # with open(fname,'r') as f: line=f.readlines()
                with fname.open('r',encoding='utf-8',) as f:
                    line=f.readlines()
            except Exception: return
            ppfd_now=pin_t.ppfdRead()
            for l in reversed(line):
                col=re.split(r'[\t,]+',l.strip())
                if len(col)!=2+3*len(light): continue
                try:
                    t_str=col[0]
                    ppfd_env=float(col[1])
                    ppfd_avg=np.mean([ppfd_env,ppfd_now])
                    ddt=max(0.0,func_tmpl_time(timer()[1])[1]-func_tmpl_time(t_str)[1])
                    for i,(name,light_t) in enumerate(light):
                        ppfd_ai=float(col[2+3*i])
                        dli=float(col[2+3*i+1])
                        pp=float(col[2+3*i+2])
                        if dli>0.0:
                            light_t.dli=dli-(ppfd_env+ppfd_ai)*dt+ppfd_avg*ddt
                            if ppfd_avg>=crop_t.ppfd[0]: light_t.pp=pp-dt+ddt
                            else: light_t.pp=pp-dt
                    break
                except Exception: continue
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def Freset(self,gpt_t,dev_t,):
            try:
                light=tuple(obj for obj in dev_t.act.__dict__.values() 
                            if isinstance(obj,dev_t.act.Light))
                while not gpt_t.is_set():
                    date=[]; date.append(systime.now())
                    date.append(systime.combine(date[-1].date()+ timedelta(days=1),systime.min.time()))
                    dt=(date[1]-date[0]).total_seconds()
                    if gpt_t.wait(dt): break
                    # 1. reset camera flag
                    if hasattr(dev_t,'cam') and hasattr(dev_t.cam,'flag'):
                        dev_t.cam.flag[:]=False
                    # 2. reset led dli
                    for light_t in light:
                        light_t.dli=0.0; light_t.pp=0.0
                        if hasattr(light_t,'flag') and light_t.flag is not None:
                            light_t.flag[:]=False
            except Exception: pass
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def __init__(self,):
        self.mtpp=self.MTPP()
        self.dat=[]
        self.dli=None
        self.ext='.txt'
        self.folder='sensor'
        self.i=None
        self.name=''
        self.path=Path(__file__).resolve().parent/self.folder
        self.path.mkdir(parents=True,exist_ok=True,)
        self.pp=None # minimum photoperiod
        self.ppfd=None
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def fileWrite(self,dat_row):
        try:
            path=self.paq()
            with path.open('a',encoding='utf-8') as f:
                line='\t'.join(map(str,dat_row))
                f.write(line+'\n')
        except Exception: pass
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def paq(self): # path acquisition
        date=systime.now()
        date=f'{date.year:04d}{date.month:02d}{date.day:02d}'
        name=self.name+date+self.ext
        return self.path/name

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

class DEV:
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class Actuator: # device model or brand
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        class Light:
            # # # # # # # # # # # # # # # # # # # # # # # # # #
            class Constant:
                def __init__(self,):
                    self.dt=[]
                    self.pwm=[]
            # # # # # # # # # # # # # # # # # # # # # # # # # #
            def __init__(self,):
                self.const=self.Constant()
                self.dli=np.float64(0.0)
                self.dh,self.l,self.w=np.float16(0.0),\
                    np.float32(0.0),np.float32(0.0)
                self.eta=np.float16(1.0)
                self.flag=None
                self.pp=np.uint32(0)
                self.ppf=np.array([0.0,0.0,],dtype=np.float32) # 0=desired, 1=max
                self.s=np.float32(0.0)
                self.T=[['06:00',]] # led light start working time
                self.theta=np.float16(120) # default otherwise specified
                self.v=np.array([0.0,0.0,],dtype=np.float16) # 0=effective voltage, 1=maximum rated voltage
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        class Valve:
            def __init__(self,):
                self.flag=False
                self.dt=np.float32(0.0)
                self.duty=np.float32(0.0)
                self.T=np.float32(60.0*60.0*1.0)
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def __init__(self,dev_t):
            self.analog=['led_FluenceBioEng_VYPR2P',
                         'led_MarsHydro_FC3000',
                         'led_Philips_GPLTL21DRWLB200400',]
            self.digital=['valve_USSolid_MSV00037',]
            self.pref=['led_FluenceBioEng_VYPR2P',]
            if self.analog:
                for cand in self.analog[:]:
                    setattr(self,cand,self.Light())
                    light_t=getattr(self,cand)
                    if cand=='led_FluenceBioEng_VYPR2P':
                        light_t.dh=np.float16(1)
                        light_t.eta=np.float16(0.97)
                        light_t.l,light_t.w=np.float32(1172/1000),np.float32(74/1000)
                        light_t.ppf[1]=1700
                        light_t.v=[10,12]
                    elif cand=='led_MarsHydro_FC3000':
                        light_t.dh=np.float16(1)
                        light_t.eta=np.float16(0.95)
                        light_t.l,light_t.w=np.float32(58/100),np.float32(52/100)
                        light_t.ppf[1]=855
                        light_t.v=[10.25,12]
                    elif cand=='led_Philips_GPLTL21DRWLB200400':
                        light_t.dh=np.float16(1)
                        light_t.eta=np.float16(0.95)
                        light_t.l,light_t.w=np.float32(126.4/100),np.float32(5.5/100)
                        light_t.ppf[1]=520
                        light_t.v=[10,12]
                    light_t=self.init_light(dev_t,light_t)
            if self.digital:
                for cand in self.digital[:]:
                    setattr(self,cand,self.Valve())
                    valve_t=getattr(self,cand)
                    if cand=='valve_USSolid_MSV00037':
                        valve_t.duty=0.25
                        valve_t.dt=valve_t.T*valve_t.duty
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def func_const_light(self,crop_t,light_t,):
            try:
                const_t=light_t.const
                const_t.dt=[]; const_t.pwm=[]
                if light_t.ppf[1]>=crop_t.ppfd[1]:
                    const_t.dt.append(crop_t.dli/crop_t.ppfd[1])
                    const_t.pwm.append(crop_t.ppfd[1]/light_t.ppf[1])
                    const_t.pwm[0]=1-light_t.v[0]/light_t.v[1]*const_t.pwm[0]
                else:
                    const_t.dt.append(crop_t.dli/light_t.ppf[1])
                    const_t.pwm.append(0)
                dT=int(round(const_t.dt[0]))
                H=dT//3600 # hour
                M=(dT%3600)//60 # minute
                S=dT%60 # second
                const_t.dt.append(f'{H:02d}:{M:02d}:{S:02d}')
                const_t.pwm.append((1-const_t.pwm[0])*1e2)
                const_t.dt[0]=round(const_t.dt[0],TSP)
                const_t.pwm=[round(cand,TSP) for cand in const_t.pwm]
            except Exception:
                func_name=inspect.currentframe().f_code.co_name
                print(f'Attribute(s) not satisfied for function: {func_name}().')
            return light_t
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def init_light(self,dev_t,light_t):
            try:
                light_t.s=light_t.dh*np.tan((light_t.theta/2)/180*np.pi)*2*(light_t.l+light_t.w)
                light_t.s*=light_t.eta
                (light_t.ppf[1])/=light_t.s
                light_t=dev_t.init_time(light_t)
                if light_t.T:
                    light_t.flag=np.zeros(len(light_t.T[0]),dtype=bool)
                    light_t.T.append(np.array([dev_t.TMPL_time(cand)[1] for cand in light_t.T[0]],dtype=np.uint32))
            except Exception:
                func_name=inspect.currentframe().f_code.co_name
                print(f'Attribute(s) not satisfied for function {self.__class__.__name__}.{func_name}().')
            return light_t
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def ppfd2pwm(self,light_t):
            try:
                pwm=1-(light_t.v[0]/light_t.v[1])*(light_t.ppf[0]/light_t.ppf[1])
            except Exception: pwm=1
            return pwm
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class Camera: # not all the devs are controlled by pins
        def __init__(self,):
            self.freq=[np.uint16(60*5), # function loop
                       np.uint32(60*(60*2)),] # image taking gap
            self.path=[Path(__file__).resolve().parent]
            parent=self.path[-1].parent
            if parent!=self.path[-1] and parent.is_dir():
                self.path.append(parent)
            self.runfile='yorocam'
            self.T=[['09:30',
                    '05:20',
                    '4:23',
                    '22:08',
                    ],]
            cand=[f for path in self.path 
                  for f in path.glob(f'*{self.runfile}*.py') 
                  if f.is_file()]
            if cand: self.runfile=max(cand,key=lambda f:f.stat().st_mtime)
            else: self.runfile=None
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def init_cam(self,crop_t,dev_t,):
            t0='06:00'
            self=dev_t.init_time(self,)
            if self.freq[1]>self.freq[0]:
                for obj in dev_t.__dict__.values():
                    if isinstance(obj,dev_t.Actuator):
                        for cand in obj.__dict__.values():
                            if isinstance(cand,obj.Light):
                                try: t0=cand.T[0][0]; break
                                except Exception: pass
                        break
                self.T[0][0]=t0; isValid=True
                if not isinstance(self.T[0][0],str): isValid=False
                elif ':' not in self.T[0][0]: isValid=False
                else:
                    try:
                        H,M=self.T[0][0].split(':')
                        H=int(H); M=int(M)
                        if H<0 or H>24: isValid=False
                        if M<0 or M>=60: isValid=False
                        if H==24 and M!=0: isValid=False
                    except Exception: isValid=False
                if not isValid: t0=0
                else: t0=60*H+M
                tn=t0+60*crop_t.pp
                if tn>60*24: tn=60*24
                deltat=int(self.freq[1]/60)
                self.T[0]=[self.T[0][0] if isValid else '00:00']
                while t0+deltat<=tn:
                    t0+=deltat
                    HH=t0//60; MM=t0%60
                    self.T[0].append(f'{HH:02d}:{MM:02d}')
            self.flag=np.zeros(len(self.T[0]),dtype=bool)
            self.T.append(np.array([dev_t.TMPL_time(cand)[1] for cand in self.T[0]],dtype=np.uint32))
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class Terminal:
        def __init__(self,):
            global pin
            if 'pin' not in globals(): pin=None
            self.cmd={'stdout':subprocess.PIPE,
                      'stderr':subprocess.DEVNULL,}
            self.mod=None
            self.os=platform.system().lower()
            self.py=sys.version_info # python version for the system
            if self.py>=(3,7): self.cmd['text']=True
            else: self.cmd['universal_newlines']=True
            if self.os=='linux':
                cmd=['cat','/proc/device-tree/model']
                try:
                    terminal=subprocess.Popen(cmd,**self.cmd)
                    self.mod,_=terminal.communicate()
                except Exception: self.mod=''
                if list(Path('/dev').glob('gpiochip*')) or \
                    Path('/sys/class/gpio').exists():
                        global board,busio,ADS1115,PCA9685,gpio
                        try:
                            import board; import busio
                            from Adafruit_ADS1x15 import ADS1115
                            from adafruit_pca9685 import PCA9685
                            if 'NVIDIA' in self.mod and 'Jetson' in self.mod:
                                import Jetson.GPIO as gpio
                                gpio.cleanup() # very important
                                gpio.setmode(gpio.BCM)
                                gpio.setwarnings(False)
                            elif 'Raspberry Pi' in self.mod:
                                import gpiod as gpio
                            if pin is None: pin=PIN(term_t=self,)
                        except Exception: pass
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class UART:
        def __init__(self,):
            self.tbd=None
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def __init__(self,crop_t,):
        self.init=False
        self.act=self.Actuator(dev_t=self,)
        self.cam=self.Camera()
        self.term=self.Terminal()
        self.cam.init_cam(crop_t,self)
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def TMPL_time(self,cand):
        if not isinstance(cand,str): return None
        part=cand.split(':')
        if len(part) not in (2,3): # template: hh:mm:ss or hh:mm
            return None
        try:
            H=int(part[0]); M=int(part[1])
            S=int(part[2]) if len(part)==3 else 0
        except ValueError: return None
        if not (0<=H<=23 and 0<=M<=59 and 0<=S<=59): return None
        res=len(part)
        s=np.uint32(3600*H+60*M+S)
        if res==2: norm=f'{H:02d}:{M:02d}'
        else: norm=f'{H:02d}:{M:02d}:{S:02d}'
        return norm,s,res
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def init_time(self,cand):
        pool={}
        for i in cand.T[0]:
            tmpl_time=self.TMPL_time(i)
            if tmpl_time is None: continue
            norm,s,res=tmpl_time
            if s not in pool or res>pool[s][0]:
                pool[s]=(res,norm)
        cand.T[0]=[pool[k][1] for k in sorted(pool)]
        return cand

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

class PIN:
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class Analog:
        def __init__(self,):
            self.light=np.array([ # pca9685 channel
                    0, # fluence bioengineering 1
                    1, # fluence bioengineering 2
                    2, # philips toplighting 1
                    3, # philips toplighting 2
                    ],dtype=np.uint8)
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class Digital: # on & off or true & false (tf)
        def __init__(self,):
            self.light=[17,
                        18,
                        ]
            self.valve=[4, # do not activate 1-wire when using raspberry pi!!!
                        ]
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class Drive:
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        class Dr_ADS1115:
            def __init__(self,):
                try: self.bus=ADS1115(busnum=1)
                except Exception: self.bus=None
                self.gear=[(2/3,6.144),(1,4.096),(2,2.048),
                           (4,1.024),(8,0.512),(16,0.256),] # DO NOT CHANGE THISv
                self.mux=np.array([0, # 0=A0-A1, 1=A2-A3
                                   ],dtype=np.uint8)
                var_usr=5
                self.freq=np.array([60*15,],dtype=np.uint16) # 15 mins
                self.gain=self.gear[var_usr][0]
                self.pga=[2**self.gain-1,self.gear[var_usr][1]]
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        class Dr_PCA9685:
            def __init__(self,):
                self.bus=None
                self.param=None
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def __init__(self,):
            self.adc=[]
            self.pwm=[]
            try: self.adc.append(self.Dr_ADS1115())
            except Exception: pass
            try:
                self.pwm.append(self.Dr_PCA9685())
                self.pwm[-1].bus=busio.I2C(board.SCL,board.SDA)
                self.pwm[-1].param=PCA9685(self.pwm[-1].bus)
                self.pwm[-1].param.frequency=np.uint16(1e3*1.0)
            except Exception: pass
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def analogWrite(self,PIN_PWM,DUTY_CYCLE):
            Dr=self.pwm[0]
            if DUTY_CYCLE>1: DUTY_CYCLE/=1e2
            if DUTY_CYCLE<0: DUTY_CYCLE=0
            if DUTY_CYCLE>1: DUTY_CYCLE=1
            DUTY_CYCLE=int(round(0xFFFF*DUTY_CYCLE))
            Dr.param.channels[PIN_PWM].duty_cycle=DUTY_CYCLE
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def ppfdRead(self,adc_t,coef,):
            dati=adc_t.bus.read_adc_difference(adc_t.mux[0],gain=adc_t.gain)
            V=(adc_t.pga[1]/adc_t.pga[0])*dati # voltage, unit: V
            mV=1e3*V # voltage, unit: mV
            ppfd=coef*mV
            if ppfd<0: ppfd=0
            ppfd=round(ppfd,TSP)
            # print(f'   PPFD: {ppfd} µmol/m²/s') # optional
            return ppfd
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class Sensor:
        def __init__(self,):
            self.coef=subcls()
            self.coef.mV2PPFD_Apogee_SQ500_1559=np.uint8(100)
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def __init__(self,term_t,):
        self.init=False
        self.analog=self.Analog()
        self.digital=self.Digital()
        self.dr=self.Drive()
        self.sensor=self.Sensor()
        self.chip=None # currently this var is only suitable for raspi
        self.debug=[[26, # jetson nano b01 pin
                     ],]
        if self.dr.pwm:
            for cand in (self.dr.pwm):
                self.debug.append([15,])
                if cand.param is None: continue
                for i in self.debug[-1]: self.dr.analogWrite(i,0)
                for cand in self.analog.light: self.dr.analogWrite(cand,1)
        if 'NVIDIA' in term_t.mod and 'Jetson' in term_t.mod:
            try:
                for cand in self.debug[0]:
                    gpio.setup(cand,gpio.OUT,initial=gpio.LOW)
                for cand in self.digital.light:
                    gpio.setup(cand,gpio.OUT,initial=gpio.LOW)
                for cand in self.digital.valve:
                    gpio.setup(cand,gpio.OUT,initial=gpio.HIGH)
                self.init=True
            except Exception:
                try: gpio.cleanup()
                except Exception: pass
                pass
        elif 'Raspberry Pi' in term_t.mod:
            if 'Raspberry Pi 5' in term_t.mod:
                self.chip=gpio.Chip('/dev/gpiochip4')
            else: self.chip=gpio.Chip('/dev/gpiochip0')
            try:
                self.init_raspi(self.debug[0],0)
                self.init_raspi(self.digital.light,0)
                self.init_raspi(self.digital.valve,1)
                self.init=True
            except Exception:
                try: self.chip.close()
                except Exception: pass
                pass
        else: print('SBC not supported.')
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def init_raspi(self,PIN_NO,PIN_VAL=0,
                   consumer='iotgh'): # only one list per time
        lines=[]
        for cand in PIN_NO:
            line=self.chip.get_line(cand)
            line.request(consumer=consumer,type=gpio.LINE_REQ_DIR_OUT)
            line.set_value(PIN_VAL)
            lines.append(line)
        PIN_NO[:]=lines
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def ppfdRead(self,n_sample=10,dt=0.5):
        dati=[]
        for _ in range(n_sample):
            dati.append(self.dr.ppfdRead(
                self.dr.adc[0],
                self.sensor.coef.mV2PPFD_Apogee_SQ500_1559))
            time.sleep(dt)
        dati.sort(); dati=dati[1:-1]
        ppfd=sum(dati)/len(dati)
        ppfd=round(ppfd,TSP)
        return ppfd

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

tomato=Crop()
inst=[name for name,obj in globals().items() if isinstance(obj,Crop)][-1]
crop_t=globals()[inst]; crop_t.name=f'{inst}_iotgh_'
del globals()[inst],inst
crop_t.dli=np.uint32(17)
crop_t.pp=np.float32(16)
crop_t.ppfd=np.array([100,500],dtype=np.float32) # 0=min, 1=max
crop_t.dli*=1e6 # mol -> µmol
dev=DEV(crop_t=crop_t)
if 'DEBUG' in globals(): # calculator
    if 'calc' in DEBUG:
        # the following two lines are optional depending on users' setup
        # '''
        dev.act.led_MarsHydro_FC3000.ppf[0]=crop_t.ppfd[0]
        dev.act.led_MarsHydro_FC3000.ppf[1]*=2
        dev.act.led_Philips_GPLTL21DRWLB200400.ppf[1]*=2 # depends on how many philips lights we have
        # '''
        for crop_t.i in dev.act.analog:
            dev.act.func_const_light(crop_t,getattr(dev.act,crop_t.i))
        sys.exit()

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

# '''
try:
    crop_t.mtpp.initMTPP(crop_t,dev,pin,)
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def debugWrite(stat):
        if 'NVIDIA' in dev.term.mod and 'Jetson' in dev.term.mod:
            gpio.output(pin.debug[0][0],gpio.HIGH if stat else gpio.LOW)
        elif 'Raspberry Pi' in dev.term.mod:
            pin.debug[0][0].set_value(1 if stat else 0)
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    for crop_t.i in crop_t.mtpp.evt: crop_t.i.start()
    while True:
        debugWrite(True)
        pin.dr.analogWrite(pin.debug[1][0],0)
        time.sleep(TSP)
        debugWrite(False)
        pin.dr.analogWrite(pin.debug[1][0],1)
        time.sleep(TSP)
except KeyboardInterrupt: crop_t.mtpp.endMTPP(crop_t,dev,pin,)
finally: crop_t.mtpp.endMTPP(crop_t,dev,pin,)
# '''


