# SPDX-License-Identifier: GPL-3.0-only
"""Refresh the metadata snapshot from the installed Caelestia Config QML tooling file."""
import re,sys
from pathlib import Path
from PyQt6.QtCore import QLibraryInfo
root = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath))
text=(root/'Caelestia/Config/caelestia-config.qmltypes').read_text()
classes={}
for c in text.split('    Component {')[1:]:
 name=re.search(r'^        name: "([^"]+)"',c,re.M)[1].split('::')[-1]
 props=[]
 for p in re.findall(r'^        Property \{(.*?)\}',c,re.S|re.M):
    n=re.search('name: "([^"]+)"',p)[1];t=re.search('type: "([^"]+)"',p)[1].split('::')[-1]
    props.append((n,t,'write:' in p,'isList: true' in p))
 classes[name]=props
def walk(name='ConfigRoot',path=''):
 for n,t,w,l in classes[name]:
    key=path+n
    if w: yield key,t+('[]' if l else '')
    elif t in classes and classes[t]:yield from walk(t,key+'.')
    elif t.endswith('List'):yield key,t
    else:continue

if __name__=='__main__':
 import json
 dest=Path(__file__).resolve().parents[1]/"docs/caelestia-2.5.json"
 dest.write_text(json.dumps(dict(walk()),indent=2)+"\n")
