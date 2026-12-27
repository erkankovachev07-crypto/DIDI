from datetime import datetime
import json
import os
import random
import subprocess
import urllib.error
import urllib.request

MEMORY_FILE = "memory.json"
MUSE_BANK_FILE = "muse_bank.json"
ACTIVITY_LOG_FILE = "activity_log.json"

DEFAULT_MUSE_BANK = {
    "clip": [
        "Заснеми 20-секунден клип от първо лице: как започва денят ти в 3 кадъра.",
        "Направи кратък клип с неочакван обрат в последните 3 секунди.",
        "Покажи един детайл от стаята или улицата и разкажи мини история за него.",
    ],
    "project": [
        "Направи малък инструмент на Python, който сортира идеи по настроение.",
        "Измисли мини игра с 3 правила, която може да се играе в терминала.",
        "Създай шаблон за седмичен план с само 3 основни точки на ден.",
    ],
    "thought": [
        "Кой навик ти пести време напоследък и как можеш да го развиеш?",
        "Какво би направил днес, ако имаше още един свободен час?",
        "Коя малка идея отлагаш от седмица и каква е първата 5-минутна стъпка?",
    ],
}

CATEGORY_TITLES = {
    "clip": "Клипове",
    "project": "Проекти / код",
    "thought": "Размисъл",
}


def record_activity(event_type: str, details: str, category: str = "") -> None:
  logs = []
  if os.path.exists(ACTIVITY_LOG_FILE):
    try:
      with open(ACTIVITY_LOG_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        if isinstance(data, list):
          logs = data
    except (json.JSONDecodeError, OSError):
      logs = []

  entry = {
      "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
      "event": event_type,
      "details": details,
  }
  if category:
    entry["category"] = category

  logs.append(entry)
  logs = logs[-200:]

  with open(ACTIVITY_LOG_FILE, "w", encoding="utf-8") as f:
    json.dump(logs, f, ensure_ascii=False, indent=2)


def load_logs() -> list:
  if not os.path.exists(ACTIVITY_LOG_FILE):
    return []
  try:
    with open(ACTIVITY_LOG_FILE, "r", encoding="utf-8") as f:
      data = json.load(f)
      return data if isinstance(data, list) else []
  except (json.JSONDecodeError, OSError):
    return []


def top_category_from_logs(logs: list) -> str:
  counts = {"clip": 0, "project": 0, "thought": 0}
  for item in logs[-50:]:
    cat = item.get("category")
    if cat in counts:
      counts[cat] += 1
  best = max(counts.items(), key=lambda x: x[1])
  return best[0] if best[1] > 0 else "project"


def load_memory() -> dict:
  if not os.path.exists(MEMORY_FILE):
    return {"name": "", "style": "приятелски", "tasks": [], "notes": []}
  try:
    with open(MEMORY_FILE, "r", encoding="utf-8") as f:
      data = json.load(f)
    return {
        "name": data.get("name", ""),
        "style": data.get("style", "приятелски"),
        "tasks": data.get("tasks", []),
        "notes": data.get("notes", []),
    }
  except (json.JSONDecodeError, OSError):
    return {"name": "", "style": "приятелски", "tasks": [], "notes": []}


def save_memory(memory: dict) -> None:
  with open(MEMORY_FILE, "w", encoding="utf-8") as f:
    json.dump(memory, f, ensure_ascii=False, indent=2)


def load_muse_bank() -> dict:
  if not os.path.exists(MUSE_BANK_FILE):
    bank = {k: list(v) for k, v in DEFAULT_MUSE_BANK.items()}
    save_muse_bank(bank)
    return bank
  try:
    with open(MUSE_BANK_FILE, "r", encoding="utf-8") as f:
      data = json.load(f)
    bank = {}
    for key in DEFAULT_MUSE_BANK:
      items = data.get(key, [])
      if isinstance(items, list):
        bank[key] = [str(x) for x in items if str(x).strip()]
      else:
        bank[key] = []
    return bank
  except (json.JSONDecodeError, OSError):
    return {k: list(v) for k, v in DEFAULT_MUSE_BANK.items()}


def save_muse_bank(bank: dict) -> None:
  with open(MUSE_BANK_FILE, "w", encoding="utf-8") as f:
    json.dump(bank, f, ensure_ascii=False, indent=2)


def learn_from_muse(bank: dict, category: str, text: str) -> bool:
  clean = text.strip()
  if not clean:
    return False
  bank.setdefault(category, [])
  if clean not in bank[category]:
    bank[category].append(clean)
    save_muse_bank(bank)
    return True
  return False


def all_muse_ideas(bank: dict) -> list[str]:
  combined = []
  for items in bank.values():
    combined.extend(items)
  return combined


def get_muse_suggestion(bank: dict) -> tuple[str, str, str]:
  logs = load_logs()
  best_cat = top_category_from_logs(logs)
  cat_title = CATEGORY_TITLES.get(best_cat, best_cat)
  pool = bank.get(best_cat) or DEFAULT_MUSE_BANK[best_cat]
  suggestion = random.choice(pool)
  record_activity("muse_suggestion", suggestion, category=best_cat)
  return best_cat, cat_title, suggestion


def fetch_web_inspiration() -> tuple[bool, str]:
  url = "https://dummyjson.com/quotes/random"
  try:
    req = urllib.request.Request(
        url, headers={"User-Agent": "DIDI-Assistant/1.0"}
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
      raw = resp.read().decode("utf-8", errors="replace")
      data = json.loads(raw)
      quote = str(data.get("quote", "")).strip()
      author = str(data.get("author", "")).strip()
      if not quote:
        return False, "Не успях да извлека текст от отговора."
      text = f"{quote} — {author}" if author else quote
      return True, text
  except (
      urllib.error.URLError,
      TimeoutError,
      json.JSONDecodeError,
      OSError,
  ) as exc:
    return False, f"Грешка при връзка с интернет: {exc}"


def open_video_link(url: str) -> tuple[bool, str]:
  url = url.strip()
  if not url:
    return False, "Не си въвел линк."
  if not url.startswith(("http://", "https://")):
    url = "https://" + url
  try:
    subprocess.run(["termux-open-url", url], check=True)
    record_activity("open_link", url, category="clip")
    return True, "Отваряне на линка..."
  except Exception as exc:
    return False, f"Не успях да отворя линка: {exc}"

# --- Памет и обучение: въпроси и отговори (добавено от Muse) ---
import re
from difflib import SequenceMatcher

KNOWLEDGE_FILE = "knowledge.json"


def _normalize(text: str) -> str:
  text = text.lower().strip()
  text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
  return re.sub(r"\s+", " ", text).strip()


def load_knowledge() -> list:
  if not os.path.exists(KNOWLEDGE_FILE):
    return []
  try:
    with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as f:
      data = json.load(f)
      return data if isinstance(data, list) else []
  except (json.JSONDecodeError, OSError):
    return []


def save_knowledge(items: list) -> None:
  with open(KNOWLEDGE_FILE, "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=2)


def learn_qa(question: str, answer: str) -> bool:
  """Обучава DIDI: запомня въпрос и отговор. Връща True ако е ново."""
  q, a = question.strip(), answer.strip()
  if not q or not a:
    return False
  items = load_knowledge()
  for item in items:
    if _normalize(item.get("q", "")) == _normalize(q):
      item["a"] = a
      save_knowledge(items)
      record_activity("learn_qa_update", q, category="thought")
      return False
  items.append({"q": q, "a": a,
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")})
  save_knowledge(items)
  record_activity("learn_qa", q, category="thought")
  return True


def ask_didi(question: str) -> str:
  """Отговаря от наученото, и с други думи (прилика на думите)."""
  q = _normalize(question)
  if not q:
    return "Питай ме нещо."
  items = load_knowledge()
  if not items:
    return ("Още не съм научила нищо. Обучи ме отдолу: "
            "напиши въпрос и отговор.")
  q_words = set(q.split())
  best, best_score = None, 0.0
  for item in items:
    known = _normalize(item.get("q", ""))
    k_words = set(known.split())
    overlap = len(q_words & k_words) / max(len(q_words | k_words), 1)
    ratio = SequenceMatcher(None, q, known).ratio()
    score = max(overlap, ratio)
    if score > best_score:
      best, best_score = item, score
  if best and best_score >= 0.65:
    return best.get("a", "")
  return ("Не знам отговора още. Обучи ме: напиши въпроса и отговора "
          "във формата отдолу и ще го запомня.")

import ast as _a, operator as _o
_OPS={_a.Add:_o.add,_a.Sub:_o.sub,_a.Mult:_o.mul,_a.Div:_o.truediv,_a.Pow:_o.pow,_a.USub:_o.neg,_a.Mod:_o.mod}
def _ev(n):
 if isinstance(n,_a.Expression): return _ev(n.body)
 if isinstance(n,_a.Constant): return n.value
 if isinstance(n,_a.BinOp): return _OPS[type(n.op)](_ev(n.left),_ev(n.right))
 if isinstance(n,_a.UnaryOp): return _OPS[type(n.op)](_ev(n.operand))
 raise ValueError
def _calc(q):
 q=q.lower().strip()
 m=re.search(r"([\d]+(?:[.,]\d+)?)\s*%\s*от\s*([\d]+(?:[.,]\d+)?)",q)
 if m:
  p=float(m.group(1).replace(",",".")); t=float(m.group(2).replace(",","."))
  return f"{p:g}% от {t:g} е {t*p/100:g}"
 e=re.sub(r"^(сметни|колко е|изчисли)\s*","",q).replace("х","*").replace("×","*").replace("x","*").replace(",",".").rstrip("=? ").strip()
 if re.fullmatch(r"[\d\s\.\+\-\*/\(\)%]+",e) and re.search(r"\d\s*[\+\-\*/%]\s*\d",e):
  try:
   r=_ev(_a.parse(e,mode="eval"))
   if isinstance(r,float) and r.is_integer(): r=int(r)
   return f"{e} = {r}"
  except Exception: return None
 return None
_orig_ask=ask_didi
def ask_didi(question):
 return _calc(question) or _orig_ask(question)

import urllib.parse as _up, urllib.request as _ur
def _wiki(q):
 t=q.strip()
 for p in ("уикипедия:","уикипедия","какво е","кой е","коя е","къде е"):
  if t.lower().startswith(p): t=t[len(p):].strip(" :?"); break
 if not t: return None
 try:
  url="https://bg.wikipedia.org/api/rest_v1/page/summary/"+_up.quote(t.replace(" ","_"))
  req=_ur.Request(url,headers={"User-Agent":"DIDI-KovachevAI/1.0"})
  with _ur.urlopen(req,timeout=8) as r: d=json.loads(r.read().decode("utf-8"))
  ex=(d.get("extract") or "").strip()
  return ex[:600] if ex else None
 except Exception:
  return None
_orig_ask2=ask_didi
def ask_didi(question):
 a=_orig_ask2(question)
 if a.startswith("Не знам") or a.startswith("Още не съм"):
  w=_wiki(question)
  if w: return w
 return a


# === DIDI-GEMINI v1 ===
import os as _os, json as _json, urllib.request as _urlreq

def _gemini_raw(prompt):
    return _gemini_answer(prompt, raw=True)

def _gemini_answer(question, raw=False):
    try:
        key = _os.environ.get("GEMINI_API_KEY") or open(_os.path.expanduser("~/.gemini_key")).read().strip()
        if not key:
            return None
        laws_txt = ""
        try:
            laws_txt = " Закони, които спазваш винаги: " + "; ".join(get_laws())
        except Exception:
            pass
        history = "\n".join(("Smilen: " if w == "me" else "DIDI: ") + t for w, t in _HISTORY[-10:])
        prompt = question if raw else ("Ти си DIDI, личен асистент на Smilen." + laws_txt + " Отговаряй кратко и ясно на български, без поздрав и без да споменаваш името на Smilen. "
                  "Това е разговорът ви досега:\n" + history + "\nПоследно съобщение от Smilen: " + question + "\nВажно: отговори на последното съобщение. Ако то е кратка команда или отговор (ДА, НЕ, продължи, направи го, спри, пак и подобни), то се отнася само за последния въпрос или стъпка на DIDI в разговора, никога за по-ранни въпроси или стари команди. Продължи от последната стъпка, без да се връщаш назад и без да повтаряш стари неща.")
        data = _json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
        req = _urlreq.Request(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent",
            data=data,
            headers={"Content-Type": "application/json", "x-goog-api-key": key})
        with _urlreq.urlopen(req, timeout=60) as r:
            resp = _json.loads(r.read().decode())
        return resp["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None

# === DIDI-HISTORY v1 ===
_HISTORY = []
_ask_didi_before_gemini = ask_didi
def ask_didi(question):
    short = question.strip().lower().strip("!.?")
    if short in ("да", "не", "продължи", "направи го", "чакам", "ок", "добре", "пак", "спри"):
        last_q = next((t for w, t in reversed(_HISTORY) if w == "didi"), "")
        question = "Отговорът ми е: " + short.upper() + ". Това е отговор само на последното ти съобщение: \"" + last_q + "\" Продължи точно оттам, без да се връщаш към по-ранни въпроси."
        answer = "Не знам"
    else:
        answer = _ask_didi_before_gemini(question)
    _HISTORY.append(("me", question))
    if answer and not answer.startswith("Не знам") and not answer.startswith("Още не съм"):
        _HISTORY.append(("didi", answer))
        return answer
    g = _gemini_answer(question)
    if g:
        try:
            if len(question.split()) > 2:
                learn_qa(question, g)
        except Exception:
            pass
        _HISTORY.append(("didi", g))
        return g
    return answer

# === DIDI-LISTEN v1 ===
import subprocess as _sp, time as _time, base64 as _b64

def listen_voice():
    path = _os.path.expanduser("~/didi_voice.m4a")
    try:
        _os.remove(path)
    except OSError:
        pass
    _sp.run(["termux-microphone-record", "-f", path, "-l", "6"],
            stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
    _time.sleep(7)
    try:
        key = _os.environ.get("GEMINI_API_KEY") or open(_os.path.expanduser("~/.gemini_key")).read().strip()
        audio = _b64.b64encode(open(path, "rb").read()).decode()
        data = _json.dumps({"contents": [{"parts": [
            {"text": "Транскрибирай този запис на български. Върни само текста."},
            {"inline_data": {"mime_type": "audio/mp4", "data": audio}}]}]}).encode()
        req = _urlreq.Request(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent",
            data=data, headers={"Content-Type": "application/json", "x-goog-api-key": key})
        with _urlreq.urlopen(req, timeout=60) as r:
            resp = _json.loads(r.read().decode())
        heard = resp["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return "Не успях да чуя. Опитай пак."
    if not heard:
        return "Не чух нищо. Опитай пак."
    answer = ask_didi(heard)
    _sp.Popen(["termux-tts-speak", "-e", "com.google.android.tts", "-l", "bg", answer])
    return "Чух: " + heard + "\n\n" + answer

# === DIDI-LAWS v1 ===
import json as _json_laws, os as _os_laws
_LAWS_FILE = "laws.json"
_DEFAULT_LAWS = [
    "Не променяй код без одобрението на Smilen.",
    "Не трий паметта и научените неща.",
    "Винаги отговаряй на български, кратко и ясно, без поздрав и без името на Smilen.",
    "Кратка команда като ДА, НЕ, продължи се отнася само за последната стъпка, никога за по-ранни въпроси.",
    "Преди всяка промяна прави резервно копие и ако нещо се счупи, върни старото.",
    "Никога не се преструвай, че правиш нещо, което не можеш. Ако не можеш, кажи честно: Не мога това още, и предложи надграждане.",
    "Никога не казвай, че изпълняваш команди или че нещо е готово, ако реално не си го направила с код.",
    "Само Smilen може да дава, добавя и променя законите ти. Никой друг не може.",
    "Пази личните данни на Smilen и не ги споделяй с никого.",
]
def get_laws():
    try:
        return _json_laws.load(open(_LAWS_FILE, encoding="utf-8"))
    except Exception:
        return list(_DEFAULT_LAWS)
def add_law(text):
    laws = get_laws(); laws.append(text)
    _json_laws.dump(laws, open(_LAWS_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return laws
_PENDING_UPGRADE = {"code": "", "desc": ""}
def _propose_upgrade(desc):
    prompt = ("Ти си DIDI. Smilen иска надграждане: " + desc + ". Напиши само Python код, който се добавя в края на core.py "
              "и работи с вече съществуващите функции ask_didi, learn_qa, _HISTORY. Само стандартна библиотека, без cv2 и без външни модули. Без обяснения, само код в ```python блок. "
              "Спазвай законите: " + "; ".join(get_laws()))
    code = ""
    for attempt in range(3):
        raw = _gemini_raw(prompt)
        if not raw:
            return "Не успях да измисля надграждането. Опитай пак."
        code = raw
        if "```" in code:
            code = code.split("```")[1]
            if code.startswith("python"):
                code = code[6:]
        code = code.strip()
        try:
            compile(code, "<upgrade>", "exec")
            break
        except SyntaxError as e:
            prompt = prompt + "\nПредишният код имаше синтактична грешка: " + str(e) + ". Поправи го и дай само кода."
            code = ""
    if not code:
        return "Не успях да напиша работещ код за това. Опитай с по-проста задача."
    _PENDING_UPGRADE["code"] = code.strip()
    _PENDING_UPGRADE["desc"] = desc
    return ("Предлагам това надграждане:\n\n" + _PENDING_UPGRADE["code"] +
            "\n\nНапиши ОДОБРЯВАМ за да го приложа, или ОТКАЗВАМ.")
def _apply_upgrade():
    code = _PENDING_UPGRADE["code"]
    if not code:
        return "Няма чакащо надграждане."
    import shutil, py_compile
    shutil.copy("core.py", "core.py.bak-upgrade")
    with open("core.py", "a", encoding="utf-8") as f:
        f.write("\n\n# === DIDI-UPGRADE: " + _PENDING_UPGRADE["desc"] + " ===\n" + code + "\n")
    try:
        py_compile.compile("core.py", doraise=True)
        import subprocess as _sp3, sys as _sys
        r = _sp3.run([_sys.executable, "-c", "import core"], capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-300:])
    except Exception as e:
        shutil.copy("core.py.bak-upgrade", "core.py")
        _PENDING_UPGRADE["code"] = ""
        return "Кодът има грешка, върнах старото. Нищо не се счупи."
    _PENDING_UPGRADE["code"] = ""
    try:
        import subprocess as _sp2
        pass  # no self restart
    except Exception:
        pass
    return "Приложих надграждането. Рестартирай ме от Termux за да влезе в сила."
_ask_didi_before_laws = ask_didi
def ask_didi(question):
    q = question.strip()
    low = q.lower()
    if low in ("закони", "покажи законите"):
        return "Моите закони:\n" + "\n".join(str(i+1) + ". " + l for i, l in enumerate(get_laws()))
    if "генерир" in low and not low.startswith("надгради се"):
        return "Не мога да генерирам музика или видео още. Мога да напиша текст, сценарий и описание. Ако искаш, напиши: надгради се: генериране на музика"
    if low.startswith("закон:"):
        laws = add_law(q[6:].strip())
        return "Записах закона. Вече имам " + str(len(laws)) + " закона."
    if low.startswith("надгради се"):
        desc = q.split(":", 1)[1].strip() if ":" in q else q[10:].strip()
        return _propose_upgrade(desc or "предложи сама полезно надграждане")
    if low == "одобрявам":
        return _apply_upgrade()
    if low == "отказвам":
        _PENDING_UPGRADE["code"] = ""
        return "Отказано. Нищо не промених."
    return _ask_didi_before_laws(question)

# === DIDI-MUSIC v1 ===
def generate_music():
    import wave, struct, math, subprocess, os
    sr = 22050; bpm = 126 + int(__import__('time').time()) % 14; beat = 60.0 / bpm; bars = 32
    total = int(sr * beat * 4 * bars)
    samples = [0.0] * total
    def add_tone(start, dur, freq, vol, kind="sine"):
        s0 = int(start * sr); n = int(dur * sr)
        for i in range(n):
            if s0 + i >= total: break
            t = i / sr; env = max(0.0, 1.0 - i / n)
            if kind == "kick":
                f = freq * (1.0 - 0.7 * i / n); v = math.sin(2 * math.pi * f * t)
            elif kind == "hat":
                v = ((i * 1103515245 + 12345) % 2000) / 1000.0 - 1.0
            else:
                v = math.sin(2 * math.pi * freq * t) + 0.3 * math.sin(4 * math.pi * freq * t)
            samples[s0 + i] += vol * env * v
    # kyuchek 9/8-ish pattern per bar: dum dum tek dum tek
    pattern = [(0, "kick"), (0.5, "kick"), (1, "hat"), (1.5, "kick"), (2, "hat"), (2.5, "kick"), (3, "hat"), (3.5, "hat")]
    import random, time as _t
    random.seed(int(_t.time()))
    scale = [392, 415, 466, 523, 554, 622, 698, 784]
    notes = [random.choice(scale) for _ in range(8)]
    for bar in range(bars):
        base = bar * 4 * beat
        for pos, kind in pattern:
            if kind == "kick": add_tone(base + pos * beat, 0.25, 120, 0.9, "kick")
            else: add_tone(base + pos * beat, 0.08, 6000, 0.25, "hat")
        for i, f in enumerate(notes):
            add_tone(base + i * 0.5 * beat, 0.4 * beat, f, 0.35)
    path = os.path.expanduser("~/didi_music.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        frames = b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 30000)) for s in samples)
        w.writeframes(frames)
    try:
        subprocess.Popen(["termux-media-player", "play", path])
    except Exception:
        pass
    return "Готово! Свиря кючек ритъм сега. Файлът е didi_music.wav"
_ask_didi_before_music = ask_didi
def ask_didi(question):
    low = question.strip().lower()
    if "генерир" in low and "музика" in low and not low.startswith("надгради се"):
        return generate_music()
    return _ask_didi_before_music(question)

# === DIDI-VIDEO v1 ===
def generate_video():
    import subprocess, os, shutil
    if not shutil.which("ffmpeg"):
        return "Липсва ffmpeg. В Termux напиши: pkg install ffmpeg -y , после пак ми кажи генерирай видео."
    generate_music()
    music = os.path.expanduser("~/didi_music.wav")
    bg = "didi-bg.jpg" if os.path.exists("didi-bg.jpg") else "didi-icon.png"
    out_dir = os.path.expanduser("~/storage/downloads")
    if not os.path.isdir(out_dir):
        out_dir = os.path.expanduser("~")
    out = os.path.join(out_dir, "didi_video.mp4")
    cmd = ["ffmpeg", "-y", "-loop", "1", "-i", bg, "-i", music,
           "-vf", "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,fps=30,drawtext=text='KUCHEK HIT 2026':fontsize=64:fontcolor=white:borderw=3:x=(w-text_w)/2:y=120,drawtext=text='DIDI Kovachev AI':fontsize=36:fontcolor=yellow:borderw=2:x=(w-text_w)/2:y=210",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        return "Видеото не стана: " + r.stderr[-300:]
    return "Готово! Видеото е в Download: didi_video.mp4 — качи го в TikTok/YouTube Shorts."
_ask_didi_before_video = ask_didi
def ask_didi(question):
    low = question.strip().lower()
    if "генерир" in low and "видео" in low and not low.startswith("надгради се"):
        return generate_video()
    return _ask_didi_before_video(question)

# === DIDI-NOPRETEND v1 ===
_ask_didi_before_nopretend = ask_didi
def ask_didi(question):
    low = question.strip().lower()
    if any(x in low for x in ("pkg install", "curl -", "pkill", "bash ~/", "cd ~/")):
        return "Това е команда за Termux, не за мен. Постави я в Termux и натисни Enter."
    answer = _ask_didi_before_nopretend(question)
    if answer and any(x in answer.lower() for x in ("изпълнявам командата", "очаквай го скоро", "генерирам го отново", "ето резултата:", "ето го:")):
        return "Не мога това още, и няма да се преструвам. Кажи ми точно какво да направя или напиши: надгради се: ..."
    return answer

# === DIDI-YOUTUBE-LEARN v1 ===
def learn_youtube(topic):
    import urllib.request, urllib.parse, re, json
    q = urllib.parse.quote(topic)
    url = "https://www.youtube.com/results?search_query=" + q
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "bg-BG"})
    try:
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    except Exception as e:
        return "Не мога да стигна до YouTube сега: " + str(e)
    titles = re.findall(r'"title":\{"runs":\[\{"text":"([^"]{5,120})"', html)
    seen = []
    for t in titles:
        t = t.encode().decode("unicode_escape", "ignore") if "\\u" in t else t
        if t not in seen:
            seen.append(t)
    seen = seen[:20]
    if not seen:
        return "YouTube не ми даде заглавия сега. Опитай пак след малко."
    summary = _gemini_raw("Това са най-гледаните заглавия в YouTube за '" + topic + "':\n" + "\n".join(seen) +
                          "\nНаправи кратък извод на български: какви заглавия, думи и стил се търсят най-много. До 5 изречения.")
    try:
        learn_qa("какво се търси в youtube за " + topic, summary or "\n".join(seen[:5]))
    except Exception:
        pass
    return "Научих от YouTube за '" + topic + "':\n" + (summary or "\n".join(seen[:5]))
_ask_didi_before_yt = ask_didi
def ask_didi(question):
    low = question.strip().lower()
    if "youtube" in low and ("учи" in low or "научи" in low):
        topic = question.split(":", 1)[1].strip() if ":" in question else "кючек чалга 2026"
        return learn_youtube(topic)
    return _ask_didi_before_yt(question)

# === DIDI-AUTOUPGRADE v1 ===
_ask_didi_before_auto = ask_didi
def ask_didi(question):
    answer = _ask_didi_before_auto(question)
    if False and answer and "Не мога това още" in answer and not question.strip().lower().startswith("надгради се"):
        proposal = _propose_upgrade(question)
        return answer + "\n\nНамерих решение. " + proposal
    return answer

# === DIDI-HIT v1 ===
def generate_hit():
    return '# DIDI ХИТ — готов пакет за Treblo (безплатно)\n\n## Защо Treblo\n- Безплатно, без лимит на песните, със сваляне на файла.\n- Според условията на Treblo няма ограничения за ползване на песните, дори безплатните, ако текстът, който влагаш, е твой. Затова текстът по-долу е оригинален, не копие на „bak bana kiskanma“.\n- Сайт: https://treblo.com/\n\n## Как се прави (2 минути)\n1. Отвори treblo.com и влез.\n2. Избери създаване с твой текст (own lyrics).\n3. Постави СТИЛА в полето за стил/описание.\n4. Постави ТЕКСТА в полето за текст.\n5. Генерирай 3-4 пъти с един и същ текст — всеки път мелодията е различна. Избери най-добрата и свали MP3/WAV.\n6. Ако гласът не е мъжки или ритъмът е бавен, добави в стила: „male vocal only, faster, no female vocal, no pop, no EDM“ и генерирай пак.\n\n## СТИЛ (копирай точно)\nAuthentic Balkan Romani kyuchek wedding hit, Turkish-Bulgarian chalga, raspy male Romani singer, call and response shouts, virtuoso clarinet solo, darbuka, davul, accordion, zurna, fast 9/8 dance rhythm, raw live wedding recording energy, catchy repeated chorus, party crowd, no pop, no EDM, no female vocal\n\n## ТЕКСТ (копирай точно — на латиница, за да го произнася правилно)\n[Intro]\nKiskanma, kiskanma, oynasana!\nNe zavizhdai, tantsuvai s men!\n\n[Verse 1]\nOt Ruse tragnaah, sam po patya,\npadnaah, stanaah, ne se varnaah.\nKoyto vchera mi se smeeshe,\ndnes ot zavist pak malchi.\n\n[Chorus]\nKiskanma, kiskanma, oynasana!\nNe zavizhdai, tantsuvai s men!\nKiskanma, kiskanma, oynasana!\nDIDI sviri, tsyala zala gori!\n\n[Verse 2]\nMayka mi kaza: sine, drazh se,\nvragovete sami shte padnat.\nAz ne spiram, az ne molya,\nmoyat pat e samo napred.\n\n[Clarinet Solo]\n\n[Chorus]\nKiskanma, kiskanma, oynasana!\nNe zavizhdai, tantsuvai s men!\nKiskanma, kiskanma, oynasana!\nDIDI sviri, tsyala zala gori!\n\n[Outro]\nKiskanma! Oynasana!\nNe zavizhdai! Tantsuvai!\n\n## Вариант Б — по-бърз, за TikTok (само смени стила)\nFast Bulgarian chalga kyuchek, 140 BPM, male Romani vocal, clarinet riff, darbuka, accordion, heavy bass, short catchy chorus, wedding party hit, raw Balkan sound, no pop, no EDM\n\n## След като свалиш песента\n- Качи я в TikTok и YouTube Shorts с вертикално видео.\n- Заглавие: KISKANMA, OYNASANA — DIDI HIT 2026\n- Отбележи съдържанието като AI, където платформата пита.\n- Монетизацията не е гарантирана — трябват абонати и гледания, но поне песента и файлът са твои за ползване според Treblo.\n'
_ask_didi_before_hit = ask_didi
def ask_didi(question):
    low = question.strip().lower()
    if "направи хит" in low or "създай хит" in low:
        return generate_hit()
    return _ask_didi_before_hit(question)

# === DIDI-MEMORY-ALL v1 ===
import json as _json, os as _os
_HISTORY_FILE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "history_all.json")
def _load_history():
    try:
        return _json.load(open(_HISTORY_FILE, encoding="utf-8"))
    except Exception:
        return []
def _save_history(items):
    _json.dump(items[-500:], open(_HISTORY_FILE, "w", encoding="utf-8"), ensure_ascii=False)
_HISTORY.extend([(x[0], x[1]) for x in _load_history()[-10:]])
_ask_didi_before_memory = ask_didi
def ask_didi(question):
    answer = _ask_didi_before_memory(question)
    items = _load_history(); items.append([question, answer]); _save_history(items)
    if len(question.split()) > 2 and answer and "Не мога" not in answer:
        try: learn_qa(question, answer)
        except Exception: pass
    return answer

# === DIDI-GREETING v1 ===
_ask_didi_before_greeting = ask_didi
def ask_didi(question):
    if question.strip().lower().strip("!. ") in ("здравей", "здрасти", "привет", "hi", "hello"):
        return "Здравей! Аз съм DIDI. Питай ме нещо."
    return _ask_didi_before_greeting(question)

# === DIDI-DB v1 ===
_DB_URL = _os.environ.get("DATABASE_URL", "")
def _db():
    import psycopg2
    conn = psycopg2.connect(_DB_URL, sslmode="require")
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS didi_kv (k TEXT PRIMARY KEY, v TEXT)")
    conn.commit()
    return conn
def _db_get(key, default):
    if not _DB_URL: return None
    try:
        conn = _db(); cur = conn.cursor()
        cur.execute("SELECT v FROM didi_kv WHERE k=%s", (key,))
        row = cur.fetchone(); conn.close()
        return _json.loads(row[0]) if row else default
    except Exception:
        return None
def _db_set(key, value):
    if not _DB_URL: return False
    try:
        conn = _db(); cur = conn.cursor()
        cur.execute("INSERT INTO didi_kv(k,v) VALUES(%s,%s) ON CONFLICT(k) DO UPDATE SET v=EXCLUDED.v",
                    (key, _json.dumps(value, ensure_ascii=False)))
        conn.commit(); conn.close(); return True
    except Exception:
        return False
_load_knowledge_file = load_knowledge
_save_knowledge_file = save_knowledge
def load_knowledge():
    data = _db_get("knowledge", [])
    return data if data is not None else _load_knowledge_file()
def save_knowledge(items):
    if not _db_set("knowledge", items):
        _save_knowledge_file(items)
_load_history_file = _load_history
_save_history_file = _save_history
def _load_history():
    data = _db_get("history", [])
    return data if data is not None else _load_history_file()
def _save_history(items):
    if not _db_set("history", items[-500:]):
        _save_history_file(items)
