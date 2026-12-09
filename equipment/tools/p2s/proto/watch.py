import ssl, json, time, sys
import paho.mqtt.client as mqtt
env=dict(l.strip().split('=',1) for l in open(sys.argv[1]) if '=' in l and not l.startswith('#'))
sn=env['BAMBU_SERIAL']; st={}
def on_connect(c,u,f,rc,p=None):
    c.subscribe(f'device/{sn}/report'); c.publish(f'device/{sn}/request',json.dumps({"pushing":{"sequence_id":"0","command":"pushall"}}))
def on_message(c,u,m): st.update(json.loads(m.payload).get('print',{}))
c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2); c.username_pw_set('bblp',env['BAMBU_ACCESS_CODE'])
x=ssl.create_default_context(); x.check_hostname=False; x.verify_mode=ssl.CERT_NONE; c.tls_set_context(x)
c.on_connect=on_connect; c.on_message=on_message; c.connect(env['BAMBU_IP'],8883,30); c.loop_start()
t0=time.time(); last=None
while time.time()-t0<1800:
    time.sleep(30)
    s=(st.get('gcode_state'),st.get('mc_percent'),st.get('layer_num'),st.get('total_layer_num'),st.get('mc_remaining_time'),st.get('print_error'))
    if s!=last: print(time.strftime('%H:%M:%S'),'state=%s %s%% layer %s/%s rem %s min err %s'%s,flush=True); last=s
    if time.time()-t0>90 and st.get('gcode_state') in ('FINISH','FAILED','IDLE'): break
c.loop_stop()
