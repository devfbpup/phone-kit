"""Stand-in for the Claude API for tests: the last thing the user wrote decides the answer.
 "say WORDS"   -> answers WORDS     "slow N"  -> writes text for N seconds
 "tool N"      -> runs Bash 'sleep N; echo tool-done', then answers      anything else -> "echo: ..."
Usage: fake_api.py PORT LOGFILE"""
import http.server,json,sys,time,socketserver,itertools,re
PORT,LOG=int(sys.argv[1]),sys.argv[2]; ids=itertools.count(1)
def texts(m):
    c=m.get('content'); return [c] if isinstance(c,str) else [b.get('text','') for b in c or [] if b.get('type')=='text']
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def do_HEAD(s): s.send_response(200); s.send_header('content-length','0'); s.end_headers()
    def do_GET(s): s.reply({})
    def reply(s,o,code=200):
        b=json.dumps(o).encode(); s.send_response(code); s.send_header('content-type','application/json'); s.send_header('content-length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def ev(s,o):
        d=f"event: {o['type']}\ndata: {json.dumps(o)}\n\n".encode(); s.wfile.write(b'%x\r\n'%len(d)+d+b'\r\n'); s.wfile.flush()
    def do_POST(s):
        q=json.loads(s.rfile.read(int(s.headers.get('content-length') or 0)) or b'{}')
        if 'messages' not in q or 'count_tokens' in s.path: return s.reply({'input_tokens':10})
        ms=q['messages']; last=next((m for m in reversed(ms) if m['role']=='user'),ms[-1]); users=[t for m in ms if m['role']=='user' for t in texts(m) if t.strip() and not t.lstrip().startswith('<system-reminder>')]
        said=[t for t in texts(last) if t.strip() and not t.lstrip().startswith('<system-reminder>')]
        result=any(b.get('type')=='tool_result' for b in (last.get('content') if isinstance(last.get('content'),list) else []))
        cmd=re.compile(r'(?:say|slow|tool|ask) ?'); hit=[t for t in said if cmd.match(t.strip())] or [m[0] for t in said for m in [re.search(r'(?:say|slow|tool) [^\n]*',t)] if m and 'user sent' in t]; old=[t for t in users if cmd.match(t.strip())]
        want=(hit[-1] if hit else old[-1] if old else said[-1][:80] if said else '').strip(); result=result and not hit
        with open(LOG,'a') as f: f.write(json.dumps({'t':round(time.time(),2),'n':len(ms),'model':q.get('model'),'stream':q.get('stream'),'tools':len(q.get('tools') or []),'said':[x[:200] for x in said],'result':result,'all':[x[:120] for x in users][-6:]})+'\n')
        i=next(ids); mid=f'msg_fake{int(time.time())}{i:04d}'; usage={'input_tokens':100,'cache_creation_input_tokens':0,'cache_read_input_tokens':0,'output_tokens':5}
        if not q.get('stream'): return s.reply({'id':mid,'type':'message','role':'assistant','model':q.get('model'),'content':[{'type':'text','text':'ok'}],'stop_reason':'end_turn','stop_sequence':None,'usage':usage})
        s.send_response(200); s.send_header('content-type','text/event-stream'); s.send_header('transfer-encoding','chunked'); s.end_headers()
        try:
            s.ev({'type':'message_start','message':{'id':mid,'type':'message','role':'assistant','model':q.get('model'),'content':[],'stop_reason':None,'stop_sequence':None,'usage':usage}})
            m=re.search(r'\btool ([\d.]+)',want); stop='end_turn'
            if m and not result and q.get('tools'):
                s.ev({'type':'content_block_start','index':0,'content_block':{'type':'text','text':''}}); s.ev({'type':'content_block_delta','index':0,'delta':{'type':'text_delta','text':'Running a command.'}}); s.ev({'type':'content_block_stop','index':0})
                s.ev({'type':'content_block_start','index':1,'content_block':{'type':'tool_use','id':f'toolu_fake{int(time.time())}{i:04d}','name':'Bash','input':{}}})
                s.ev({'type':'content_block_delta','index':1,'delta':{'type':'input_json_delta','partial_json':json.dumps({'command':f'sleep {m[1]}; echo tool-done','description':'Wait a little'})}}); s.ev({'type':'content_block_stop','index':1}); stop='tool_use'
            elif want.startswith('ask') and not result and q.get('tools'):
                s.ev({'type':'content_block_start','index':0,'content_block':{'type':'tool_use','id':f'toolu_fake{int(time.time())}{i:04d}','name':'AskUserQuestion','input':{}}})
                s.ev({'type':'content_block_delta','index':0,'delta':{'type':'input_json_delta','partial_json':json.dumps({'questions':[{'question':'Which color do you like?','header':'Color','options':[{'label':'Red','description':'warm'},{'label':'Blue','description':'cold'}],'multiSelect':False},{'question':'How big?','header':'Size','options':[{'label':'Small','description':'fits a pocket'},{'label':'Large','description':'fits nowhere'}],'multiSelect':False}]})}}); s.ev({'type':'content_block_stop','index':0}); stop='tool_use'
            else:
                s.ev({'type':'content_block_start','index':0,'content_block':{'type':'text','text':''}})
                m=re.search(r'\bslow ([\d.]+)',want); w=re.search(r'\bsay (.+)',want,re.S)
                if m and not result:
                    end=time.time()+float(m[1]); n=0
                    while time.time()<end: n+=1; s.ev({'type':'content_block_delta','index':0,'delta':{'type':'text_delta','text':f'word{n} '}}); time.sleep(.2)
                else: s.ev({'type':'content_block_delta','index':0,'delta':{'type':'text_delta','text':w[1] if w else ('finished: ' if result else 'echo: ')+want}})
                s.ev({'type':'content_block_stop','index':0})
            s.ev({'type':'message_delta','delta':{'stop_reason':stop,'stop_sequence':None},'usage':{'output_tokens':15}}); s.ev({'type':'message_stop'}); s.wfile.write(b'0\r\n\r\n'); s.wfile.flush()
        except (BrokenPipeError,ConnectionResetError): s.close_connection=True
class S(socketserver.ThreadingMixIn,http.server.HTTPServer): daemon_threads=True; allow_reuse_address=True
S(('127.0.0.1',PORT),H).serve_forever()
