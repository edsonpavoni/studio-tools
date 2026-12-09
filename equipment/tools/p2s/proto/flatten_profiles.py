import json,glob,sys
B="/Applications/BambuStudio.app/Contents/Resources/profiles/BBL"
def index(kind):
    m={}
    for f in glob.glob(f"{B}/{kind}/**/*.json",recursive=True):
        try: d=json.load(open(f)); m[d.get('name')]=d
        except: pass
    return m
def resolve(m,name):
    d=m[name]; r={}
    if d.get('inherits'): r.update(resolve(m,d['inherits']))
    own=dict(d)
    for inc in own.pop('include',[]) or []:
        t=dict(m[inc]); [t.pop(k,None) for k in ('name','instantiation','inherits')]; r.update(t)
    r.update(own); return r
def flat(kind,name,out,extra={}):
    r=resolve(index(kind),name); r.pop('inherits',None); r.pop('include',None); r['name']=name; r['from']='system'; r.update(extra)
    json.dump(r,open(out,'w'),indent=1); return r
mc=flat('machine','Bambu Lab P2S 0.4 nozzle','bs2/machine.json')
flat('process','0.20mm Standard @BBL P2S','bs2/process.json',{'curr_bed_type':'Textured PEI Plate'})
flat('filament','Bambu PLA Basic @BBL P2S','bs2/filament.json')
print('start gcode chars',len(mc['machine_start_gcode']))
