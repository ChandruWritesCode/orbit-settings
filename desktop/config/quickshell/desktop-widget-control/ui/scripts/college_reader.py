"""Local importer for IIIT Kottayam CSE Batch 2 weekly schedules."""
import datetime,json,os,re,subprocess as sp,sys,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
DAYS="Mon Tue Wed Thu Fri Sat Sun".split()
KINDS=['LEC','TUT','LAB']
def require(test,msg):
    if not test:raise ValueError(msg)
def minute(s):
    h,m=map(int,s.split(':'));require(0<=h<24 and 0<=m<60,'Invalid time')
    return 60*h+m
def stamp(m):return f'{m//60:02d}:{m%60:02d}'
def parse(path):
    path=Path(path).resolve()
    require(path.is_file() and path.stat().st_size<=30*1024**2,'Select a PDF up to 30 MB.')
    p=sp.run(['pdftotext','-bbox','-enc','UTF-8',str(path),'-'],capture_output=True,timeout=22)
    require(not p.returncode,'Could not read the PDF. Use an unencrypted timetable.')
    pages=ET.fromstring(p.stdout).findall('.//{*}page')
    found=[]
    for no,pg in enumerate(pages,1):
        words=sorted([((float(w.get('xMin'))+float(w.get('xMax')))/2,float(w.get('yMin')),w.text.strip()) for w in pg.findall('.//{*}word') if w.text],key=lambda w:(w[1],w[0]))
        for x,y,t in words:
            if t.lower()!='batch':continue
            title=' '.join(c for a,b,c in sorted(words) if abs(b-y)<2)
            m=re.fullmatch(r'(?:B\.?\s*Tech\.?\s+(?:in\s+)?)?CSE\s+Semester\s+(\d+)\s+Batch\s+0?2',title,re.I)
            if m:found.append((no,words,int(m[1])))
    require(len(found)==1,'Expected exactly one CSE Batch 2 page. Scans, unrelated batches and ambiguous PDFs are rejected.')
    no,w,sem=found[0]
    headers=[(x,y,s) for x,y,s in w if s in DAYS]
    require([s for x,y,s in headers][:5]==DAYS[:5] and len(headers)==len(set(s for x,y,s in headers)),'Weekday grid not recognized.')
    dy=min(b[1]-a[1] for a,b in zip(headers,headers[1:]))
    boundary=headers[-1][1]+dy*.6
    times=[]
    for x,y,t in w:
        m=re.fullmatch(r'(\d\d?:\d\d)[–—-](\d\d?:\d\d)',t)
        if m and y<headers[0][1]:times.append((x,minute(m[1]),minute(m[2])))
    times.sort()
    require(3<=len(times)<=14 and all(a<b for x,a,b in times) and all(a[2]<=b[1] for a,b in zip(times,times[1:])),'Period boundaries not recognized.')
    spacing=min(b[0]-a[0] for a,b in zip(times,times[1:]))
    def code(s):return re.fullmatch('[A-Z]{2,6}[0-9]{3,4}[A-Z]?',s)
    courses={}
    for x,y,t in w:
        if y<boundary or not code(t):continue
        line=[s for a,b,s in sorted(w) if abs(b-y)<2 and a>x]
        idx=next((i for i,s in enumerate(line) if re.fullmatch(r'\d+-\d+-\d+',s)),0)
        require(idx>0 and len(line)>idx+3 and t not in courses,'Cannot read course key for '+t)
        courses[t]=dict(name=' '.join(line[:idx]),ltp=list(map(int,line[idx].split('-'))),initials=line[idx+2],faculty=' '.join(line[idx+3:]).lstrip('—–- '))
    require(courses,'Course and faculty table not found.')
    week=[[] for _ in range(7)]
    totals=Counter()
    for _,y,d in headers:
        cells=[(x,b,t) for x,b,t in w if abs(b-y)<dy*.45]
        slots=week[DAYS.index(d)]
        for x,b,t in sorted(cells):
            if not code(t):continue
            require(t in courses,'Missing course '+t)
            near=[(a,z,s) for a,z,s in cells if abs(a-x)<spacing*.41 and z>b+1]
            kinds=[(z,s) for a,z,s in near if s in KINDS]
            require(len(kinds)==1,'Unrecognized session type for '+d+' '+t)
            z,k=kinds[0]
            faculty=' '.join(s for a,r,s in sorted(near) if r<z-1)
            room=' '.join(s for a,r,s in sorted(near) if abs(r-z)<2 and s not in KINDS+['·','•','-'])
            require(room and faculty==courses[t]['initials'],d+' '+t+' room or instructor unclear')
            choices=[(abs(x-u),i,i) for i,(u,_,_) in enumerate(times)]
            if k=='LAB':
                choices.extend((abs(x-(a[0]+h[0])/2),i,i+1) for i,(a,h) in enumerate(zip(times,times[1:])) if h[1]-a[2]<30)
            dist,i,j=min(choices)
            require(dist<spacing*.22 and (not slots or slots[-1]['end']<=times[i][1]),'Unclear or overlapping periods on '+d)
            slots.append(dict(code=t,kind=k,room=room,start=times[i][1],end=times[j][2],first=i+1,last=j+1))
            totals[t,k]+=j-i+1
        require(len(slots)==sum(s in KINDS for _,_,s in cells),'Unassigned session on '+d)
    for t,v in courses.items():
        require([totals[t,k] for k in KINDS]==v['ltp'],'Period totals differ from the course key for '+t)
    require(sum(map(len,week))>0,'Empty schedule')
    return dict(version=1,semester=sem,batch=2,branch="CSE",page=no,week=week,courses=courses,term=' '.join(t for _,y,t in w if y<headers[0][1] and re.fullmatch(r"20\d\d[-–']+\d{2,4}",t)),imported=str(datetime.date.today()))
def summary(v):
    lines=[f"CSE · Batch 2 · Semester {v['semester']} · Page {v['page']}",f"{sum(map(len,v['week']))} sessions · {len(v['courses'])} courses"]
    for day,rows in zip(DAYS,v['week']):
        if rows:lines.append(day+"   "+stamp(rows[0]['start'])+" – "+stamp(rows[-1]['end'])+"   "+' · '.join(x['code']+(' LAB' if x['kind']=='LAB' else '') for x in rows))
    return '\n'.join(lines)
def write(path,raw):
    with tempfile.NamedTemporaryFile('wb',dir=path.parent,delete=False) as f:f.write(raw)
    os.replace(f.name,path)
def pick():
    dest=Path(os.getenv('DWC_CONFIG_DIR',Path(os.getenv('XDG_CONFIG_HOME',Path.home()/'.config'))/'desktop-widget-control'))/'orbit-cse2.json'
    prev=dest.with_suffix('.prev')
    def dialog(*args):return sp.run(['zenity','--title=Orbit · CSE Batch 2',*args],capture_output=True,text=True)
    try:
        undo=sys.argv[1]=='restore'
        if undo:
            require(prev.is_file(),"No earlier timetable saved yet.")
            v=json.loads(prev.read_text())
        else:
            q=dialog('--file-selection','--file-filter=Timetable | *.pdf *.PDF *.pdf*')
            if q.returncode:return
            v=parse(q.stdout.rstrip('\n'))
        if dialog('--question','--no-markup','--width=640','--text='+summary(v)+'\n\nReplace the current weekly timetable?','--ok-label=Use schedule').returncode:return
        if dest.exists():write(prev,dest.read_bytes())
        write(dest,json.dumps(v,ensure_ascii=False).encode())
    except Exception as e:dialog('--error','--no-markup','--text='+str(e)+'\nCurrent timetable kept.')
    finally:
        if len(sys.argv)>2:
            for args in [['edit'],['select',sys.argv[2]]]:
                sp.run(['qs','ipc','-c','desktop-widget-control','call','desktopWidgets',*args],timeout=5)
if __name__=='__main__':pick()
