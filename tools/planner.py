# SPDX-License-Identifier: GPL-3.0-only
import json,re,sys
from pathlib import Path
# Run with python3 tools/planner.py from the repository root.
from reference import records,spec,status,docs
ideas=[]
for line in (docs/'OPTIONS.md').read_text().splitlines():
 if line.startswith('## '):group=line[3:]
 if line.startswith('- **'):
    code,name,desc=re.match(r'- \*\*(.+?)\*\* (.*?) — (.*)',line).groups()
    ideas.append([code,name,group,desc])
allrows=[ideas,[[k,k.split('.')[-1],k.split('.')[0],t+' · Needs compatibility testing'] for k,t in spec.items() if status(k)=='Candidate'],[[k,n,p,t+' · Preset → '+v] for p,n,k,t,v in records]]
template=(Path(__file__).parent/'planner.html.in').read_text()
(docs/'Orbit-Feature-Planner.html').write_text(template.replace('__DATA__',json.dumps(allrows,ensure_ascii=False).replace('<','\\u003c')))
