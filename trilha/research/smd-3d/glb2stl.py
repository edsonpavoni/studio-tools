# GLB (circuit-json-to-gltf) -> one binary STL per (node, material), back in PCB Z-up mm.
# glTF frame here = (-x_pcb, z_pcb, y_pcb); invert: x=-gx, y=gz, z=gy. stdlib only.
import json,struct,sys,os
src,out=sys.argv[1],sys.argv[2]; os.makedirs(out,exist_ok=True)
b=open(src,'rb').read(); L=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+L])
bin0=20+L+8
CT={5126:('f',4),5125:('I',4),5123:('H',2),5121:('B',1)}
def acc(i):
  a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]; fmt,sz=CT[a['componentType']]
  n={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4}[a['type']]; st=bv.get('byteStride',sz*n)
  off=bin0+bv.get('byteOffset',0)+a.get('byteOffset',0)
  return [struct.unpack_from('<'+fmt*n,b,off+k*st) for k in range(a['count'])]
def qrot(q,v):
  x,y,z,w=q; vx,vy,vz=v
  tx,ty,tz=2*(y*vz-z*vy),2*(z*vx-x*vz),2*(x*vy-y*vx)
  return (vx+w*tx+y*tz-z*ty, vy+w*ty+z*tx-x*tz, vz+w*tz+x*ty-y*tx)
manifest=[]
for n in j['nodes']:
  if n.get('mesh') is None: continue
  T=n.get('translation',[0,0,0]); R=n.get('rotation',[0,0,0,1]); S=n.get('scale',[1,1,1])
  for pi,p in enumerate(j['meshes'][n['mesh']]['primitives']):
    P=acc(p['attributes']['POSITION']); I=[i[0] for i in acc(p['indices'])] if 'indices' in p else list(range(len(P)))
    W=[]
    for v in P:
      v=qrot(R,(v[0]*S[0],v[1]*S[1],v[2]*S[2])); g=(v[0]+T[0],v[1]+T[1],v[2]+T[2]); W.append((-g[0],g[2],g[1]))
    mat=j['materials'][p['material']] if 'material' in p else {}
    col=mat.get('pbrMetallicRoughness',{}).get('baseColorFactor',[.7,.7,.7,1])
    name=f"{n.get('name','n')}_{pi}"; fn=os.path.join(out,name+'.stl')
    tris=[(W[I[k]],W[I[k+1]],W[I[k+2]]) for k in range(0,len(I)-2,3)]
    with open(fn,'wb') as f:
      f.write(b'\0'*80+struct.pack('<I',len(tris)))
      for t in tris:   # inverse map is a proper rotation: keep winding; normals left 0 (viewer recomputes)
        f.write(struct.pack('<12fH',0,0,0,*t[0],*t[1],*t[2],0))
    hexc='#%02x%02x%02x'%tuple(int(255*max(0,min(1,c))) for c in col[:3])
    manifest.append({'name':name,'file':fn,'color':hexc,'opacity':col[3] if len(col)>3 else 1,'textured':'baseColorTexture' in mat.get('pbrMetallicRoughness',{})})
json.dump(manifest,open(os.path.join(out,'models.json'),'w'),indent=1)
for m in manifest: print(m['name'],m['color'],m['opacity'],m['textured'])
