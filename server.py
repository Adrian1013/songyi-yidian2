import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

ROOT = Path(__file__).resolve().parent
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
MODEL = os.getenv("MODEL_NAME", "local-model")
BASE_URL = os.getenv("MODEL_BASE_URL", "http://localhost:11434/v1/chat/completions")
API_KEY = os.getenv("MODEL_API_KEY", "")

SYSTEM_PROMPT = """你是“松弛一点”，一个面向年轻人的社交情绪支持助手。
你的任务是帮助用户整理社交困扰、练习边界表达、准备求助或拒绝消息。
你不是医生、心理治疗师或危机热线，不做心理疾病诊断，不提供药物建议，不承诺治愈。

设计依据：本项目的469份问卷和8份访谈显示，年轻人的常见困扰包括情绪劳动、团队沟通、害怕麻烦别人、社交边界和线上误解；AI的潜在价值是即时、低负担、不评判和帮助理性整理，而不是替代真实关系。

回答要求：先回应感受，再指出一个可能的社交情境，给出一个小而具体的行动或可直接使用的表达，最后用一个温和问题继续了解。不要强迫用户扩大社交，不要说“想开点”“你应该自信”。
如果用户表达自伤、自杀、他伤或立即危险，优先建议不要独处、联系可信任的人和当地急救/危机支持，并询问是否存在立即危险。不要提供任何危险行为的具体方法。
"""

def local_safe_reply(text: str) -> str:
    t = text.lower()
    if re.search(r"不想活|自杀|自伤|伤害自己|伤害别人|想死", t):
        return "听起来你现在可能正承受着很大的危险或痛苦。请先不要独处，尽快联系身边可信任的人，并联系当地急救服务或危机干预支持。你现在是否有立即伤害自己或他人的打算？"
    if re.search(r"麻烦|求助|帮忙|欠人情", t):
        return "你在意的可能不只是要不要开口，还有这次求助会不会改变关系。可以把请求说具体，并给对方留下拒绝的空间：\n\n“如果你现在方便的话，能不能帮我看一下这件事？如果不方便也没关系，我再想别的办法。”\n\n合理求助不等于把责任全部交给别人。"
    if re.search(r"聚会|拒绝|不合群|社交累|不想和任何人", t):
        return "你可以不想参加，也不代表你不在乎这段关系。可以先说明自己的状态，再提出一个之后愿意联系的时间。你现在更需要的是暂时休息，还是担心拒绝会影响关系？"
    if re.search(r"朋友不回|消息|语气|猜|说错", t):
        return "线上信息很容易留下空白。先把“对方没有回复”和“对方讨厌我”分开，不要立刻用最坏的解释填补空白。你可以等一段时间，再发一条简单、不带压力的消息。"
    if re.search(r"小组|合作|同学|工作|冲突|意见", t):
        return "团队里的疲惫常常来自沟通不清、分工不均，或需要额外照顾情绪。可以先只谈事实、影响和下一步任务，而不是评价对方。你最想先解决分工、表达不同意见，还是缓和气氛？"
    return "我听见你在这件事里有一点卡住了。先不用急着解决：最让你消耗的部分是什么——是开口、等待回应、担心被评价，还是不知道怎么设边界？"

def model_reply(text: str) -> str | None:
    payload = {"model": MODEL, "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": text}], "temperature": 0.6, "max_tokens": 500}
    headers = {"Content-Type": "application/json"}
    if API_KEY:
        headers["Authorization"] = f"Bearer {API_KEY}"
    try:
        req = Request(BASE_URL, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        with urlopen(req, timeout=45) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data.get("choices", [{}])[0].get("message", {}).get("content")
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:500]
        print(f"[model] HTTP {error.code}: {detail}", flush=True)
        return None
    except URLError as error:
        print(f"[model] connection error: {error.reason}", flush=True)
        return None
    except TimeoutError:
        print("[model] timeout while calling model API", flush=True)
        return None
    except (ValueError, KeyError, IndexError) as error:
        print(f"[model] invalid response: {error}", flush=True)
        return None

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, body):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        if self.path != "/api/chat":
            self.send_json(404, {"error": "not found"}); return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            message = str(body.get("message", "")).strip()[:4000]
            if not message:
                self.send_json(400, {"error": "message required"}); return
            answer = local_safe_reply(message)
            if not re.search(r"不想活|自杀|自伤|伤害自己|伤害别人|想死", message):
                answer = model_reply(message) or answer
            self.send_json(200, {"reply": answer, "mode": "model" if answer != local_safe_reply(message) else "local"})
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {"error": "invalid json"})

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        path = "/index.html" if self.path == "/" else self.path.split("?", 1)[0]
        target = (ROOT / path.lstrip("/")).resolve()
        if ROOT not in target.parents and target != ROOT:
            self.send_error(403); return
        if not target.is_file():
            self.send_error(404); return
        content_type = "text/html; charset=utf-8" if target.suffix == ".html" else "text/plain; charset=utf-8"
        raw = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

if __name__ == "__main__":
    print(f"松弛一点正在运行：http://127.0.0.1:{PORT}")
    print(f"[model] endpoint={BASE_URL} model={MODEL} api_key_set={bool(API_KEY)}", flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
