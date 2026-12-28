"""IIIT Kottayam academic calendar, local-only PDF import."""
from pathlib import Path
import calendar,datetime as dt,json,os,re,subprocess as sp,sys,tempfile,xml.etree.ElementTree as ET
def check(ok,msg):
    if not ok:raise ValueError(msg)
def parse(path):
    path=Path(path).resolve()
    check(path.is_file() and path.stat().st_size<32*1024**2,'Use a text PDF under 32 MB.')
    p=sp.run(['pdftotext','-bbox','-enc','UTF-8',str(path),'-'],capture_output=True,timeout=20,check=True)
    grids=[]
    for page in ET.fromstring(p.stdout).findall('.//{*}page'):
        words=sorted([(float(w.get('yMin')), (float(w.get('xMin'))+float(w.get('xMax')))/2,w.text.strip()) for w in page.findall('.//{*}word') if w.text])
        title=' '.join(t for y,x,t in words[:55]).upper()
        if 'KOTTAYAM' in title and 'ACADEMIC CALENDAR' in title and re.search(r'SEMESTER[ -]+(?:IV|4)\b',title):grids.append((words,title))
    check(len(grids)==1,'Select one IIIT Kottayam Semester IV academic calendar with selectable text.')
    words,title=grids[0]
    goal=re.search(r'1 TO (\d+) INDICATE INSTRUCTIONAL DAYS',title)
    check(goal,'Missing instructional day total.')
    count=int(goal[1])
    hdr=[(y,x,t) for y,x,t in words if re.fullmatch('[A-Za-z]{3}-[0-9]{2,4}',t)]
    check(3<=len(hdr)<=10,'Unrecognized month headers.')
    y0=hdr[0][0]
    cols=sorted(x for y,x,t in words if abs(y-y0)<3 and t=='Date')
    check(len(cols)==len(hdr),'Month columns unclear.')
    gap=min(b-a for a,b in zip(cols,cols[1:]))
    anchors=[(y,t) for y,x,t in words if x<cols[0]-gap*.12 and y>y0 and t in calendar.day_abbr]
    check(28<=len(anchors)<=38,'Weekday grid unclear.')
    days={}; notices={}; labels={};allDates=[]
    for col,(_,mid,h) in zip(cols,sorted(hdr,key=lambda r:r[1])):
        mo,yr=h.split('-')
        m=list(calendar.month_abbr).index(mo.title());yr=2000+int(yr)%100
        check(.35*gap<mid-col<.75*gap,'Column alignment changed.')
        rows={}
        for y,x,t in words:
            if y<anchors[0][0]-1 or y>anchors[-1][0]+1 or abs(x-col)>gap*.085 or not t.isdigit():continue
            date=dt.date(yr,m,int(t))
            check(any(abs(a-y)<3 and day==calendar.day_abbr[date.weekday()] for a,day in anchors),'Weekday mismatch for '+str(date))
            rows[y]=date
        check(len(set(rows.values()))==calendar.monthrange(yr,m)[1],'Incomplete month '+h)
        cells=[(y,x,t) for y,x,t in words if min(rows)-gap*.2<=y<=max(rows)+gap*.08 and col+gap*.109<x<col+gap*.9]
        marks=[(y,int(t)) for y,x,t in cells if t.isdigit() and abs(x-mid)<gap*.09]
        # The teaching ordinal may sit above several lines of committee notes.
        # Assign ordinals in order to distinct date rows, minimizing baseline error.
        paths={-1:(0,[])}
        for baseline,n in marks:
            nxt={}
            for y in sorted(rows):
                if not -gap*.035<=y-baseline<=gap*.24:continue
                choices=[(cost+abs(y-baseline),seq+[(y,n)]) for last,(cost,seq) in paths.items() if last<y]
                if choices:nxt[y]=min(choices)
            check(nxt,'Cannot place teaching day '+str(n))
            paths=nxt
        assigned=dict(min(paths.values())[1])
        for y,date in sorted(rows.items()):
            key=date.isoformat();allDates.append(key)
            if y in assigned:
                n=assigned[y]
                check(n not in days,'Duplicate teaching day')
                days[n]=key
                if any(t=='Mid' and abs(a-y)<gap*.08 for a,x,t in cells) and any(t=='Examination' and abs(a-y)<gap*.11 for a,x,t in cells):notices[key]='Midterm exams start · check exam slots'
            else:
                label=' '.join(t for a,x,t in cells if abs(a-y)<gap*.081 and not t.isdigit())
                if label:labels[key]=label
    check(0<count<=250 and sorted(days)==list(range(1,count+1)) and list(days.values())==sorted(days.values()),'Teaching days do not match the printed total.')
    check(allDates==sorted(set(allDates)) and (dt.date.fromisoformat(allDates[-1])-dt.date.fromisoformat(allDates[0])).days+1==len(allDates),'Missing calendar dates.')
    events={};span=None
    for k in allDates:
        label=labels.get(k,'')
        if k in days.values():span=None;continue
        if re.search('Sports Meet Starts|Cultural Fest Starts|Mid Semester Examination Starts|End Semester Examination Starts',label,re.I):
            span=label.split(' Starts')[0]
        if span:events[k]=['event',span]
        if re.search('Sports Meet Ends|Cultural Fest Ends|Semester Ends',label,re.I):span=None
        elif 'Buffer Day' in label:events[k]=['event','Buffer day']
        elif label and not re.search(r'Exam|Grade|Result|Class Committee|Registration|Submission|project|Starts|Ends|review|attendance|meeting|\bfor\b',label,re.I):
            events[k]=['holiday',label]
    return dict(start=allDates[0],end=allDates[-1],days=list(days.values()),events=events,notices=notices)
def write(p,b):
    with tempfile.NamedTemporaryFile('wb',dir=p.parent,delete=False) as f:f.write(b)
    os.replace(f.name,p)
def pick():
    dest=Path(os.getenv('DWC_CONFIG_DIR',Path(os.getenv('XDG_CONFIG_HOME',Path.home()/'.config'))/'desktop-widget-control'))/'orbit-academic.json'
    prev=dest.with_suffix('.prev')
    def dlg(*args):return sp.run(['zenity','--title=Academic calendar · CSE Batch 2',*args],capture_output=True,text=True)
    try:
        if sys.argv[1]=='restore':
            check(prev.exists(),'No previous academic calendar yet.')
            v=json.loads(prev.read_text())
        else:
            q=dlg('--file-selection','--file-filter=Calendar | *.pdf* *.PDF*')
            if q.returncode:return
            v=parse(q.stdout.rstrip('\n'))
        msg=[v['start']+' to '+v['end'],str(len(v['days']))+' teaching days · '+v['days'][0]+' to '+v['days'][-1],'']
        last=''
        for k,(typ,name) in v['events'].items():
            if name!=last:msg.append(k+'    '+name)
            last=name
        msg+=['','* Moon sighting may change dates.','Replace the academic calendar? Your weekly timetable stays unchanged.']
        if dlg('--question','--no-markup','--width=530','--text='+'\n'.join(msg),'--ok-label=Use calendar').returncode:return
        if dest.exists():write(prev,dest.read_bytes())
        write(dest,json.dumps(v).encode())
    except Exception as e:dlg('--error','--no-markup','--text='+str(e)[:200]+'\nCurrent calendar kept.')
    finally:
        if len(sys.argv)>2:
            for args in [['edit'],['select',sys.argv[2]]]:sp.run(['qs','ipc','-c','desktop-widget-control','call','desktopWidgets',*args],timeout=5)
if __name__=='__main__':pick()
