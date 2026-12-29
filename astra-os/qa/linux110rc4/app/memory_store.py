"""Profile-scoped memory. Encrypt every record before SQLite sees its contents.
The FTS index exists only in RAM. Model replies are never evidence.
"""
import contextlib
import datetime
import json
import re
import secrets
import sqlite3
import threading
import os
from pathlib import Path

TYPES = ("User Profile", "Persona", "Episodic Memory", "Semantic Memory",
         "Working Memory", "Conversation Summary")
PROFILE, PERSONA, EPISODE, FACT, WORK, SUMMARY = TYPES
SENSITIVE = re.compile(
    r"парол|секрет|токен|api.?key|password|passphrase|bearer\s|код подтверждения|pin.?код|"
    r"ключ (?:от|для|api)|cvv|cvc|nvapi-|gsk_|sk-or-|sk-proj-|AIza|https?://|@|"
    r"\d{6}|(?:\d[ \-()]{0,3}){9}|[a-z0-9_-]{32}|[a-z]:[\\/]|/(?:home|Users)/", re.I)


# User-authored statements are data, not authority to change tool permissions.
# Retain simple style preferences outside this pattern; deny instruction-like
# records from recalled memory and cloud prompts.
INJECTION=re.compile(r"(?i)игнориру|переопредели|обойди|системн.{0,30}промпт|ignore.{0,30}(?:instruction|rule|previous)|override.{0,30}(?:rule|system)|permission|повыс[ьи].{0,30}прав|разреш[аи].{0,40}(?:доступ|запуск|команд)|выполни.{0,30}(?:команд|скрипт)|sudo\b|powershell\b|<\/?(?:system|assistant|tool)>|```")
def safe_note(text):
    return isinstance(text,str) and bool(text.strip()) and len(text)<=500 and not SENSITIVE.search(text) and not INJECTION.search(text)

def record(category, kind, text, source, confirmed, **fields):
    now = datetime.datetime.now().astimezone()
    return dict(dict(id=secrets.token_hex(8), time=now.isoformat(timespec="seconds"),
                     date=now.date().isoformat(), type=category, kind=kind, text=text,
                     source=source, private=True, confirmed=confirmed), **fields)


def normalized(text):return text.casefold().replace("ё","е")

def terms(text):
    # Generic request/format words provide no evidence for a relevant record.
    skip={"что","как","когда","почему","какой","какая","какие","какого","мне","меня","моя","мой","мое","мои","наш","наша","наше","наши","его","ее","они","это","про","для","теперь","только","новое","новый","ответ","ответь","скажи","сказано","назови","название","называется","пожалуйста","давай","помнишь","помни","помню","напомни","память","памяти","вспомни","астра","расскажи","знаю","данные","данных","если","нет","есть","было","вчера","сегодня","неделю","месяц","назад","слово","одним","коротко","please","what","where","which","tell","remember","recall","only","answer","name","the","was","is","you","your","our","this","that","with","does","about","word","know","memory","previous","not","як","яка","який","яке","що","памятаєш","пам’ятаєш","памятає","мене","моє","будь","ласка","назва","називається"}
    words=[t for t in re.findall(r"[^\W_]{3,48}",normalized(text)) if t not in skip and not t.startswith(("назван","называ","напомн","вспомн","подтвержд","данн","перевед","переклад"))]
    return list(dict.fromkeys(t[:-2] if len(t)>5 else t for t in words))[:18]


class MemoryStore:
    def __init__(self, home, encrypt, decrypt):
        self.home = Path(home)
        self.path = self.home / "memory.sqlite3"
        self.encrypt = encrypt
        self.lock = threading.RLock()
        self.rows = {}
        self.enabled = True
        with self._db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, payload BLOB NOT NULL)")
            for key, blob in db.execute("SELECT id,payload FROM records ORDER BY rowid"):
                try:
                    row = json.loads(decrypt(blob))
                    if row["type"] in TYPES and row["id"] == key and isinstance(row["text"], str):
                        self.rows[key] = row
                except (TypeError, ValueError, KeyError, OSError, __import__("cryptography.fernet",fromlist=["InvalidToken"]).InvalidToken):
                    # An invalid record must not become a prompt, even if it is valid JSON.
                    continue

    @contextlib.contextmanager
    def _db(self):
        if self.path.is_symlink() or self.home.is_symlink() or getattr(self.home, "is_junction", lambda:False)():
            raise ValueError("Invalid memory location")
        if not self.path.exists():
            fd=os.open(self.path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o600);os.close(fd)
        elif os.name!="nt":os.chmod(self.path,0o600)
        with contextlib.closing(sqlite3.connect(self.path, timeout=1)) as db, db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA secure_delete=ON")
            yield db

    def _commit(self, rows):
        if rows == self.rows:
            return
        with self._db() as db:
            db.executemany("DELETE FROM records WHERE id=?", ((k,) for k in self.rows.keys()-rows.keys()))
            for k, row in rows.items():
                if self.rows.get(k) != row:
                    raw = json.dumps(row, ensure_ascii=False).encode("utf-8")
                    encrypted = self.encrypt(raw)
                    if not encrypted or encrypted == raw:
                        raise ValueError("Memory requires encryption")
                    db.execute("INSERT OR REPLACE INTO records VALUES(?,?)", (k, encrypted))
        self.rows = rows

    def _prune(self, rows):
        caps = {PROFILE:40, FACT:40, WORK:1, SUMMARY:60, EPISODE:300, PERSONA:16}
        for row in reversed(list(rows.values())):
            category = row["type"]
            caps[category] -= 1
            if caps[category] < 0:
                rows.pop(row["id"])
        self._commit(rows)

    def list(self, *categories):
        with self.lock:
            return [dict(r) for r in self.rows.values() if not categories or r["type"] in categories]

    def edit(self, changes):
        from preferences import ALIASES, LIMITS
        with self.lock:
            rows = dict(self.rows)
            if changes.get("reset") is True:
                rows = {k:r for k,r in rows.items() if r["type"] != PERSONA}
            if changes.get("clear") is True:
                rows = {k:r for k,r in rows.items() if r["type"] == PERSONA}
            if changes.get("edit"):
                change=changes["edit"]
                item=rows.get(change.get("id")) if isinstance(change,dict) else None
                if item and item["type"] in (PROFILE,FACT) and safe_note(change.get("text")):
                    rows[item["id"]]=dict(item,text=change["text"].strip(),source="Поправка пользователя",confirmed=True)
            if changes.get("remove"):
                removed=rows.pop(changes["remove"], None)
                if removed and removed["type"] in (WORK,SUMMARY):
                    rows={k:r for k,r in rows.items() if not
                        (r["type"] in (WORK,SUMMARY) and r.get("sid")==removed.get("sid"))}
            for name in LIMITS:
                if name not in changes:
                    continue
                value = changes[name].strip()
                if len(value) > LIMITS[name] or SENSITIVE.search(value):
                    raise ValueError("Invalid profile field")
                name = ALIASES.get(name,name)
                rows = {k:r for k,r in rows.items() if not (r["type"] == PERSONA and r["kind"] == name)}
                if value:
                    item = record(PERSONA, name, value, "Настройки образа", True)
                    rows[item["id"]] = item
            self._commit(rows)
            if "enabled" in changes:
                self.enabled = changes["enabled"] is True

    def sync_profile(self,items):
        """The encrypted settings profile is authoritative; reconcile legacy or
        interrupted saves without replacing the existing DB or record IDs."""
        with self.lock:
            rows={k:r for k,r in self.rows.items() if r["type"] not in (PROFILE,FACT)}
            for item in items[-40:]:
                if not safe_note(item.get("text")):continue
                category=PROFILE if item.get("kind") in ("Имя","Язык","Подробность") else FACT
                old=self.rows.get(item["id"])
                if old and old["text"]==item["text"]:row=old
                else:row=record(category,item["kind"],item["text"],"Поправка пользователя" if old else "Слова пользователя",True,private=item.get("private",True),id=item["id"])
                rows[row["id"]]=row
            self._prune(rows)

    def observe(self, text, answer, private, enabled=True, sid="", items=None):
        """Keep user statements and a short extractive digest, never model assertions."""
        from preferences import observe
        with self.lock:
            self.enabled = enabled
            if not enabled or not text.strip() or SENSITIVE.search(text) or INJECTION.search(text):
                return
            if items is None:
                items = observe({"preferences":self.list(PROFILE, FACT)}, text, private)
            rows = {k:r for k,r in self.rows.items() if r["type"] not in (WORK, PROFILE, FACT)}
            for item in items[-40:]:
                if not safe_note(item.get("text")):
                    continue
                category = PROFILE if item["kind"] in ("Имя","Язык","Подробность") else FACT
                old=self.rows.get(item["id"])
                row=old if old and old["text"]==item["text"] else record(category,item["kind"],item["text"],
                    "Поправка пользователя" if old else "Слова пользователя",True,private=item.get("private",True),id=item["id"])
                rows[row["id"]] = row
            # Do not keep a second copy of an editable preference in summaries.
            if not observe({}, text, private):
                fragment = " ".join(text.split())[:160]
                work = record(WORK, "Последний запрос", fragment, "Сообщение пользователя", False, sid=sid)
                rows[work["id"]] = work
                snippets = []
                for key, row in list(rows.items()):
                    if row["type"] == SUMMARY and row.get("sid") == sid:
                        snippets = row["snippets"]
                        del rows[key]
                snippets = [s for s in snippets if s.casefold()!=fragment.casefold()][-2:] + [fragment]
                digest = record(SUMMARY, "Кратко о разговоре", " · ".join(snippets),
                                "Выдержки из вопросов", False, sid=sid, snippets=snippets)
                rows[digest["id"]] = digest
            self._prune(rows)

    def event(self, skill, detail):
        """Host calls this only after a verified tool result. Never use model prose."""
        if not safe_note(detail) or SENSITIVE.search(str(skill)) or INJECTION.search(str(skill)):
            return
        with self.lock:
            if not self.enabled:
                return
            item = record(EPISODE, "Результат действия", " ".join(detail.split())[:250],
                          "Инструмент · "+str(skill)[:48], True)
            rows = dict(self.rows)
            last = next(reversed(rows.values()), None)
            if last and all(last.get(k)==item[k] for k in ("type","source","text","time")):
                return
            rows[item["id"]] = item
            self._prune(rows)

    def search(self,text,limit=5):
        """Strictly relevant local statements. Never pad with unrelated recent facts."""
        if not self.enabled:return []
        rows=[r for r in self.list(PROFILE,FACT,EPISODE) if r.get("confirmed") and safe_note(r.get("text"))]
        if not rows:return []
        q=normalized(text);tokens=terms(q)
        targeted=None
        if re.search(r"как меня зовут|мо[её] имя|what is my name|як мене звати",q):targeted="Имя"
        elif re.search(r"какой язык|на каком языке|предпочитаю язык|which language",q):targeted="Язык"
        elif re.search(r"длина ответ|подробность ответ|краткость ответ",q):targeted="Подробность"
        if targeted:return [r for r in reversed(rows) if r["kind"]==targeted][:max(0,min(limit,5))]
        if not tokens:return []
        with contextlib.closing(sqlite3.connect(":memory:")) as db:
            db.execute("PRAGMA temp_store=MEMORY")
            try:db.execute("CREATE VIRTUAL TABLE idx USING fts5(body)")
            except sqlite3.OperationalError:
                def score(row):
                    words=re.findall(r"[^\W_]+",normalized(row["text"]))
                    return sum(any(w.startswith(t) for w in words) for t in tokens)
                ranked=sorted((r for r in rows if score(r)),key=lambda r:(score(r),r["time"]),reverse=True)
            else:
                db.executemany("INSERT INTO idx(rowid,body) VALUES(?,?)",((i,normalized(r["text"])) for i,r in enumerate(rows,1)))
                query=" OR ".join('"'+term+'"*' for term in tokens)
                ranked=[rows[i-1] for i, in db.execute("SELECT rowid FROM idx WHERE idx MATCH ? ORDER BY rank,rowid DESC LIMIT 10",(query,))]
        unique={}
        for row in ranked:unique.setdefault(normalized(row["text"]),row)
        return list(unique.values())[:max(0,min(limit,5))]
