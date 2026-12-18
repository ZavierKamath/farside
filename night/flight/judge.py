"""Fly a saved program. Keep reference scoring independent of its sensor pipeline."""
from copy import deepcopy
from itertools import groupby

from engines import session
from engines.starters import FLIGHT
from .cases import HOOKS, PRACTICE, SETS, explain, simulate, verdict


class Fault(Exception):
    """A broken instrument stops the flight at its original input."""


def fly(lang, files, opened, level, selected, practice=False, *, inherited=False):
    with session(lang, files, FLIGHT + opened, inherited=inherited) as batch:
        try:
            return Flight(batch, inherited).run(level, selected, practice)
        except Fault as fault:
            return fault.args[0]


class Flight:
    def __init__(self, batch, inherited):
        self.batch = batch
        self.inherited = inherited
        self.trace = {}

    def calls(self, jobs, *, sensors=False):
        if not jobs:
            return [], ''
        pairs = [(HOOKS[i] if i >= 0 else 'clean', case['args']) for i, n, case in jobs]
        result = self.batch(pairs)
        if result['error']:
            if 'failed_index' in result:
                i, n, case = jobs[result['failed_index']]
                if i >= 0:
                    result.update(level=i, case=n, problem=case)
            raise Fault(result)
        if sensors:
            for (i,n,case), call, actual in zip(jobs,pairs,result['answers'],strict=True):
                name = call[0]
                if actual != case['expected']:
                    log = self.batch([call])['log']
                    if i < 0:
                        raise Fault(dict(error=f"clean({case['args'][0]}) → {actual}. Expected {case['expected']}. Check the calibration copied from the Moon.",log=log))
                    raise Fault(self.miss(i,n,case,actual,log))
                entry=self.trace.setdefault(name,dict(name=name,count=0,sample=case))
                entry['count']+=1
        return result['answers'],result['log']

    def miss(self,i,n,case,actual,log):
        result={'pass':False,'level':i,'case':n,'answer':actual,'problem':case,'log':log,
                'detail':explain(i,case,actual),'trace':list(self.trace.values())}
        if i in (2,5,6):
            result['flight']=simulate(i,case,actual)
        return result

    def measure(self,i,inputs):
        return self.calls([(i,None,dict(level=i,args=args,expected=value)) for args,value in inputs],sensors=True)[0]

    def wind(self,rows):
        instruments=[]
        for lane in zip(*rows):
            reports=[]
            pos=0
            for offset,group in groupby(lane):
                length=len(list(group))
                if offset not in (0,9):reports.append([pos,pos+length-1,offset])
                pos+=length
            # Two oppositely moving fronts cancel over their overlap.
            middle=len(rows)//2
            reports.extend([[0,len(rows)-1,1],[0,middle,-1]])
            if middle+1<len(rows):reports.append([middle+1,len(rows)-1,-1])
            instruments.append(([len(rows),reports],[0 if n==9 else n for n in lane]))
        lanes=self.measure(1,instruments)
        return [[9 if n==9 else lanes[j][i] for j,n in enumerate(row)] for i,row in enumerate(rows)]

    def camera(self,light):
        # The scan has a bright border. A single connected strip contributes
        # one extra unit of light. Measure everything else from camera shake.
        w=len(light[0])+2
        scan=[[0]*w for _ in range(len(light)+2)]
        best=[]
        for j,column in enumerate(zip(*light)):
            run=[]
            for i,value in enumerate(column):
                if value>1:
                    run.append((i+1)*w+j+1)
                    if len(run)>len(best):best=run.copy()
                else:run=[]
        for pos in best:scan[pos//w][pos%w]=1
        if self.inherited:
            # A Moon graduate's own clean() calibrates both shades of film.
            shades=self.measure(-1,[([[v,v+1,228,v-1,v]],v) for v in (6,18)])
            scan=[[int(shades[v]<10) for v in row] for row in scan]
        dark=set(self.measure(4,[([scan],best)])[0])
        offsets=[]
        for i,row in enumerate(light):
            for j,brightness in enumerate(row):
                n=brightness-int((i+1)*w+j+1 in best)
                if brightness==0:continue  # blacked-out camera cell
                shift=(i+j)%5
                samples=[shift+k%2 for k in range(n)]+[shift+8]
                offsets.append(([samples,1],[0,n-1]))
        windows=iter(self.measure(3,offsets))
        def exposure(i,j):
            if light[i][j]==0:return 0
            a,b=next(windows)
            return b-a+1+int((i+1)*w+j+1 in dark)
        return [[exposure(i,j) for j in range(len(row))] for i,row in enumerate(light)]

    def airframe(self, case, answer, playback):
        # Route through real actuator calls, not just the oracle's route.
        start, wind = case['args'][:2]
        path=playback['path']
        calls=[([here,cmd,wind[i]],there) for i,(here,cmd,there) in enumerate(zip([start]+path,answer,path))]
        playback['path']=self.measure(0,calls)
        if case['level']!=6 or playback.get('worst') is None or not playback.get('recovery'):
            return
        # Fly the observed worst diversion using the player's survey planner.
        # The remaining exposure immediately after a burn is forced to coast.
        _,_,light,fuel,gust=case['args']
        j=playback['worst'];k=j+1
        if not 0<=j<len(path) or len(playback['recovery'])!=len(wind):return
        lane=playback['path'][j]+gust[j]
        if not 0<=lane<len(wind[0]):return
        prefix=path[:j]+[lane]
        commands=answer[:k]
        if answer[j] and k<len(wind):
            prefix+=self.measure(0,[([lane,0,wind[k]],playback['recovery'][k])]);k+=1;commands+=[0]
        if k<len(wind):
            left=fuel-sum(map(abs,commands))
            args=[prefix[-1],wind[k:],light[k:],left]
            expected=playback['commands'][k:]
            score=sum(row[y] for row,y in zip(light[k:],playback['recovery'][k:]))
            recovery=dict(level=5,args=args,expected=expected,score=score)
            job=(5,None,recovery)
            [actual],log=self.calls([job])
            if not verdict(recovery,actual):raise Fault(self.miss(5,None,recovery,actual,log))
            self.trace['survey']=dict(name='survey',count=1,sample={**recovery,'expected':actual})
            prefix+=simulate(5,recovery,actual)['path'];commands+=actual
        playback.update(recovery=prefix,commands=commands)

    def run(self,level,selected,practice):
        cases=[PRACTICE[level]] if practice else SETS[level]
        # Fly the selected call first. After it passes, the story exposure is
        # the one shown in the sky; keep the chosen call's prints in Output.
        def instrument(n):
            case=deepcopy(cases[n]);args=case['args']
            if level in (2,5,6):args[1]=self.wind(args[1])
            if level in (5,6):args[2]=self.camera(args[2])
            job=(level,n,case)
            [actual],log=self.calls([job])
            if not verdict(case,actual):raise Fault(self.miss(*job,actual,log))
            return dict(case=n,problem=case,answer=actual,log=log)
        focus=instrument(selected)
        checks=[] if practice else [(i,n,c) for i in range(level,-1,-1) for n,c in enumerate(SETS[i]) if i!=level or n not in (selected,0)]
        answers,_=self.calls(checks)
        for job,actual in zip(checks,answers,strict=True):
            if not verdict(job[2],actual):
                _,log=self.calls([job]);raise Fault(self.miss(*job,actual,log))
        if selected:
            self.trace.clear()
            story=instrument(0)
        else:story=focus
        if level in (2,5,6):
            movement=simulate(level,story['problem'],story['answer'])
            self.airframe(story['problem'],story['answer'],movement)
            story['flight']=movement
        return {**story,'level':level,'pass':True,'focus':focus if selected else None,
                'trace':list(self.trace.values()),'checked':len(checks)+1+int(bool(selected))}
