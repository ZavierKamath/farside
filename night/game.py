"""Chapter state and grading, shared by the browser and terminal."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from random import Random
from threading import Lock

from engines import LANGUAGES, run, starter
from observations import HOOKS, SETS, scan, verdict


class Conflict(Exception):
    pass


def atomic(path, text):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=path.parent,delete=False) as f:
        f.write(text)
    os.replace(f.name,path)


def revision(files):
    return hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()


def valid_path(name):
    parts=name.split('/')
    return len(parts)<=6 and all(re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,90}',part) for part in parts)


class Project:
    def __init__(self, home, lang):
        self.lang=lang
        self.main=LANGUAGES[lang]['main']
        self.root=Path(home).expanduser().resolve()/lang
        self.meta=self.root/'.night'
        self.progress=self.meta/'progress.json'
        self.lock=Lock()
        self.state={'level':0,'opened':0,'wins':[]}
        if self.root.is_symlink(): raise ValueError('Project folders cannot be links.')
        if self.progress.exists():
            self.state.update(json.loads(self.progress.read_text()))
        else:
            if not (self.root/self.main).exists():atomic(self.root/self.main,starter(lang,0))
            self.save()

    def save(self):atomic(self.progress,json.dumps(self.state))

    def snapshot(self):
        files={}
        for folder,dirs,names in os.walk(self.root):
            dirs[:]=[d for d in dirs if d not in {'target','node_modules','__pycache__','bin','obj','build','vendor'} and not d.startswith('.') and not (Path(folder)/d).is_symlink()]
            for leaf in names:
                path=Path(folder)/leaf
                name=path.relative_to(self.root).as_posix()
                if not valid_path(name) or path.is_symlink() or not path.is_file():continue
                if path.suffix not in '.py .mjs .js .cjs .ts .mts .rs .h .hpp .c .cc .cpp .cxx .java .lua .go .rb .cs .php .kt .zig .toml .json .mod .sum .txt .md .swift .sh'.split() and name!=self.main:continue
                if path.stat().st_size>512000:raise ValueError(f'{name} is too large. Keep source files under 512 KB.')
                files[name]=path.read_text(encoding='utf8')
                if len(files)>128:raise ValueError('Use at most 128 source files in one project.')
        return files

    def info(self,files=None):
        files=self.snapshot() if files is None else files
        return dict(self.state,path=str(self.root),files=files,rev=revision(files),main=self.main,lang=self.lang)

    def snapshot_win(self,level):return self.meta/f'{level}.json'

    def act(self,q):
        with self.lock:
            files=self.snapshot();op=q['op'];level=self.state['level']
            if op=='load':return self.info(files)
            if op=='sync':return {} if q['rev']==revision(files) else self.info(files)
            if q['rev']!=revision(files):raise Conflict('Files changed on disk.')
            if op=='save':
                name=q['name'];text=q['text']
                if not valid_path(name) or not isinstance(text,str) or len(text.encode())>512000:raise ValueError('Use a short filename and at most 512 KB of text.')
                path=self.root/name
                if path.resolve()!=path or (name not in files and path.exists()):raise ValueError('Choose another filename.')
                if q.get('create') and name in files:raise ValueError('That file already exists.')
                atomic(path,text)
                if name not in self.snapshot():
                    path.unlink();raise ValueError('Choose a source file extension.')
            elif op=='move':
                target=q['level']
                if type(target)is not int or not 0<=target<len(HOOKS) or (target and target-1 not in self.state['wins']):raise ValueError('That observation is not available yet.')
                if target>self.state['opened']:
                    if self.main not in files:raise ValueError(f'Restore {self.main} before continuing.')
                    segment=starter(self.lang,target)
                    if not files[self.main].endswith(segment):atomic(self.root/self.main,files[self.main].rstrip()+'\n\n'+segment.lstrip('\n'))
                    self.state['opened']=target
                self.state['level']=target;self.save()
            elif op=='run':
                answer=observe(self.lang,files,self.state['opened'],level,q.get('case',0))
                if answer.get('pass') and revision(self.snapshot())==q['rev']:
                    if level not in self.state['wins']:self.state['wins'].append(level)
                    atomic(self.snapshot_win(level),json.dumps(files));self.save()
                return dict(answer,wins=self.state['wins'])
            elif op=='read_win':
                return {'files':json.loads(self.snapshot_win(q['level']).read_text())}
            else:raise ValueError('Unknown action')
            return self.info()


def observe(lang,files,opened,level,selected):
    tests=SETS[level];sample=tests[selected]
    # Run the focused observation in isolation. Only its prints reach the console.
    def batch(calls):return run(lang,files,calls,opened)
    def failure(i,n,case,got,log,**kw):
        return dict({'pass':False,'level':i,'case':n,'problem':case,'answer':got,'log':log},**kw)
    def single(i,case):return batch([(HOOKS[i],case['args'])])
    result=single(level,sample)
    if result['error']:return result
    log=result['log'];got=result['answers'][0]
    if not verdict(sample,got):return failure(level,selected,sample,got,log)
    # Run the actual optics on the tracking exposures before using the detected
    # stars downstream. This also catches an old helper broken by a refactor.
    checks=[]
    if level in (3,6):
        rng=Random(904)
        for frame in tests[0]['args'][1]:
            checks.append((1,None,dict(args=[scan(frame,84,rng)],expected=frame)))
    for i in range(level,-1,-1):
        for n,case in enumerate(SETS[i]):
            if i!=level or n!=selected:checks.append((i,n,case))
    rest=batch([(HOOKS[i],test['args']) for i,n,test in checks])
    if rest['error']:return rest
    for (i,n,test),actual in zip(checks,rest['answers'],strict=True):
        if not verdict(test,actual):
            debug=single(i,test)
            return failure(i,n,test,actual,debug['log'],prior=True)
    return {'pass':True,'level':level,'case':selected,'problem':sample,'answer':got,'log':log,'checked':len(checks)+1}
