import ssl, json, time, sys
import paho.mqtt.client as mqtt
env=dict(l.strip().split('=',1) for l in open(sys.argv[1]) if '=' in l and not l.startswith('#'))
ip,sn,code=env['BAMBU_IP'],env['BAMBU_SERIAL'],env['BAMBU_ACCESS_CODE']
got={}
def on_connect(c,u,f,rc,p=None):
    print('connect rc',rc)
    c.subscribe(f'device/{sn}/report')
    c.publish(f'device/{sn}/request',json.dumps({"pushing":{"sequence_id":"0","command":"pushall"}}))
def on_message(c,u,m):
    d=json.loads(m.payload)
    if 'print' in d: got.update(d['print'])
c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.username_pw_set('bblp',code)
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
c.tls_set_context(ctx)
c.on_connect=on_connect; c.on_message=on_message
c.connect(ip,8883,30); c.loop_start(); time.sleep(8); c.loop_stop()
keys=['gcode_state','mc_percent','nozzle_temper','bed_temper','chamber_temper','wifi_signal','sdcard','nozzle_diameter','lights_report']
print({k:got.get(k) for k in keys})
ams=got.get('ams',{})
print('ams keys',list(ams.keys()) if isinstance(ams,dict) else ams)
for unit in (ams.get('ams') or []):
    print('unit',unit.get('id'),'humidity',unit.get('humidity'),unit.get('humidity_raw'),'temp',unit.get('temp'))
    for t in unit.get('tray',[]):
        print('  slot',t.get('id'),t.get('tray_type'),t.get('tray_color'),t.get('tray_sub_brands'),'remain',t.get('remain'))
print('vt_tray', (got.get('vt_tray') or {}).get('tray_type'))
print('total keys',len(got))
