"""A stand-in for the Gemini API: gem.py PORT LOG. Your message decides what it does:
  run COMMAND                agy has to run it
  call TOOL JSON             agy has to use this tool; calls [[TOOL, JSON], ...] for more of them at once
  slowN ..., fail500 ...     the answer takes N seconds, or there is an error
  anything else              "Answer to: ..."
"""
import json, sys, time, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
seen = []
log = open(sys.argv[2], 'a', buffering=1)
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def out(self, body, kind='application/json'):
        b = body.encode(); self.send_response(200); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        log.write('GET ' + self.path + '\n'); self.out(json.dumps({'models': [{'name': 'models/gemini-4-neon', 'supportedGenerationMethods': ['generateContent']}]}))
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}')
        c = d.get('contents') or []; last = c[-1]['parts'] if c else []
        texts = [p.get('text', '') for p in last]; asked = ' '.join(texts); m = re.search(r'<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>', asked, re.S); q = m[1] if m else asked[-200:]
        tools = [f['name'] for t in d.get('tools') or [] for f in t.get('functionDeclarations') or []]
        log.write(json.dumps({'path': self.path, 'turns': len(c), 'q': q[:200], 'tools': tools, 'users': [re.search(r'<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>', p.get('text', ''), re.S)[1][:60] for x in c for p in x['parts'] if '<USER_REQUEST>' in p.get('text', '')]}) + '\n')
        if tools and not seen: seen.append(1); json.dump([f for t in d['tools'] for f in t.get('functionDeclarations') or []], open('/content/tools.json', 'w'))
        part = {'text': f'Answer to: {q[:80]}'}
        call = lambda n, **k: {'functionCall': {'name': n, 'args': {**k, **({'toolSummary': 'a step'} if n == 'run_command' else {})}}}
        if m and q.startswith('run ') and 'run_command' in tools: part = call('run_command', CommandLine=q[4:], WaitMsBeforeAsync=5000)
        if m and q.startswith('call '): n, k = q[5:].split(' ', 1); part = call(n, **json.loads(k))
        if 'fail500' in q: b = b'{"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.", "status": "INVALID_ARGUMENT"}}'; self.send_response(400); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
        parts = [part]
        if m and q.startswith('calls '): parts = [call(n, **k) for n, k in json.loads(q[6:])]
        time.sleep(float(re.search(r'slow(\d+)', q)[1]) if re.search(r'slow(\d+)', q) else .1)
        r = {'candidates': [{'content': {'role': 'model', 'parts': parts}, 'finishReason': 'STOP', 'index': 0}], 'usageMetadata': {'promptTokenCount': 10, 'candidatesTokenCount': 5, 'totalTokenCount': 15}, 'modelVersion': 'gemini-4-neon'}
        self.out('data: ' + json.dumps(r) + '\r\n\r\n', 'text/event-stream') if 'stream' in self.path else self.out(json.dumps(r))
ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
