import ftplib, ssl, socket, sys
env=dict(l.strip().split('=',1) for l in open(sys.argv[1]) if '=' in l and not l.startswith('#'))
class ImplicitFTP(ftplib.FTP_TLS):
    def __init__(s,*a,**k): super().__init__(*a,**k); s._sock=None
    @property
    def sock(s): return s._sock
    @sock.setter
    def sock(s,v):
        if v is not None and not isinstance(v,ssl.SSLSocket): v=s.context.wrap_socket(v)
        s._sock=v
    def ntransfercmd(s,cmd,rest=None):
        conn,size=ftplib.FTP.ntransfercmd(s,cmd,rest)
        conn=s.context.wrap_socket(conn,session=s.sock.session)
        return conn,size
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
f=ImplicitFTP(context=ctx); f.connect(env['BAMBU_IP'],990,timeout=10)
f.login('bblp',env['BAMBU_ACCESS_CODE']); f.prot_p()
print(f.pwd()); print(f.nlst())
try: print(f.sendcmd('SITE DF'))
except Exception as e: print('df',e)
f.quit()
import io
f=ImplicitFTP(context=ctx); f.connect(env['BAMBU_IP'],990,timeout=10); f.login('bblp',env['BAMBU_ACCESS_CODE']); f.prot_p()
try:
    f.storbinary('STOR claude-test.txt', io.BytesIO(b'hello from the studio mac'))
    print('upload ok', f.nlst()); f.delete('claude-test.txt'); print('deleted', f.nlst())
except Exception as e: print('upload failed', e)
f.quit()
