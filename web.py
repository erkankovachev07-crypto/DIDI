from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import html
import random
from urllib.parse import parse_qs
import core

import os
HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "5000"))


CHATS = {}
import uuid as _uuid
def _session_chat(handler):
  cookie = handler.headers.get('Cookie','')
  sid = ''
  for part in cookie.split(';'):
    part=part.strip()
    if part.startswith('didi_sid='): sid=part.split('=',1)[1]
  if not sid: sid=_uuid.uuid4().hex
  return sid, CHATS.setdefault(sid, [])

def render_page(status_msg: str = "", last_idea: str = "", answer: str = "", CHAT=None, owner=False) -> bytes:
  CHAT = CHAT if CHAT is not None else []
  memory = core.load_memory()
  tasks = memory.get("tasks", [])[-5:]
  notes = memory.get("notes", [])[-5:]
  def esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
  bubbles = ""
  if not CHAT:
    bubbles = '<div class="hello">Здравей! Аз съм DIDI.<br>Питай ме нещо или натисни микрофона.</div>'
  old_chat, last_chat = (CHAT[:-2], CHAT[-2:]) if len(CHAT) > 2 else ([], CHAT)
  if old_chat:
    bubbles += '<details style="padding:4px 12px"><summary style="color:#c9c9c9;cursor:pointer;font-size:14px">🕘 Покажи старата история</summary>'
    for who, text in old_chat:
      cls = "me" if who == "me" else "didi"
      bubbles += f'<div class="row {cls}"><div class="bubble">{esc(text)}</div></div>'
    bubbles += '</details>'
  for who, text in last_chat:
    cls = "me" if who == "me" else "didi"
    bubbles += f'<div class="row {cls}"><div class="bubble">{esc(text)}</div></div>'
  if answer and (not CHAT or CHAT[-1][1] != answer):
    bubbles += f'<div class="row didi"><div class="bubble">{esc(answer)}</div></div>'
  if last_idea:
    bubbles += f'<div class="row didi"><div class="bubble">💡 {esc(last_idea)}</div></div>'
  task_items = "".join(f"<li>{esc(t.get('task',''))}</li>" for t in tasks) or "<li>Няма задачи</li>"
  note_items = "".join(f"<li>{esc(n.get('note',''))}</li>" for n in notes) or "<li>Няма бележки</li>"
  icon = ""
  try:
    import base64 as _b64
    icon = "data:image/png;base64," + _b64.b64encode(open("didi-icon.png", "rb").read()).decode()
  except Exception:
    pass
  bg = ""
  try:
    import base64 as _b64b
    bg = _b64b.b64encode(open("didi-bg.jpg", "rb").read()).decode()
  except Exception:
    pass
  quick_open = "" if owner else "<!--"
  quick_close = "" if owner else "-->"
  page = f"""<!DOCTYPE html>
<html lang="bg">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DIDI</title>
<link rel="icon" type="image/png" href="{icon}">
<style>
*{{box-sizing:border-box}}
body{{margin:0;font-family:system-ui,Roboto,sans-serif;background:#0a0a0c url(data:image/jpeg;base64,{bg}) center/cover fixed;color:#e3e3e3;display:flex;flex-direction:column;height:100dvh}}
header{{display:flex;align-items:center;gap:12px;padding:14px 18px;border-bottom:1px solid #2a2a2c}}
header img{{width:38px;height:38px;border-radius:50%}}
header h1{{font-size:20px;margin:0;font-weight:600;background:linear-gradient(90deg,#4285f4,#9b72cb,#d96570);-webkit-background-clip:text;background-clip:text;color:transparent}}
header span{{color:#9aa0a6;font-size:13px}}
#chat{{flex:1;overflow-y:auto;padding:20px 14px 10px;max-width:760px;width:100%;margin:0 auto}}
.hello{{text-align:center;color:#9aa0a6;font-size:22px;line-height:1.5;margin-top:18vh}}
.row{{display:flex;margin:10px 0}}
.row.me{{justify-content:flex-end}}
.bubble{{max-width:82%;padding:12px 16px;border-radius:22px;line-height:1.5;white-space:pre-wrap;word-break:break-word;font-size:16px}}
.me .bubble{{background:rgba(43,58,85,.88);border-bottom-right-radius:6px}}
.didi .bubble{{background:rgba(20,20,24,.82);border-bottom-left-radius:6px}}
.status{{text-align:center;color:#9aa0a6;font-size:13px;margin:6px}}
footer{{padding:10px 16px calc(10px + env(safe-area-inset-bottom));max-width:760px;width:100%;margin:0 auto}}
.bar{{display:flex;align-items:center;gap:8px;width:100%;background:#1e1f20;border:1px solid #333;border-radius:28px;padding:6px 6px 6px 18px}}
.bar input[type=text]{{flex:1;background:none;border:none;outline:none;color:#e3e3e3;font-size:16px;min-width:0}}
.btn{{border:none;cursor:pointer;width:42px;height:42px;border-radius:50%;font-size:19px;background:#2a2a2c;color:#e3e3e3;flex:none}}
.btn.send{{background:#4285f4;color:#fff}}
details{{max-width:760px;width:100%;margin:0 auto;padding:0 14px;color:#9aa0a6}}
summary{{cursor:pointer;padding:8px 4px;font-size:14px}}
details .box{{background:#1e1f20;border-radius:16px;padding:14px;margin:8px 0}}
details input,details select{{width:100%;padding:10px;margin:6px 0;border-radius:10px;border:1px solid #333;background:#131314;color:#e3e3e3}}
details button{{padding:10px 16px;border:none;border-radius:20px;background:#2b3a55;color:#fff;cursor:pointer;margin:4px 4px 4px 0}}
ul{{margin:6px 0;padding-left:20px}}
</style>
</head>
<body>
<header><img src="{icon}" alt=""><div><h1>DIDI</h1><span>Kovachev AI</span></div></header>
<div id="chat">{bubbles}</div>
{f'<div class="status">{esc(status_msg)}</div>' if status_msg else ''}
<details>
<summary>⚙️ Още функции</summary>
<div class="box"><b>Обучи DIDI</b>
<form method="post" action="/action"><input type="hidden" name="act" value="learn_qa">
<input name="question" placeholder="Въпрос, който DIDI да научи...">
<input name="answer" placeholder="Отговор..."><button type="submit">Обучи</button></form></div>
<div class="box"><b>Идеи</b><br>
<form method="post" action="/action" style="display:inline"><input type="hidden" name="act" value="random_idea"><button type="submit">🎲 Случайна идея</button></form>
<form method="post" action="/action" style="display:inline"><input type="hidden" name="act" value="suggest_idea"><button type="submit">💡 Препоръка</button></form>
<form method="post" action="/action" style="display:inline"><input type="hidden" name="act" value="fetch_web"><button type="submit">🌐 Научи от интернет</button></form></div>
<div class="box"><b>Задачи</b><ul>{task_items}</ul>
<form method="post" action="/action"><input type="hidden" name="act" value="add_task">
<input name="task" placeholder="Нова задача..."><button type="submit">Добави задача</button></form></div>
<div class="box"><b>Бележки</b><ul>{note_items}</ul>
<form method="post" action="/action"><input type="hidden" name="act" value="add_note">
<input name="note" placeholder="Нова бележка..."><button type="submit">Добави бележка</button></form></div>
</details>
{quick_open}<details style="padding:2px 12px"><summary style="color:#c9c9c9;cursor:pointer;font-size:14px">⚡ Бързи бутони</summary><div style="display:flex;gap:6px;flex-wrap:wrap;padding:6px 0">
<form method="post" action="/action" style="margin:0"><input type="hidden" name="act" value="ask_didi"><input type="hidden" name="question" value="направи хит"><button type="submit" style="background:rgba(30,30,36,.85);color:#e3e3e3;border:1px solid #444;border-radius:999px;padding:7px 12px;font-size:14px">🔥 Хит</button></form><form method="post" action="/action" style="margin:0"><input type="hidden" name="act" value="ask_didi"><input type="hidden" name="question" value="генерирай видео"><button type="submit" style="background:rgba(30,30,36,.85);color:#e3e3e3;border:1px solid #444;border-radius:999px;padding:7px 12px;font-size:14px">🎬 Видео</button></form><form method="post" action="/action" style="margin:0"><input type="hidden" name="act" value="ask_didi"><input type="hidden" name="question" value="генерирай музика"><button type="submit" style="background:rgba(30,30,36,.85);color:#e3e3e3;border:1px solid #444;border-radius:999px;padding:7px 12px;font-size:14px">🎵 Музика</button></form><form method="post" action="/action" style="margin:0"><input type="hidden" name="act" value="ask_didi"><input type="hidden" name="question" value="учи се от youtube: кючек чалга 2026"><button type="submit" style="background:rgba(30,30,36,.85);color:#e3e3e3;border:1px solid #444;border-radius:999px;padding:7px 12px;font-size:14px">📚 Учи от YouTube</button></form><form method="post" action="/action" style="margin:0"><input type="hidden" name="act" value="ask_didi"><input type="hidden" name="question" value="закони"><button type="submit" style="background:rgba(30,30,36,.85);color:#e3e3e3;border:1px solid #444;border-radius:999px;padding:7px 12px;font-size:14px">⚖️ Закони</button></form><form method="post" action="/action" style="margin:0"><input type="hidden" name="act" value="ask_didi"><input type="hidden" name="question" value="одобрявам"><button type="submit" style="background:rgba(30,30,36,.85);color:#e3e3e3;border:1px solid #444;border-radius:999px;padding:7px 12px;font-size:14px">✅ Одобрявам</button></form><form method="post" action="/action" style="margin:0"><input type="hidden" name="act" value="ask_didi"><input type="hidden" name="question" value="отказвам"><button type="submit" style="background:rgba(30,30,36,.85);color:#e3e3e3;border:1px solid #444;border-radius:999px;padding:7px 12px;font-size:14px">❌ Отказвам</button></form><form method="post" action="/action" style="display:flex;gap:6px;width:100%;margin-top:6px"><input type="hidden" name="act" value="add_law"><input name="question" placeholder="Нов закон за DIDI..."><input name="owner_code" type="password" placeholder="Код на Smilen" style="width:130px;background:rgba(30,30,36,.85);color:#e3e3e3;border:1px solid #444;border-radius:999px;padding:8px 14px" style="flex:1;background:rgba(30,30,36,.85);color:#e3e3e3;border:1px solid #444;border-radius:999px;padding:8px 14px"><button type="submit" style="background:#2b3a55;color:#fff;border:none;border-radius:999px;padding:8px 14px">⚖️ Добави закон</button></form></div></details>{quick_close}<footer>
<div class="bar">
<form method="post" action="/action" style="display:flex;flex:1;min-width:0;align-items:center;gap:8px">
<input type="hidden" name="act" value="ask_didi">
<input type="text" name="question" placeholder="Питай DIDI..." autocomplete="off" autofocus>
<button class="btn send" type="submit" title="Изпрати">➤</button>
</form>
<form method="post" action="/action">
<input type="hidden" name="act" value="listen_voice">
<button class="btn" type="submit" title="Говори на DIDI (6 секунди)">🎤</button>
</form>
</div>
</footer>
<script>var c=document.getElementById('chat');c.scrollTop=c.scrollHeight;</script>
</body>
</html>"""
  return page.encode("utf-8")



class DidiHandler(BaseHTTPRequestHandler):
  def log_message(self, format, *args):
    return

  def do_GET(self):
    from urllib.parse import urlparse, parse_qs as _pq
    parsed = urlparse(self.path)
    if parsed.path != "/":
      self.send_response(404)
      self.end_headers()
      return
    sid, chat = _session_chat(self)
    owner_code = os.environ.get("DIDI_OWNER_CODE", "")
    given = (_pq(parsed.query).get("owner") or [""])[0]
    is_owner = bool(owner_code) and (given == owner_code or f"didi_owner={owner_code}" in self.headers.get("Cookie", ""))
    content = render_page(CHAT=chat, owner=is_owner)
    self.send_response(200)
    self.send_header('Set-Cookie', f'didi_sid={sid}; Path=/; Max-Age=2592000')
    if is_owner:
      self.send_header('Set-Cookie', f'didi_owner={owner_code}; Path=/; Max-Age=2592000')
    self.send_header("Content-Type", "text/html; charset=utf-8")
    self.send_header("Content-Length", str(len(content)))
    self.end_headers()
    self.wfile.write(content)

  def do_POST(self):
    length = int(self.headers.get("Content-Length", "0"))
    body = self.rfile.read(length).decode("utf-8", errors="replace")
    data = parse_qs(body)
    act = (data.get("act") or [""])[0]
    sid, CHAT = _session_chat(self)

    memory = core.load_memory()
    bank = core.load_muse_bank()
    status_msg = ""
    last_idea = ""
    answer = ""

    if act == "ask_didi":
      q = (data.get("question") or [""])[0].strip()
      if q:
        CHAT.append(("me", q))
        answer = core.ask_didi(q)
        CHAT.append(("didi", answer))
    elif act == "add_law":
        q = (data.get("question") or [""])[0].strip()
        code = (data.get("owner_code") or [""])[0].strip()
        owner = os.environ.get("DIDI_OWNER_CODE", "")
        if owner and code != owner:
            answer = "Само Smilen може да дава закони."
        else:
            answer = core.ask_didi("закон: " + q) if q else "Напиши закона първо."
        CHAT.append(("me", "закон: " + q)); CHAT.append(("didi", answer))
    elif act == "listen_voice":
        answer = core.listen_voice()
        CHAT.append(("didi", answer))
    elif act == "learn_qa":
      q = (data.get("question") or [""])[0].strip()
      a = (data.get("answer") or [""])[0].strip()
      if q and a:
        new = core.learn_qa(q, a)
        status_msg = "DIDI научи новия отговор." if new else "DIDI обнови отговора."
        answer = a
      else:
        status_msg = "Попълни и въпрос, и отговор."
    elif act == "random_idea":
      ideas = core.all_muse_ideas(bank)
      if ideas:
        last_idea = random.choice(ideas)
        core.record_activity("web_idea", last_idea)
        status_msg = "Изтеглена е идея от Muse."
      else:
        status_msg = "Базата на Muse е празна."
    elif act == "suggest_idea":
      _, cat_title, suggestion = core.get_muse_suggestion(bank)
      last_idea = f"[{cat_title}] {suggestion}"
      status_msg = f"Препоръка според най-честата категория ({cat_title})."
    elif act == "fetch_web":
      ok, result = core.fetch_web_inspiration()
      if ok:
        added = core.learn_from_muse(bank, "thought", result)
        memory["notes"].append({
            "note": f"[Интернет -> Muse] {result}",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        core.save_memory(memory)
        core.record_activity("web_fetch_learn", result, category="thought")
        last_idea = result
        status_msg = (
            "Научена е нова мисъл от интернет и е добавена в Muse."
            if added
            else "Тази мисъл вече е в Muse; записана е в бележките."
        )
      else:
        status_msg = result
    elif act == "learn_muse":
      cat = (data.get("category") or ["project"])[0]
      if cat not in {"clip", "project", "thought"}:
        cat = "project"
      text = (data.get("text") or [""])[0].strip()
      if text:
        added = core.learn_from_muse(bank, cat, text)
        memory["notes"].append({
            "note": f"[Muse / {cat}] {text}",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        core.save_memory(memory)
        core.record_activity("web_learn_muse", text, category=cat)
        status_msg = (
            "Новият шаблон е научен."
            if added
            else "Шаблонът вече съществува; записан е в бележките."
        )
      else:
        status_msg = "Въведи текст за обучение."
    elif act == "add_task":
      task_text = (data.get("task") or [""])[0].strip()
      if task_text:
        memory["tasks"].append({
            "task": task_text,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        core.save_memory(memory)
        core.record_activity("web_add_task", task_text, category="project")
        status_msg = "Задачата е добавена."
      else:
        status_msg = "Задачата не може да бъде празна."
    elif act == "add_note":
      note_text = (data.get("note") or [""])[0].strip()
      if note_text:
        memory["notes"].append({
            "note": note_text,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        core.save_memory(memory)
        core.record_activity("web_add_note", note_text, category="thought")
        status_msg = "Бележката е добавена."
      else:
        status_msg = "Бележката не може да бъде празна."
    elif act == "open_link":
      url = (data.get("url") or [""])[0]
      _, status_msg = core.open_video_link(url)

    content = render_page(status_msg=status_msg, last_idea=last_idea, answer=answer, CHAT=CHAT, owner=bool(os.environ.get('DIDI_OWNER_CODE')) and f"didi_owner={os.environ.get('DIDI_OWNER_CODE')}" in self.headers.get('Cookie',''))
    self.send_response(200)
    self.send_header('Set-Cookie', f'didi_sid={sid}; Path=/; Max-Age=2592000')
    if is_owner:
      self.send_header('Set-Cookie', f'didi_owner={owner_code}; Path=/; Max-Age=2592000')
    self.send_header("Content-Type", "text/html; charset=utf-8")
    self.send_header("Content-Length", str(len(content)))
    self.end_headers()
    self.wfile.write(content)


def main():
  server = ThreadingHTTPServer((HOST, PORT), DidiHandler)
  print(
      f"DIDI уеб интерфейс работи на http://{HOST}:{PORT} (Ctrl+C за спиране)"
  )
  try:
    server.serve_forever()
  except KeyboardInterrupt:
    print("\nСпрян.")
  finally:
    server.server_close()


if __name__ == "__main__":
  main()
