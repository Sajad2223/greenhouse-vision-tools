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
# DEBUG=['viz',] # mode='viz', visualize
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

import sys; from pathlib import Path
import importlib.util
def loadCustomlib(path=None,
                  pref=('public',),): # add more customized lib on demand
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
import os
os.environ['OPENCV_LOG_LEVEL']='ERROR'
os.environ['LIBCAMERA_LOG_LEVEL']='0'
import subprocess
def loadSBClib():
    init_cmd={'stdout':subprocess.PIPE,
              'stderr':subprocess.DEVNULL,}
    if sys.version_info>=(3,7): init_cmd['text']=True
    else: init_cmd['universal_newlines']=True
    cmd=['cat','/proc/device-tree/model']; sbc=''
    try:
        terminal=subprocess.Popen(cmd,**init_cmd)
        sbc,_=terminal.communicate()
        if 'Raspberry Pi' in sbc:
            global Picamera2
            from picamera2 import Picamera2
    except Exception: pass
loadSBClib()
import cv2 as cv
import json
import numpy as np
import platform # more detailed than "sys"

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

# we found a serious issue that happens on more modern windows devices, after using cv.CAP_DSHOW to open cameras, it will fail to use pyrealsense2 lib to grab the frame from Intel RealSense rgb cameras, we have tried all kinds of methods like adding this camera classification function into an individual multiprocessing, it also failed.
def clearDSHOW():
    import ctypes
    try: # forcedly reset all the COM devices especially for the camera devices that occupied by Direct Show.
        ctypes.windll.ole32.CoUninitialize()
    except Exception: pass
    ctypes.windll.ole32.CoInitialize(None) # reinitialize COM

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

def caq_linux(cam_t=None,): # CAQ=camera acquire, similar to DAQ
    import glob
    if not cam_t or not hasattr(cam_t,'__dict__'): cam_t=subcls()
    cam_t.intf=[]; cam_t.no=[]
    dev_usb_i=[]; dev_usb_pid=[]; dev_usb_serial_long=[]; dev_usb_serial_short=[]
    init_cmd={'stdout':subprocess.PIPE,
              'stderr':subprocess.DEVNULL,}
    if sys.version_info>=(3,7): init_cmd['text']=True
    else: init_cmd['universal_newlines']=True
    # special case for csi cam on nvidia jetson dev board
    lib_csi=['csi',]; devkit_info=[]
    cmd=['cat','/proc/device-tree/model']
    try:
        terminal=subprocess.Popen(cmd,**init_cmd)
        devkit_info,_=terminal.communicate()
    except Exception: pass
    if 'NVIDIA' in devkit_info and 'Jetson' in devkit_info:
        lib_csi.append('host1x')

    for dev in glob.glob('/dev/video*'):
        try:
            terminal=subprocess.Popen(
                ['udevadm','info',
                 '--query=property', # users may change it to "all" for more detailed info
                 f'--name={dev}'],
                 **init_cmd)
            dev_info,_=terminal.communicate()
        except Exception: continue
        if terminal.returncode!=0: continue

        dev_path=next((line for line in dev_info.splitlines() if 'DEVPATH' in line),'')
        dev_cap=next((line for line in dev_info.splitlines() if 'ID_V4L_CAPABILITIES' in line),'')
        dev_pid=next((line for line in dev_info.splitlines() if 'ID_V4L_PRODUCT' in line),'')
        if 'capture' not in dev_cap: continue
        if 'ID_V4L_PRODUCT=' in dev_pid:
            _,dev_pid=dev_pid.split('ID_V4L_PRODUCT=',1)
            dev_pid=dev_pid.strip().strip('"')
        if 'usb' in dev_path:
            cam_t.intf.append('usb: '+dev_pid)
            # the followings are optional for usb cam
            dev_usb_i.append(len(cam_t.intf)-1)
            dev_usb_pid.append(dev_pid)
            serial_long=next((line for line in dev_info.splitlines() if 'ID_SERIAL' in line),'')
            if 'ID_SERIAL=' in serial_long:
                _,serial_long=serial_long.split('ID_SERIAL=',1)
                serial_long=serial_long.strip().strip('"')
            dev_usb_serial_long.append(serial_long)
            serial_short=next((line for line in dev_info.splitlines() if 'ID_SERIAL_SHORT' in line),'')
            if 'ID_SERIAL_SHORT=' in serial_short:
                _,serial_short=serial_short.split('ID_SERIAL_SHORT=',1)
                serial_short=serial_short.strip().strip('"')
            dev_usb_serial_short.append(serial_short)
        elif any(tmpl in dev_path for tmpl in lib_csi):
            cam_t.intf.append('csi: '+dev_pid)
        elif 'pci' in dev_path: cam_t.intf.append('pci/pcie: '+dev_pid)
        else: continue
        dev_no=int(dev.rsplit('video',1)[1])
        cam_t.no.append(dev_no)

    # special process for usb cam, could be optional
    if dev_usb_pid and (dev_usb_serial_long or dev_usb_serial_short):
        # step 1: exclude repeated invalid pid(s)
        pid_repeated=set(); pid_simp=[]
        for pid in dev_usb_pid:
            if pid and pid not in pid_repeated:
                pid_simp.append(pid)
                pid_repeated.add(pid)
        # step 2: extract all the detailed information of usb devices connected using "lsusb"
        if pid_simp:
            try:
                cmd=['lsusb','-v']
                terminal_usb=subprocess.Popen(cmd,**init_cmd)
                out_usb,_= terminal_usb.communicate()
                lines_usb=out_usb.splitlines()
            except Exception: lines_usb=[]
        # step 3: save the key info of EACH dev into tmp var
        dev={}; dev_tmp=None
        for cand in lines_usb:
            line=cand.strip()
            if cand.startswith('Bus ') and 'Device' in cand: # a new device mark and border
                dev_tmp=cand.split(':')[0].strip() # e.g. 'Bus 005 Device 003'
                dev[dev_tmp]={}
            elif dev_tmp:
                for key in [ # users may add more dev info they get interested in
                        'iProduct',
                        'iSerial',
                        ]:
                    if key in line:
                        val=line.split(key, 1)[1].strip()
                        dev[dev_tmp][key]=val
        # step 4: extract the product name and serial number match with the info extracted using "udevadm"
        pid_match=[]; serial_match=[]
        for cand in pid_simp:
            for dev_id,info in dev.items():
                if 'iProduct' in info:
                    line_tmp=info['iProduct']
                    # due to the limitation of using "udevadm", the displayed product name might be shorter than here, so should not apply strict filter like using "cand==line_tmp"
                    if cand in line_tmp:
                        # extract the full product name, from the first character matches
                        string=line_tmp.split()
                        i_1stchar_match=None
                        for i,char in enumerate(string):
                            if char.startswith(cand.split()[0]):
                                i_1stchar_match=i; break
                        if i_1stchar_match is None: continue
                        product=' '.join(string[i_1stchar_match:])
                        serial='' # extract serial number
                        if 'iSerial' in info:
                            line_tmp=info['iSerial'].strip()
                            part=line_tmp.split(None,1)  # split on any whitespace, max 1 split
                            if len(part)>1:
                                serial=part[1].strip()
                                pid_match.append(product)
                                serial_match.append(serial)
        # step 5: replace the incompleted product name by completed one
        if (pid_match) and (serial_match):
            for i,(pm,sm) in enumerate(zip(pid_match,serial_match)):
                for j,pid in enumerate(dev_usb_pid):
                    if pid in pm and (sm in dev_usb_serial_long[j] or 
                                      sm in dev_usb_serial_short[j]):
                        cam_t.intf[dev_usb_i[j]]=cam_t.intf[dev_usb_i[j]].replace(pid,pm)
    # step 6: classify the cameras further more into depth, infrared and rgb
    if cam_t.intf and cam_t.no:
        cam_t=clscam_cmd(cam_t)
        # cam_t=clscam_exp(cam_t)

    return cam_t

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

def caq_win(cam_t,):
    if not cam_t or not hasattr(cam_t,'__dict__'): cam_t=subcls()
    cam_t.intf=[]; cam_t.no=[]
    try:
        # step 1: extract all the usable cameras in windwos, unlike linux, the embedded video encoders will not be included.
        # Unlike Linux, Windows system does not have such a convenient terminal command that can return the absolute path of each camera and their specifications. However, we found that using pygrabber lib will return the video capture devices in the same order as opencv.
        from pygrabber.dshow_graph import FilterGraph
        graph=FilterGraph()
        PID=graph.get_input_devices() # obtain all the camera FriendlyName which has the same sequence as using opencv index
        cmd=r'powershell -command "Get-PnpDevice -Class Camera | Where-Object {$_.Status -eq \"OK\"} | Select-Object FriendlyName,InstanceId | ConvertTo-Json"'
        terminal=subprocess.Popen(
            cmd,shell=True,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            encoding='utf-8',errors='ignore')
        out,_=terminal.communicate()
        out=json.loads(out)
        i_used=set() # avoid repeated match
        for cand in out:
            name,path=cand['FriendlyName'],cand['InstanceId']
            intf=path.split('\\',1)[0].lower()+': ' # extract the connectivity method
            i_match=None
            for i,pid in enumerate(PID):
                if i in i_used: continue
                if pid==name:
                    i_match=i
                    i_used.add(i)
                    break
            if (i_match) is not None:
                cam_t.intf.append(intf+name)
                cam_t.no.append(i_match)
        # step 2: classify the cams into different catagories
        if cam_t.intf and cam_t.no:
            cam_t=clscam_exp(cam_t) # there is only one way for windows
    except Exception: pass

    return cam_t

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

def clscam_cmd(cam_t=[],):
    # step 1: initialization
    # valid list: must be 1D, one dimension
    isvalid_list=lambda obj: isinstance(obj,list) and all(isinstance(cand,int) for cand in obj)
    if isinstance(cam_t,list):
        if isvalid_list(cam_t):
            tmp_no=cam_t
            cam_t=subcls(); cam_t.no=tmp_no
        else: cam_t=subcls(); cam_t.no=[]
    elif hasattr(cam_t,'__dict__'):
        if hasattr(cam_t,'no') and isvalid_list(cam_t.no): pass
        else: cam_t.no=[]
    else: cam_t=subcls(); cam_t.no=[]
    # step 2: secondary initialization
    if cam_t.no:
        cam_t.OS=platform.system(); cam_t.TSP=np.uint8(3)
        cam_t.depth=[]; cam_t.ir=[]; cam_t.rgb=[]
        if not hasattr(cam_t,'tmpl_px'): cam_t.tmpl_px=subcls()
        cam_t.tmpl_px.depth=['DEPTH16','INVZ','Y16','Z16',]
        cam_t.tmpl_px.ir=['GRAY8','GREY','MONO8','MONO10','MONO16','Y8',]
        cam_t.tmpl_px.rgb=['BGR3','MJPG','NV12','RGB3','RGB555','RGB565','UYVY','YUV420','YUYV',]
        # step 3: classify the cameras by knowing their "Pixel Format"
        if cam_t.OS=='Linux':
            init_cmd={'stdout':subprocess.PIPE,
                      'stderr':subprocess.DEVNULL,}
            if sys.version_info>=(3,7): init_cmd['text']=True
            else: init_cmd['universal_newlines']=True
            try: # nvidia jetson nano compatibility
                cmd=['cat','/proc/device-tree/model']
                terminal=subprocess.Popen(cmd,**init_cmd)
                devkit_info,_=terminal.communicate()
                if 'NVIDIA' in devkit_info and 'Jetson' in devkit_info:
                    cam_t.tmpl_px.rgb.extend(['Bayer','RG10','RG12',])
            except Exception: pass # nvidia jetson nano b01 end
            for no in cam_t.no:
                cmd=['v4l2-ctl',f'--device=/dev/video{no}','--list-formats-ext']
                try:
                    terminal=subprocess.Popen(cmd,**init_cmd)
                    stdout,_=terminal.communicate()
                except Exception: continue
                line=stdout.splitlines()
                for cand in line:
                    if any(tmpl in cand for tmpl in cam_t.tmpl_px.depth):
                        cam_t.depth.append(no); break
                    elif any(tmpl in cand for tmpl in cam_t.tmpl_px.ir):
                        cam_t.ir.append(no); break
                    elif any(tmpl in cand for tmpl in cam_t.tmpl_px.rgb):
                        cam_t.rgb.append(no); break

    return cam_t

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

def clscam_exp(cam_t=[],): # classify cameras by real experiments
    # step 1: initialization
    # valid list: must be 1D, one dimension
    isvalid_list=lambda obj: isinstance(obj,list) and all(isinstance(cand,int) for cand in obj)
    if isinstance(cam_t,list):
        if isvalid_list(cam_t):
            tmp_no=cam_t
            cam_t=subcls(); cam_t.no=tmp_no
        else: cam_t=subcls(); cam_t.no=[]
    elif hasattr(cam_t,'__dict__'):
        if hasattr(cam_t,'no') and isvalid_list(cam_t.no): pass
        else: cam_t.no=[]
    else: cam_t=subcls(); cam_t.no=[]
    # step 2: secondary initialization
    if cam_t.no:
        cam_t.OS=platform.system(); cam_t.TSP=np.uint8(3)
        cam_t.depth=[]; cam_t.ir=[]; cam_t.rgb=[]
        dt=np.uint8(min(1,cam_t.TSP))
        # step 3: classify cameras by channels
        for cand in cam_t.no:
            # it is not accurate to use None type for other OSs, might return wrong camera classification.
            cap=cv.VideoCapture(cand,
                                cv.CAP_V4L2 if cam_t.OS=='Linux' else 
                                cv.CAP_DSHOW if cam_t.OS=='Windows' else 
                                None)
            if cap.isOpened():
                cam_t.fps=int(cap.get(cv.CAP_PROP_FPS)) # Get FPS
                for _ in range(cam_t.fps*dt): # Wait for 3 seconds to stabilize
                    cap.grab() # Grabbing frames without retrieving
                ret,frame=cap.read()
                cap.release() # Release the capture immediately after retrieving frame
                if not ret: continue # Skip if frame retrieval fails
                img=frame.copy()
                if len(img.shape)==cam_t.TSP and img.shape[2]==cam_t.TSP:
                    std=np.std(img,axis=(0,1)) # Standard deviation for color channels
                    if std[0]!=0.0 or std[1]!=0.0 or std[2]!=0.0: # Non-infrared check
                        pixel_No=np.sum(np.all(img[:,:,:cam_t.TSP]==img[:,:,0:1],axis=-1)) # Check if R=G=B
                        if pixel_No!=len(img)*len(img[0]): # Not infrared if R!=G!=B
                            cam_t.rgb.append(cand) # Add valid RGB camera to the list
                        else: cam_t.ir.append(cand)
                else: cam_t.depth.append(cand)
        if cam_t.OS=='Windows': clearDSHOW()

    return cam_t

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

class CAM:
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class CSI_Raspberry_Pi:
        def __init__(self,):
            self.init=False
            self.config=[]
            self.no=None
            self.pipeline=[]
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class CSI_NVIDIA_Jetson:
        def __init__(self,):
            self.init=False
            self.mapping={}
            self.no=[]
            self.pipeline=[]
            self.sid=[]
            self.tmpl=(
                    'nvarguscamerasrc sensor-id={sid} ! '
                    'video/x-raw(memory:NVMM), width={w}, height={h}, format=NV12, framerate={fps}/1 ! '
                    'nvvidconv flip-method={flip} ! '
                    'videoconvert ! '
                    'video/x-raw, format=BGR ! appsink')
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class Intel_Realsense_D400:
        def __init__(self,):
            self.init=False
            self.align=None
            self.config=[]
            self.pipeline=[]
            self.pointcloud=None
            self.profile=[]
            self.sn=[] # serial number
            self.zthresh=(0.3,3) # based on Intel RealSense cam suggestion, it is recommended to place the camera within this threshold, unit: m
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    class Pixel_Format:
        def __init__(self,):
            self.depth=['DEPTH16','INVZ','Y16','Z16',]
            self.ir=['GRAY8','GREY','MONO8','MONO10','MONO16','Y8',]
            self.rgb=['BGR3','MJPG','NV12','RGB3','RGB555','RGB565','UYVY','YUV420','YUYV',]
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def __init__(self,):
        self.init=False
        self.debug=globals().get('DEBUG',None)
        self.tmpl_px=self.Pixel_Format()
        self.OS=platform.system()
        self.prefs=[
            # ['Intel','RealSense'],
            ]
        self.intf=[]
        self.no=[]
        self.depth=[]
        self.ir=[]
        self.rgb=[]
        self.w,self.h=1600,1200
        self.fps=(int(TSP*2),int(30))

        if self.debug and 'viz' in self.debug:
            try:
                global monitor
                from screeninfo import get_monitors as monitor
            except Exception: self.debug.remove('viz')
        # step 1: camera identification and classification
        if self.OS=='Linux':
            self.init_cmd={ # nvidia jetson nano compatibility
                    'stdout':subprocess.PIPE,
                    'stderr':subprocess.DEVNULL,}
            if sys.version_info>=(3,7): self.init_cmd['text']=True
            else: self.init_cmd['universal_newlines']=True
            devkit_info=[]
            cmd=['cat','/proc/device-tree/model']
            try:
                terminal=subprocess.Popen(cmd,**self.init_cmd)
                devkit_info,_=terminal.communicate()
            except Exception: pass
            if 'NVIDIA' in devkit_info and 'Jetson' in devkit_info:
                self.tmpl_px.rgb.extend(['Bayer','RG10','RG12',])
                self.njcsi=self.CSI_NVIDIA_Jetson()
            self=caq_linux(self) # main, must be kept
            if 'Raspberry Pi' in devkit_info:
                if any('csi: ' in cand for cand in self.intf):
                    self.rpcsi=self.CSI_Raspberry_Pi()
                    idx_csi=[i for i,cand in enumerate(self.intf) if 'csi: ' in cand]
                    for idx in idx_csi:
                        no_del=self.no[idx]
                        for attr in ['depth','ir','rgb',]:
                            if hasattr(self,attr):
                                cam_cls=getattr(self,attr)
                                if no_del in cam_cls:
                                    cam_cls.remove(no_del)
                    # turn back to deal with csi camera
                    no_csi=max(0,len(Picamera2.global_camera_info())-len(self.rgb))
                    if no_csi>0:
                        self.rpcsi.no=list(range(no_csi))
                        for i in range(no_csi):
                            self.rpcsi.pipeline.append(Picamera2(camera_num=i))
                            self.rpcsi.config.append(self.rpcsi.pipeline[-1].create_still_configuration(main={'size':(self.w,self.h)}))
                            self.rpcsi.pipeline[-1].configure(self.rpcsi.config[-1])
                    self.rpcsi.init=True
            if hasattr(self,'njcsi') and self.rgb:
                for idx,cand in enumerate(self.intf):
                    if 'csi: ' in cand and self.no[idx] in self.rgb:
                        self.njcsi.no.append(self.no[idx])
                if self.njcsi.no:
                    self.njcsi.sid=list(range(len(self.njcsi.no)))
                    self.njcsi.mapping=dict(zip(self.njcsi.no,self.njcsi.sid))
        elif self.OS=='Windows': self=caq_win(self)
        # step 2: sort out all the preferenced cameras (optional)
        if self.rgb and self.intf and any(isinstance(sublist,list) and sublist for sublist in self.prefs):
            rgb_pref=[]
            for num in self.rgb:
                try:
                    idx=self.no.index(num)
                    tmp_intf=self.intf[idx]
                except Exception: continue
                is_pref=False
                for sublst in self.prefs:
                    if isinstance(sublst,list) and all(key in tmp_intf for key in sublst):
                        is_pref=True; break
                if is_pref: rgb_pref.append(num)
            self.rgb=rgb_pref
        # step 3: Intel_Realsense_D400 class instance establishment by judging if key words "Intel" and "RealSense" are in cam.intf
        for cand in self.intf:
            if 'Intel' in cand and 'RealSense' in cand:
                self.irscam=self.Intel_Realsense_D400()
                self.w,self.h=1280,720 # 20260106: uniform only when intel realsense exists
                break
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def beginREC(self,ios_t,):
        debug=self.debug
        FPS,w,h=self.fps[1],self.w,self.h
        # scenario 1
        if hasattr(self,'irscam') and self.irscam.init:
            cam=self.irscam; cam.profile.clear(); fps=[]
            pl=cam.pipeline; sn=cam.sn; zthresh=cam.zthresh
            n=len(pl); zmin,zmax=zthresh[0],zthresh[1]
            try:
                for i in range(n):
                    profile=None; profile=pl[i].start(cam.config[i])
                    cam.profile.append(profile)
                    fpsRGBD=profile.get_stream(libirs.stream.color
                                           ).as_video_stream_profile().fps()
                    fpsRGBD=max(1,int(round(fpsRGBD))) if fpsRGBD>0 else self.fps[0]
                    fps.append(fpsRGBD)
            except Exception:
                libirs.context().devices
                for cand in libirs.context().devices: cand.hardware_reset()
                sys.exit()
            for i in range(n):
                for _ in range(fps[i]*TSP): pl[i].wait_for_frames()
                frame=None; frame=pl[i].wait_for_frames()
                frame=cam.align.process(frame)
                fColor=frame.get_color_frame(); fDepth=frame.get_depth_frame()
                if not fColor or not fDepth:
                    pl[i].stop(); continue
                figC=np.asanyarray(fColor.get_data())
                figD=np.asanyarray(fDepth.get_data(),dtype=np.float32)
                # depth image visualization optimization
                sDepth=cam.profile[i].get_device().first_depth_sensor().get_depth_scale()
                figD*=sDepth # change it into metre first then mm
                normD=(zmax-figD)/(zmax-zmin)*255
                normD[figD<zmin]=255; normD[figD>zmax]=0
                normD=normD.astype(np.uint8)
                figDC=cv.applyColorMap(normD,cv.COLORMAP_JET)
                # extract the point cloud or coordinates (x,y,z) in 3D space for each pixel
                ptc=cam.pointcloud.calculate(fDepth) # pt=point
                xyz=np.asanyarray(ptc.get_vertices()).view(np.float32).reshape(-1,3)
                xyz[:,2]=np.maximum(xyz[:,2],0.0)
                xyz=np.round(xyz*1e3,TSP-1).astype(np.float16)
                tnow=taq() # save file
                cv.imwrite(str(ios_t.path/f'{tnow}_depth_sn{sn[i]}.png'),figDC)
                cv.imwrite(str(ios_t.path/f'{tnow}_rgb_sn{sn[i]}.png'),figC)
                np.savez_compressed(ios_t.path/f'{tnow}_xyz_sn{sn[i]}.npz',
                                    xyz=xyz,shape=figD.shape)
                if debug and 'viz' in debug:
                    plot(figC,f'rgb_sn{sn[i]}')
                    plot(figDC,f'depth_sn{sn[i]}')
                pl[i].stop()
        else: # scenario 2
            if hasattr(self,'rpcsi') and self.rpcsi.pipeline:
                rpcam=self.rpcsi
                no=rpcam.no; pl=rpcam.pipeline
                for i in range(len(pl)):
                    try: pl[i].start()
                    except Exception:
                        try: pl[i].stop()
                        except Exception: pass
                        try: pl[i].close()
                        except Exception: pass
                        no[i]=None
                for i in range(len(no)-1,-1,-1):
                    if no[i] is None:
                        rpcam.config.pop(i)
                        no.pop(i); pl.pop(i)
                for i in range(len(pl)):
                    cap=None
                    try:
                        file=taq()+'_rgb_csi'+str(no[i])+'.png'
                        cap=pl[i].capture_array()
                        cap=cv.cvtColor(cap,cv.COLOR_RGB2BGR)
                        cv.imwrite(str(ios_t.path/file),cap)
                        if debug and 'viz' in debug:
                            plot(cap,'csi'+str(no[i]))
                    finally:
                        try: pl[i].stop()
                        except Exception: pass
                        try: pl[i].close()
                        except Exception: pass
                        no[i]=None
            rgb=self.rgb; n=len(rgb)
            if rgb:
                OS=self.OS
                for i in range(n):
                    cap=None
                    try:
                        if hasattr(self,'njcsi') and rgb[i] in self.njcsi.mapping: # special case for jetson nano b01
                            self.njcsi.pipeline.append(
                                    self.njcsi.tmpl.format(
                                            sid=self.njcsi.mapping[rgb[i]],
                                            w=w,h=h,fps=FPS,flip=0,))
                            cap=cv.VideoCapture(self.njcsi.pipeline[-1],
                                                cv.CAP_GSTREAMER)
                        else:
                            fmtMode='MJPG' # usr may define this
                            isFmtMode=self.isV4L2Mode(rgb[i],fmtMode,)
                            cap=cv.VideoCapture(rgb[i],
                                                cv.CAP_V4L2 if OS=='Linux' else 
                                                cv.CAP_DSHOW if OS=='Windows' else 
                                                None,)
                            if isFmtMode:
                                cap.set(cv.CAP_PROP_FOURCC,
                                        cv.VideoWriter_fourcc(*fmtMode),)
                            cap.set(cv.CAP_PROP_FRAME_WIDTH,w)
                            cap.set(cv.CAP_PROP_FRAME_HEIGHT,h)
                            cap.set(cv.CAP_PROP_FPS,FPS)
                        if not cap.isOpened(): continue
                        fps=cap.get(cv.CAP_PROP_FPS)
                        fps=(max(1,int(round(fps))) 
                             if np.isfinite(fps) and fps>0 
                             else FPS)
                        ret,fig=False,False
                        for _ in range(fps*TSP):
                            if not cap.grab():
                                ret=True; break
                        if not ret:
                            ret,fig=cap.read()
                            if ret:
                                file=taq()+'_rgb_video'+str(rgb[i])+'.png'
                                cv.imwrite(str(ios_t.path/file),fig)
                                if debug and 'viz' in debug:
                                    plot(fig,'video'+str(rgb[i]))
                    finally:
                        if cap is not None:
                            try: cap.release()
                            except Exception: pass
        if debug and 'viz' in debug: # the end
            if cv.waitKey(0) & 0xFF==13: cv.destroyAllWindows()
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def initIRS(self,ios_t,): # Intel RealSense camera
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        def endSpecWrite(tmpl_t,):
            rgb=self.rgb
            if rgb:
                tmpl_t['lib'].append('OpenCV')
                tmpl_t['dev'].append(rgb)
            return tmpl_t
        # @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ @ #
        tmpl={key:val.copy() for key,val in ios_t.tmpl.items()}
        if hasattr(self,'irscam'):
            try:
                global libirs; import pyrealsense2 as libirs
                cam=self.irscam
                fps,w,h=self.fps[0],self.w,self.h
                context=libirs.context()
                for cand in context.query_devices():
                    cam.sn.append(cand.get_info(libirs.camera_info.serial_number))
                cam.align=libirs.stream.color
                cam.align=libirs.align(cam.align)
                cam.pointcloud=libirs.pointcloud() # point cloud
                for i in range(len(cam.sn)):
                    config=None; pipeline=None
                    pipeline=libirs.pipeline()
                    config=libirs.config()
                    config.enable_device(cam.sn[i])
                    config.enable_stream(libirs.stream.color,w,h,
                                         libirs.format.bgr8,fps)
                    config.enable_stream(libirs.stream.depth,w,h,
                                         libirs.format.z16,fps)
                    cam.config.append(config)
                    cam.pipeline.append(pipeline)
                if cam.sn:
                    tmpl['lib'].append('Intel RealSense')
                    tmpl['dev'].append(cam.sn)
                    cam.init=True
            except Exception: pass
            finally: tmpl=endSpecWrite(tmpl,)
        else: tmpl=endSpecWrite(tmpl,)
        file=ios_t.ID.replace('/','_')+'_info_cam'+'.json'
        path=ios_t.path.parent/'secure'
        path.mkdir(parents=True,exist_ok=True,)
        path=path/file
        with path.open('w',encoding='utf-8',) as f:
            json.dump(tmpl,f,indent=TSP-1)
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def isV4L2Mode(self,no,fmt,w=None,h=None,fps=None,):
        if self.OS!='Linux': return False
        if (w is None) or (h is None): w,h=self.w,self.h
        if fps is None: fps=self.fps[1]
        fmt=str(fmt).upper()
        w,h=int(w),int(h); fps=float(fps)
        try:
            terminal=subprocess.Popen(
                ['v4l2-ctl',f'--device=/dev/video{no}',
                 '--list-formats-ext'],**self.init_cmd)
            sol,_=terminal.communicate()
        except Exception: return False
        if terminal.returncode!=0: return False
        fmtMatch,sizeMatch=False,False
        for cand in sol.splitlines():
            line=cand.strip()
            if line.startswith('['):
                fmtMatch=f"'{fmt}'" in line
                sizeMatch=False
            elif fmtMatch and line.startswith('Size:'):
                sizeMatch=f'{w}x{h}' in line
            elif (fmtMatch and sizeMatch and
                  line.startswith('Interval:') and 'fps' in line):
                try:
                    fpsMode=float(line.split('(',1)[1].split()[0])
                    if abs(fpsMode-fps)<1e-2: return True
                except Exception: pass
        return False

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

class File:
    # ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! ! #
    def __init__(self,):
        self.init=False
        self.ID='raspi5/iotgh'
        self.path=Path(__file__).resolve().parent
        if '--caller' in sys.argv:
            i=sys.argv.index('--caller')
            if i+1<len(sys.argv):
                self.path=Path(sys.argv[i+1]).resolve()
        else:
            self.path=self.path/'legacy'
            self.path.mkdir(parents=True,exist_ok=True,)
        self.path=self.path/'fig'
        self.path.mkdir(parents=True,exist_ok=True,)
        self.tmpl={
            'lib':[],
            'dev':[], # could be dev No. or Intel RealSense cam serial number
            }

# ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ ~ #

cam=CAM(); ios=File()
try:
    cam.initIRS(ios,)
    cam.beginREC(ios,)
except KeyboardInterrupt: sys.exit(130) # only manual interrupt


