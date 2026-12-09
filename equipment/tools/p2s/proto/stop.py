import ssl, json, time, sys
import paho.mqtt.client as mqtt
env=dict(l.strip().split('=',1) for l in open(sys.argv[1]) if '=' in l and not l.startswith('#'))
sn=env['BAMBU_SERIAL']; st={}
def on_connect(c,u,f,rc,p=None):
    c.subscribe(f'device/{sn}/report')
    c.publish(f'device/{sn}/request',json.dumps({"print":{"sequence_id":"2","command":"stop","param":""}})); print('stop sent')
def on_message(c,u,m):
    d=json.loads(m.payload).get('print',{}); 
    if d.get('command')=='stop': print('REPLY',d.get('result'),d.get('reason'))
    st.update(d)
c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2); c.username_pw_set('bblp',env['BAMBU_ACCESS_CODE'])
x=ssl.create_default_context(); x.check_hostname=False; x.verify_mode=ssl.CERT_NONE; c.tls_set_context(x)
c.on_connect=on_connect; c.on_message=on_message; c.connect(env['BAMBU_IP'],8883,30); c.loop_start(); time.sleep(8); c.loop_stop()
print({k:st.get(k) for k in ['gcode_state','mc_percent','layer_num','print_error','nozzle_temper','bed_temper','stg_cur']})
