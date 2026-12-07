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
import numpy as np; TSP=np.uint8(3)
import random; import shutil; import zipfile
from pathlib import Path

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
name_dataset='train_roi_lcd_read_20260420'
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

class Model:
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    class Extension:
        def __init__(self,):
            self.dataset='.zip'
            self.image={'.bmp','.jpeg','.jpg','.png',}
            self.label='.txt'
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    class Train:
        def __init__(self,ext_t,):
            self.ext=ext_t
            self.name=globals().get('name_dataset',None)
# - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #
        def writeline(self,path,line,):
            with open(path,'w',encoding='utf-8') as f:
                for cand in line:
                    f.write(str(cand).replace('\\','/')+'\n')
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    class Valid:
        def __init__(self,ext_t,):
            self.ext=ext_t
            self.act=True # activate
            self.random=42 # fix the validation sample order for each time
            self.ratio=float(0.2) # how much percentage samples will be kept for validation
# - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - #
    def __init__(self,):
        self.train=self.Train(ext_t=self.Extension())
        self.valid=self.Valid(ext_t=self.Extension())
        self.path=Path(__file__).resolve().parent
        if not self.train.name: return
        # step 1: extract training dataset
        self.train.path=self.path/self.train.name
        path=self.path/f'{self.train.name}{self.train.ext.dataset}'
        if self.train.path.exists(): shutil.rmtree(self.train.path)
        self.train.path.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(path,'r') as zf:
            zf.extractall(self.train.path)
        # step 2: purify data, exclude all the data without labels
        for cand in self.train.path.iterdir():
            if cand.is_file():
                tmp=self.train.path/'__tmp__'
                if cand.name.lower()=='train.txt' and cand.name!='train.txt':
                    cand.rename(tmp); tmp.rename(self.train.path/'train.txt')
                elif cand.name.lower()=='val.txt' and cand.name!='val.txt':
                    cand.rename(tmp); tmp.rename(self.train.path/'val.txt')
        path=[self.train.path/'images',
              self.train.path/'labels',]
        for i in range(len(path)):
            for cand in path[i].iterdir():
                if cand.is_dir():
                    tmp=path[i]/'__tmp__'
                    if cand.name.lower()=='train' and cand.name!='train':
                        cand.rename(tmp); tmp.rename(path[i]/'train')
                    elif cand.name.lower()=='val' and cand.name!='val':
                        cand.rename(tmp); tmp.rename(path[i]/'val')
        for i in range(len(path)): path[i]=path[i]/'train'
        f=[]; file=[]; txt=[]
        file.append(sorted([cand for cand in path[0].iterdir() if cand.suffix.lower() in self.train.ext.image]))
        file.append(sorted([cand for cand in path[1].iterdir() if cand.suffix.lower()==self.train.ext.label]))
        for i in range(len(file)):
            f.append({cand.stem:cand for cand in file[i]})
        file=sorted(set(f[0]) & set(f[1]))
        # step 3: classifiy training and valid datasets
        if self.valid.act:
            random.seed(self.valid.random)
            random.shuffle(file)
            if len(file)>TSP**2:
                n=max(1,int(len(file)*self.valid.ratio))
                train=sorted(file[n:]); valid=sorted(file[:n])
            else: train=sorted(file); valid=[]
        else: train=sorted(file); valid=[]
        # step 4: uniform section 2, change capital to lowercase
        path=[self.train.path/'images'/'train',
              self.train.path/'labels'/'train',
              self.train.path/'images'/'val',
              self.train.path/'labels'/'val',]
        for cand in path[:2]:
            cand.mkdir(parents=True,exist_ok=True)
        for cand in path[2:]:
            if cand.exists():
                shutil.rmtree(cand)
            if valid: cand.mkdir(parents=True,exist_ok=True)
        for cand in train:
            for i in range(len(f)):
                if f[i][cand]!=path[i]/f[i][cand].name:
                    shutil.copy2(f[i][cand],path[i]/f[i][cand].name)
        if valid:
            for cand in valid:
                for i in range(len(f)):
                    if f[i][cand]!=path[2+i]/f[i][cand].name:
                        shutil.copy2(f[i][cand],path[2+i]/f[i][cand].name)
        # step 5: rewrite train.txt and val.txt
        txt.append([(self.train.path/'images'/'train'/f[0][cand].name).resolve().as_posix() for cand in train])
        self.train.writeline(self.train.path/'train.txt',txt[-1])
        if valid:
            txt.append([(self.train.path/'images'/'val'/f[0][cand].name).resolve().as_posix() for cand in valid])
        else: txt.append(txt[-1])
        self.train.writeline(self.train.path/'val.txt',txt[-1])
        # step 6: rewrite data.yaml file
        path=self.train.path/'data.yaml'; txt=[]
        if path.exists():
            with open(path,'r',encoding='utf-8') as f:
                txt=f.readlines()
        root=self.train.path.resolve().as_posix()
        for i in range(len(txt)-1,-1,-1):
            key=txt[i].lstrip().lower()
            if key.startswith('path:'): txt[i]=f'path: {root}\n'
            elif key.startswith('train:'): txt[i]='train: train.txt\n'
            elif key.startswith('val:'):
                if valid: txt[i]='val: val.txt\n'
                else: txt.pop(i)
        if not any(cand.lstrip().lower().startswith('path:') for cand in txt):
            txt.insert(0,f'path: {root}\n')
        if not any(cand.lstrip().lower().startswith('train:') for cand in txt):
            txt.append('train: train.txt\n')
        if not any(cand.lstrip().lower().startswith('val:') for cand in txt):
            txt.append('val: val.txt\n')
        with open(path,'w',encoding='utf-8') as f:
            f.writelines(txt)
# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #
    def gen(self,):
        name_train=self.train.name
        name_model=name_train.replace('train','model',1) if name_train.startswith('train') else f'model_{name_train}'
        path_cmd=self.path/'cmd_gen_mod.txt'
        path_yaml=(self.train.path/'data.yaml').resolve()
        path_mod=self.path.resolve()
        cmd=[]
        cmd.append('conda activate yolo')
        cmd.append(f'cd /d "{path_mod}"')
        cmd.append(
            f'yolo detect train model=yolov8n.pt '
            f'data="{path_yaml}" '
            f'project="{path_mod}" '
            f'name="{name_model}"')
        with open(path_cmd,'w',encoding='utf-8') as f:
            f.write('\n'.join(cmd))

# # # # # # # # # # # # # # # # # # # # # # # # # # # # # # # #

mod=Model()
mod.gen()


