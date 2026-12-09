import ssl, json, time, sys, ftplib
import paho.mqtt.client as mqtt
env=dict(l.strip().split('=',1) for l in open(sys.argv[1]) if '=' in l and not l.startswith('#'))
ip,sn,code=env['BAMBU_IP'],env['BAMBU_SERIAL'],env['BAMBU_ACCESS_CODE']
local,name,url=sys.argv[2],sys.argv[3],sys.argv[4]
exec(open(sys.argv[5]).read().split("ctx=ssl")[0])  # ImplicitFTP class
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
f=ImplicitFTP(context=ctx); f.connect(ip,990,timeout=15); f.login('bblp',code); f.prot_p()
import os
for old in [x for x in f.nlst() if x.endswith('.gcode.3mf')]: f.delete(old); print('deleted old',old)
with open(local,'rb') as fh: f.storbinary(f'STOR {name}',fh)
f.voidcmd('TYPE I'); rs=f.size(name); ls=os.path.getsize(local); print('size printer',rs,'local',ls)
assert rs==ls, 'SIZE MISMATCH, not starting'
print('on printer:',f.nlst()); f.quit()
cmd={"print":{"sequence_id":"1","command":"project_file","param":"Metadata/plate_1.gcode","url":url,
 "subtask_name":name.replace('.gcode.3mf',''),"project_id":"0","profile_id":"0","task_id":"0","subtask_id":"0",
 "bed_type":"textured_plate","bed_leveling":True,"flow_cali":True,"vibration_cali":False,"layer_inspect":False,
 "timelapse":False,"use_ams":True,"ams_mapping":[0]}}
last={}
def on_connect(c,u,fl,rc,p=None):
    c.subscribe(f'device/{sn}/report'); c.publish(f'device/{sn}/request',json.dumps(cmd)); print('sent',url)
def on_message(c,u,m):
    d=json.loads(m.payload).get('print',{})
    if d.get('command')=='project_file': print('REPLY',{k:d.get(k) for k in ['result','reason','err_code','gcode_state','url']})
    for k in ['gcode_state','print_error','mc_print_stage','stg_cur','mc_percent','mc_remaining_time']:
        if k in d and last.get(k)!=d[k]: last[k]=d[k]; print(k,'=',d[k])
c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2); c.username_pw_set('bblp',code)
c2=ssl.create_default_context(); c2.check_hostname=False; c2.verify_mode=ssl.CERT_NONE; c.tls_set_context(c2)
c.on_connect=on_connect; c.on_message=on_message; c.connect(ip,8883,30); c.loop_start(); time.sleep(15); c.loop_stop()
