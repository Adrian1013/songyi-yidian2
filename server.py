import json, os, re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT=Path(__file__).resolve().parent
HOST=os.getenv('HOST','0.0.0.0'); PORT=int(os.getenv('PORT','8000'))
MODEL=os.getenv('MODEL_NAME','deepseek-flash')
BASE_URL=os.getenv('MODEL_BASE_URL','https://api.deepseek.com/chat/completions')
API_KEY=os.getenv('MODEL_API_KEY','')
SUPABASE_URL=os.getenv('SUPABASE_URL','').rstrip('/')
SUPABASE_KEY=os.getenv('SUPABASE_SECRET_KEY') or os.getenv('SUPABASE_SERVICE_KEY','')
ADMIN_TOKEN=os.getenv('ADMIN_TOKEN','')
SYSTEM='''你是“松弛一点”，一个面向年轻人的社交情绪支持助手。帮助用户整理社交困扰、练习边界表达、准备求助或拒绝消息。你不是医生或治疗师，不做诊断，不提供药物建议。先回应感受，再结合上下文指出一个可能的情境，给出一个小而具体的行动或可直接使用的表达，最后用温和问题继续了解。不要说“想开点”“你应该自信”。若出现自伤、自杀、他伤或立即危险，优先建议不要独处、联系可信任的人和当地急救/危机支持，并询问是否立即危险。不要提供危险行为的具体方法。'''

def dangerous(s): return bool(re.search(r'不想活|自杀|自伤|伤害自己|伤害别人|想死',s.lower()))
def fallback(s):
    if dangerous(s): return '听起来你现在可能正承受着很大的痛苦。请先不要独处，尽快联系身边可信任的人、家人、老师或当地急救/危机支持。你现在是否有立即伤害自己或他人的打算？'
    if re.search(r'麻烦|求助|帮忙|欠人情',s): return '你可以把请求说得具体，并给对方留下拒绝的空间：“如果你现在方便，能帮我看十分钟吗？如果不方便也没关系。”合理求助不等于把责任全部交给别人。'
    if re.search(r'聚会|拒绝|社交累|不想和任何人',s): return '不想参加一次活动，不等于不在乎关系。你可以说明现在精力有限，再约一个你愿意联系的时间。你更担心拒绝本身，还是担心关系改变？'
    return '我听见你在这件事里有一点卡住了。最让你消耗的部分，是开口、等待回应、担心被评价，还是不知道怎么设边界？'

def archive_context():
    if not SUPABASE_URL or not SUPABASE_KEY: return ''
    try:
        u=SUPABASE_URL+'/rest/v1/research_archive?select=title,content&order=created_at.desc&limit=8'
        h={'apikey':SUPABASE_KEY,'Authorization':'Bearer '+SUPABASE_KEY}
        with urlopen(Request(u,headers=h),timeout=8) as r: rows=json.loads(r.read().decode())
        out=[]; total=0
        for x in rows:
            c=str(x.get('content',''))[:1800]
            if c: out.append('【'+str(x.get('title','资料'))[:100]+'】\n'+c); total+=len(c)
            if total>7000: break
        return '\n\n研究资料背景（只作参考，不泄露身份信息）：\n'+'\n\n'.join(out) if out else ''
    except HTTPError as e:
        detail=e.read().decode(errors='replace')[:500]
        print('[archive read] HTTP',e.code,detail,flush=True); return ''
    except Exception as e: print('[archive read]',e,flush=True); return ''

def model(messages):
    payload={'model':MODEL,'messages':[{'role':'system','content':SYSTEM+archive_context()}]+messages[-12:],'temperature':.6,'max_tokens':500}
    h={'Content-Type':'application/json'}
    if API_KEY: h['Authorization']='Bearer '+API_KEY
    try:
        with urlopen(Request(BASE_URL,data=json.dumps(payload,ensure_ascii=False).encode(),headers=h,method='POST'),timeout=45) as r: d=json.loads(r.read().decode())
        return d.get('choices',[{}])[0].get('message',{}).get('content')
    except HTTPError as e: print('[model] HTTP',e.code,e.read().decode(errors='replace')[:400],flush=True); return None
    except (URLError,TimeoutError,ValueError,KeyError,IndexError) as e: print('[model]',e,flush=True); return None

def supabase_post(table, body):
    u=SUPABASE_URL+'/rest/v1/'+table; h={'apikey':SUPABASE_KEY,'Authorization':'Bearer '+SUPABASE_KEY,'Content-Type':'application/json','Prefer':'return=minimal'}
    with urlopen(Request(u,data=json.dumps(body,ensure_ascii=False).encode(),headers=h,method='POST'),timeout=15): pass

class Handler(BaseHTTPRequestHandler):
    def out(self,status,body):
        raw=json.dumps(body,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.send_header('Access-Control-Allow-Origin','*'); self.end_headers(); self.wfile.write(raw)
    def body(self): return json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))).decode())
    def do_OPTIONS(self): self.send_response(204); self.send_header('Access-Control-Allow-Origin','*'); self.send_header('Access-Control-Allow-Headers','Content-Type,X-Admin-Token'); self.send_header('Access-Control-Allow-Methods','POST,OPTIONS'); self.end_headers()
    def do_POST(self):
        try: b=self.body()
        except Exception: self.out(400,{'error':'invalid json'}); return
        if self.path=='/api/chat':
            text=str(b.get('message','')).strip()[:4000]; raw=b.get('messages',[]); msgs=[]
            for x in raw[-12:] if isinstance(raw,list) else []:
                if isinstance(x,dict) and x.get('role') in ('user','assistant') and str(x.get('content','')).strip(): msgs.append({'role':x['role'],'content':str(x['content'])[:4000]})
            if not text: self.out(400,{'error':'message required'}); return
            if not msgs or msgs[-1]['content']!=text: msgs.append({'role':'user','content':text})
            ans=fallback(text) if dangerous(text) else (model(msgs) or fallback(text)); self.out(200,{'reply':ans,'mode':'local' if ans==fallback(text) else 'model'}); return
        if self.path=='/api/archive':
            if not ADMIN_TOKEN or self.headers.get('X-Admin-Token')!=ADMIN_TOKEN: self.out(401,{'error':'管理员密钥错误'}); return
            if not SUPABASE_URL or not SUPABASE_KEY: self.out(503,{'error':'尚未配置资料数据库'}); return
            title=str(b.get('title','')).strip(); content=str(b.get('content','')).strip()
            if not title or not content: self.out(400,{'error':'标题和内容不能为空'}); return
            try: supabase_post('research_archive',{'title':title[:200],'content':content[:30000]}); self.out(200,{'ok':True})
            except Exception as e: print('[archive write]',e,flush=True); self.out(502,{'error':'资料保存失败'})
            return
        if self.path=='/api/sample':
            if not SUPABASE_URL or not SUPABASE_KEY: self.out(503,{'error':'尚未配置样本数据库'}); return
            if b.get('consent') is not True: self.out(400,{'error':'需要明确同意后才能保存'}); return
            try:
                supabase_post('conversation_samples',{'topic':str(b.get('topic','其他'))[:80],'helpful':str(b.get('helpful',''))[:50],'mood_after':str(b.get('mood_after',''))[:80],'dialogue':json.dumps(b.get('dialogue',[]) if isinstance(b.get('dialogue',[]),list) else [],ensure_ascii=False)[:20000]}); self.out(200,{'ok':True})
            except Exception as e: print('[sample write]',e,flush=True); self.out(502,{'error':'样本保存失败'})
            return
        if self.path=='/api/guide':
            if not SUPABASE_URL or not SUPABASE_KEY: self.out(503,{'error':'尚未配置经验数据库'}); return
            if b.get('consent') is not True: self.out(400,{'error':'需要明确同意后才能提交'}); return
            title=str(b.get('title','')).strip(); content=str(b.get('content','')).strip(); category=str(b.get('category','其他')).strip()
            if not title or not content: self.out(400,{'error':'标题和经验内容不能为空'}); return
            try:
                supabase_post('guide_submissions',{'title':title[:120],'content':content[:5000],'category':category[:50],'approved':False})
                self.out(200,{'ok':True})
            except Exception as e: print('[guide write]',e,flush=True); self.out(502,{'error':'经验保存失败'})
            return
        self.out(404,{'error':'not found'})
    def do_GET(self):
        path='index.html' if self.path=='/' else self.path.split('?',1)[0].lstrip('/'); target=(ROOT/path).resolve()
        if ROOT not in target.parents or not target.is_file(): self.send_error(404); return
        raw=target.read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)

if __name__=='__main__': print('server on',PORT,'supabase_key_set=',bool(SUPABASE_KEY),flush=True); ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
