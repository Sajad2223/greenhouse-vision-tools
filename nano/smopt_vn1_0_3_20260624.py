
# run this for linux system
# sudo usermod -aG dialout $USER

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
import importlib.util; import sys; from pathlib import Path
def loadCustomlib(path=None,
                  pref=('public',), # add more customized lib on demand
                  ):
    if path is None:
        path=[Path(__file__).resolve().parent]
        if path[-1].parent!=path[-1]:
            path.append(path[-1].parent)
    elif isinstance(path,(str,Path)): # single string, not in array or list
        path=[Path(path)]
    else: # string in list
        path=[Path(cand) for cand in path]
    mods={}
    for cand in pref:
        files=[f for file in path for f in file.glob(f'{cand}_*.py')]
        if not files: continue
        file=max(files,key=lambda f:f.stat().st_mtime)
        spec=importlib.util.spec_from_file_location(file.stem,file)
        if spec is None or spec.loader is None: continue
        mod=importlib.util.module_from_spec(spec)
        sys.modules[file.stem]=mod
        spec.loader.exec_module(mod)
        mods[cand]=mod
        for key in dir(mod):
            if not key.startswith('_'):
                globals()[key]=getattr(mod,key)
    return mods
loadCustomlib()
import csv
import gc
import serial; import serial.tools.list_ports
import threading
import time
from datetime import datetime as systime
from datetime import timedelta
from serial.serialutil import SerialBase
# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #
class COM:
    def __init__(self,):
        self.ext='.csv'
        self.date=[] # daily file name
        self.folder='sensor'
        self.freq=1e-3*100 # unit: ms
        self.name=['IN','OUT',]
        self.path=Path(__file__).resolve().parent
        (self.path/self.folder).mkdir(exist_ok=True)
        for cand in self.name:
            self.date.append(self.path/self.folder/f'{dstamp()}_{cand}{self.ext}')
        self.fRecover()
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def fRecover(self,):
        date=self.date
        if not date: return
        for cand in date:
            if not cand.exists(): cand.touch()
            elif 'OUT' in cand.stem:
                print('Recovering accumulated data...')
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def fWrite(self,uart_t,):
        datr=uart_t.dat
        if datr:
          with self.date[0].open('a',newline='',encoding='utf-8',) as f:
              writer=csv.writer(f)
              writer.writerows(datr)
# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #
class MTPP:
    def __init__(self,):
        self.evt=[]
        self.gpt=[]
    def endMTPP(self,uart_t,):
        for cand in self.gpt: cand.set()
        for cand in self.evt:
            if cand.is_alive(): cand.join()
        uart_t.endTransmission()
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def initMTPP(self,com_t,):
        self.gpt.append(threading.Event())
        self.evt.append(threading.Thread(
            target=self.reset,
            args=(self.gpt[-1],com_t,),
            daemon=True,))
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def reset(self,gpt_t,com_t,):
        while not gpt_t.is_set():
            date=[]; date.append(systime.now())
            date.append(systime.combine(date[-1].date()+timedelta(days=1),systime.min.time()))
            dt=(date[1]-date[0]).total_seconds()
            if gpt_t.wait(dt): break
            # 1. reset day time stamp
            com_t.date=[]
            for cand in com_t.name:
                com_t.date.append(com_t.path/com_t.folder/f'{dstamp()}_{cand}{com_t.ext}')
# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #
class UART:
    def __init__(self,):
        self.baud=115200
        self.pid=['arduino',
                  'CH340', # for fake arduino
                  'USB Serial', # for old linux system only, be cautious
                  ]
        self.srv=[] # service
        self.endTransmission()
        self.beginTransmission()
        if not self.srv:
            print('[WARN] No serial port devices detected')
            sys.exit()
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def beginTransmission(self,):
        print()
        ports=serial.tools.list_ports.comports()
        for cand in ports:
            info=f'{cand.description} {cand.manufacturer}'.lower()
            if any(key.lower() in info for key in self.pid):
                try:
                    self.srv.append(serial.Serial(cand.device,self.baud,timeout=TSP))
                    time.sleep(1)
                    print(f'[INFO] Connected: {cand.description}')
                except Exception:
                    print(f'[ERROR] Failed to open {cand.device}')
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def endTransmission(self,):
        for obj in gc.get_objects():
            try:
                if isinstance(obj,SerialBase) and obj.is_open:
                    obj.close()
            except Exception: pass
        gc.collect()
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def read(self,):
        self.dat=[]
        for cand in self.srv.copy():
            try:
                while cand.in_waiting:
                    line=cand.readline().decode(errors='ignore').strip()
                    if not line: continue
                    try:
                        datr=[float(cand) for cand in line.split()]
                        self.dat.append([f'[{cand.port}]',tstamp(),*datr])
                        datr=self.dat[-1]
                        print(*datr[:2],
                              *(f'{val:.3f}' for val in datr[2:]),
                              sep='\t',
                              )
                    except Exception: pass
            except serial.SerialException:
                print(f'[WARN] Lost connection to {cand.port}, removing...')
                cand.close()
                self.srv.remove(cand)
# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

uart=UART(); com=COM(); mtpp=MTPP()
try:
    mtpp.initMTPP(com,)
    for mtpp.i in mtpp.evt: mtpp.i.start()
    while True:
        uart.read()
        com.fWrite(uart)
        time.sleep(com.freq)
except KeyboardInterrupt: mtpp.endMTPP(uart,)
finally: mtpp.endMTPP(uart,)


