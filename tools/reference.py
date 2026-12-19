# SPDX-License-Identifier: GPL-3.0-only
"""Build the public references from static field declarations, never a home directory."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import orbit as o
docs=root/'docs'
fields=o.fields
profile=o.load_preset()['settings']
spec=json.loads((docs/'caelestia-2.5.json').read_text())
def clean(s):
    return str(s).replace('|','&#124;').replace('\n',' ')
def fmt(c,k):
    if isinstance(c,tuple):
        a,b,step,unit=c
        return f'{a} … {b} {unit.strip()} · step {step}' if unit!='%' else f'{a*100:g} … {b*100:g}% · step {step*100:g}%'
    if isinstance(c,dict):return ', '.join(str(n)+' = '+v for n,v in c.items())
    if isinstance(c,list):return 'Installed apps' if k in {'terminal','fileExplorer','editor','audioSettings','browser'} else ', '.join(c)
    return {None:'On / off','key':'Key combination','asset':'Local image','customKeys':'Shortcut editor','text':'Text','clip':'Local video','seed':'Accent colour','colour':'Border colour'}.get(c,str(c))
def val(k):
    if k not in profile:return 'Local choice'
    v=profile[k]
    if isinstance(v,list):return ', '.join(v) or 'Unassigned'
    return {True:'On',False:'Off'}[v] if type(v)==bool else str(v)
def status(k):
    if 'j.'+k in fields:return fields['j.'+k][0]
    if k in ('bar.statusIcons','general.idle.timeouts'):return 'Partial list editor'
    return 'Candidate'
head=['# Control reference','',f'{len(fields)} fields across {len(o.pages)} pages in the review build. The original installation has 335 fields on 20 pages. The public build adds Studio, Presets and an explicit layout selector. Buttons and individual expanded keyboard combinations are counted separately from fields.','',
      'The last column uses stored values from the bundled preset. Percentage sliders store fractions, so 0.5 means 50%. Time units follow the field specification. App names are symbolic choices resolved locally. Local choice means the preset leaves that field alone. Availability depends on the configuration.','',
      'See [Usage](USAGE.md) for immediate actions, [the preset](PRESET.md) for opt-in sections and [the shell inventory](SHELL.md) for the native property map.','']
records=[]
for p,(_,desc) in o.pages.items():
    head+=['## '+p,'',desc+'.','']
    rows=[(k,f) for k,f in fields.items() if f[0]==p]
    if not rows:
        head+=['See [preset workflow](PRESET.md).' if p=='Presets' else 'See [Studio](STUDIO.md).' if p=='Studio' else 'See [restore procedure](USAGE.md#backups-and-recovery).','']
        continue
    head+=['| Group | Control | Field | Input | Preset |','|---|---|---|---|---|']
    for k,(_,g,name,default,c,hint) in rows:
        specifier=fmt(c,k)
        description=name+(' · '+hint if hint else '')
        head.append('| '+' | '.join(map(clean,[g,description,'`'+k+'`',specifier,val(k)]))+' |')
        records.append([p+' / '+g,name,k,specifier,val(k)])
    head+=['']
(docs/'SETTINGS.md').write_text('\n'.join(head)+'\n')
n=sum(status(k)=='Candidate' for k in spec)
lines=['# Caelestia 2.5 property inventory','',
       f'{len(spec)} paths in the Fedora 2.5.0 QML tooling description, including {len(spec)-n-2} direct Orbit fields, two partially supported lists and {n} candidates. A metadata match indicates an exposed field, not proof that a value works with every installation.','',
       'The scanner starts at ConfigRoot and follows nested objects to writable properties and list nodes. Computed read-only values, individual entries inside a list, CLI options, Hyprland settings and external plugins are outside this count. Numeric limits, enum choices, safety and serialization still need review before exposing a candidate. A few examples are missing or disabled on some builds. Do not copy this inventory into shell.json.','',
       'The checked-in JSON stores paths and types only. Rebuild with `python3 tools/catalogue.py` on a matching Fedora installation, inspect the diff, then run `python3 tools/reference.py`.','']
for section in dict.fromkeys(k.split('.')[0] for k in spec):
    lines+=['## '+section,'','| Configuration path | QML type | Orbit coverage |','|---|---|---|']
    for k,t in spec.items():
        if k.split('.')[0]==section:
            lines.append(f'| `{k}` | {t} | {status(k)} |')
    lines.append('')
(docs/'SHELL.md').write_text('\n'.join(lines)+'\n')
print(len(records),'fields',len(spec),'properties',n,'candidates', [k for k in fields if k.startswith('j.') and k[2:] not in spec])
