import json,struct,sys
b=open(sys.argv[1],'rb').read()
L=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+L])
for i,n in enumerate(j.get('nodes',[])):
  if n.get('mesh') is None: continue
  prims=j['meshes'][n['mesh']]['primitives']; lo=[1e9]*3; hi=[-1e9]*3; mats=set()
  for p in prims:
    a=j['accessors'][p['attributes']['POSITION']]; mats.add(p.get('material'))
    lo=[min(x,y) for x,y in zip(lo,a['min'])]; hi=[max(x,y) for x,y in zip(hi,a['max'])]
  print(n.get('name'),len(prims),'size xyz(gltf)',[round(h-l,2) for l,h in zip(lo,hi)],'ymin',round(lo[1],2),'mats',mats)
