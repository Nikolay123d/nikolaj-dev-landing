"""Astra Core. Pure computations and typed proposals, never OS execution."""
import ast, datetime as dt, json, math, operator as op, re, time
from dataclasses import dataclass
from memory_store import SENSITIVE, INJECTION

@dataclass(frozen=True)
class Skill:
    permission:str
    argument:str
    proof:str
SKILLS={
    "open_browser":Skill("full","","navigation"),
    "open_application":Skill("full",r"блокнот|калькулятор|opera|chrome|edge|notepad|calculator","process"),
    "window_control":Skill("full",r"[\w .\-]{2,60}","foreground"),
    "search_web":Skill("full",r"[\w ?!.,+\-]{2,160}","navigation"),
    "chess_control":Skill("full","","board"),
    "get_time":Skill("local","","clock"),
    "calculator":Skill("local",r"[0-9+*/().,% \-]{1,120}","number"),
    "memory_search":Skill("memory",r".{1,160}","rows"),
    "memory_update":Skill("memory",r".{1,160}","saved"),
    "reminders":Skill("profile",r".{1,160}","saved"),
    "patrol_mode":Skill("voice","","mode"),
    "conversation_mode":Skill("voice","","mode"),
}
ACTIONS=[k for k,v in SKILLS.items() if v.permission in ("full","voice")]
SCHEMA={"type":"object","properties":{"name":{"type":"string","enum":[*ACTIONS,"none"]},"argument":{"type":"string"}},"required":["name","argument"],"additionalProperties":False}
def context(role,turns,text):
    # At most 2900 UTF-8 bytes before template overhead, even with byte fallback.
    def cut(s,n):return s.encode()[:n].decode('utf8','ignore')
    now=dt.datetime.now().astimezone().strftime('%Y-%m-%d %H:%M %z')
    available=2900-len(text.encode())
    if available<250:raise ValueError("Раздели длинный запрос на части.")
    compact=role.startswith("You are ") and "requested language and format" in role
    # Compact factual prompts need no irrelevant date unless the question depends on dates.
    wants_date=bool(re.search(r"вчера|сегодня|завтра|недел|месяц|дата|today|yesterday|tomorrow|date|вчора|сьогодні",text,re.I))
    system=cut(role,min(1900,available-100))+("\nДата и время "+now if not compact or wants_date else "")
    remaining=available-len(system.encode())
    last=[]
    recall=bool(re.search(r"помни|памят|напомни|вспомни|remember|recall|предыдущ|ранее|продолж|исправь (?:это|предыдущ)",text,re.I))
    # Standalone output-constrained tasks do not benefit from old replies.
    for r in reversed(turns[-6:] if not compact or recall else []):
        if remaining<32:break
        if SENSITIVE.search(r["text"]) or INJECTION.search(r["text"]):continue
        part=cut(r["text"],min(remaining,400))
        last.append(dict(role=r["role"],content=part))
        remaining-=len(part.encode())
    return [dict(role="system",content=system),*reversed(last),dict(role="user",content=text)]

def candidate(text):
    if re.search(r"(?:\bпамят|\bвспомн|\bнапомн|\bличн\w* запис|\bна компью|\bв (?:профиле|файле|чате))",text,re.I) or SENSITIVE.search(text) or INJECTION.search(text):return None
    if re.match(r"(?:астра[, ]+)?(?:пожалуйста[, ]+)?(?:оцени|посмотри) ",text,re.I) and not re.search(r"доск|шахмат|позици|браузер|окно",text,re.I):return None
    return re.fullmatch(r"(?:астра[, ]+)?(?:пожалуйста[, ]+|можешь (?:мне )?|будь добра[, ]+|мне нужно,? чтобы ты )?(?:открыть|открыла|открой|запустить|запусти|запустила|переключить|переключи(?:сь)?|найти|найди|поищи|посмотри|включи|перейди|оцени) [^\n;|\x60]{1,175}",text,re.I)
def validate(plan,text):
    if not candidate(text) or not isinstance(plan,dict) or set(plan)!={"name","argument"}:return
    name,arg=plan["name"],plan["argument"]
    if name not in ACTIONS or not isinstance(arg,str) or not re.fullmatch(SKILLS[name].argument,arg,re.I) or SENSITIVE.search(arg) or INJECTION.search(arg):return
    src=text.casefold()
    if arg.casefold() not in src or re.search(r"\b(?:не|вместо|затем|потом|если|отмени|нельзя|удали|отправь)\b",src):return
    intent={"open_application":"откр|запуст","open_browser":r"браузер","window_control":"окно|окну|окна","search_web":"найти|найди|поищи|поиск","chess_control":"доск|шахмат|позици","patrol_mode":"патрул|охот","conversation_mode":"разговор|голосов"}
    if not re.search(intent[name],src):return
    if name=="open_application" and arg.casefold() not in src.split() and not src.rstrip("?.!").endswith(" "+arg.casefold()):return
    return dict(name=name,argument=arg)
def plan(local,text,cancel):
    if not candidate(text):return
    # Use exact deterministic recognition before spending a model call; still
    # validate against the original owner text and require UI/host confirmation.
    clean=re.sub(r"^(?:астра[, ]+|пожалуйста[, ]+|можешь (?:мне )?|будь добра[, ]+)+","",text,flags=re.I).rstrip("?.!")
    for kind,pattern in (("open_application",r"(?:открой|открыть|запусти|запустить) (.+)"),
                         ("search_web",r"(?:найти|найди|поищи) (?:в (?:интернете|сети|браузере) )?(.+)")):
        m=re.fullmatch(pattern,clean,re.I)
        if m:
            exact=validate(dict(name=kind,argument=m[1]),text)
            if exact:return exact
    try:
        msg=[dict(role="system",content="Выбери одно действие из списка. Аргумент — точное название приложения или окна, либо поисковая фраза дословно из запроса. Для браузера, режимов и оценки шахмат аргумент пустой. При сомнении none. "+", ".join(ACTIONS)),
             dict(role="user",content=text)]
        raw=local.reply(msg,cancel,schema=SCHEMA)
        if len(raw)<800:return validate(json.loads(raw),text)
    except (ValueError,TypeError,RuntimeError,TimeoutError,OSError,KeyError):pass

def calculate(expr):
    if not re.fullmatch(SKILLS["calculator"].argument,expr):raise ValueError()
    operations={ast.Add:op.add,ast.Sub:op.sub,ast.Mult:op.mul,ast.Div:op.truediv,ast.Mod:op.mod,ast.Pow:op.pow,ast.FloorDiv:op.floordiv}
    def solve(n):
        if isinstance(n,ast.Constant) and type(n.value) in (float,int):v=n.value
        elif isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):v=solve(n.operand)*(-1 if isinstance(n.op,ast.USub) else 1)
        elif isinstance(n,ast.BinOp) and type(n.op) in operations:
            x,y=solve(n.left),solve(n.right)
            if isinstance(n.op,ast.Pow) and abs(y)>12:raise ValueError()
            v=operations[type(n.op)](x,y)
        else:raise ValueError()
        if type(v) not in (int,float) or not math.isfinite(v) or abs(v)>10**16:raise ValueError()
        return v
    result=solve(ast.parse(expr.replace(",","."),mode="eval").body)
    return str(result) if isinstance(result,int) else format(result,".14g")

def arithmetic_text(text):
    """Keep mathematical data separate from optional polite and formatting phrases."""
    s=" ".join(text.casefold().split()).replace("ё","е").replace("’","'")
    if len(s)>340:return text
    s=re.sub(r"^(?:(?:astra|астра)[, ]+)?(?:(?:please|пожалуйста|будь ласка)[, ]+)?"
             r"(?:(?:what is|what's|how much is|how much does|calculate|compute|evaluate|"
             r"сколько будет|сколько получится|чему равно|вычисли|посчитай|"
             r"скільки буде|чому дорівнює|порахуй|обчисли)\s*:?\s+)?","",s)
    s=re.sub(r"[\s.,!?=:;]+(?:(?:answer|respond|reply)(?: with| in| using)? (?:only )?(?:(?:a|the|one|just a|just the) )?(?:digits?|numbers?|numerals?)"
             r"|(?:just|only) (?:the |a )?(?:digits?|numbers?|answer)|(?:digits?|numbers?) only"
             r"|(?:ответь|ответ|напиши) (?:только |одн(?:ой|им) )?(?:числом|цифрой|цифрами)"
             r"|только (?:число|цифра|цифры|ответ)|(?:відповідай|відповідь) (?:лише )?(?:числом|цифрою|цифрами)"
             r"|(?:лише|тільки) (?:цифра|число|відповідь)|equal)[.!?]*$","",s)
    s=s.rstrip("?! .=").translate(str.maketrans("−×÷","-*/"))
    signs={"plus":"+","плюс":"+","minus":"-","минус":"-","мінус":"-","times":"*","multiplied by":"*","умножить на":"*","помножити на":"*","divided by":"/","разделить на":"/","поділити на":"/"}
    expr=re.sub(r"\b(?:"+"|".join(signs)+r")\b",lambda m:signs[m[0]],s)
    return expr if re.fullmatch(SKILLS["calculator"].argument,expr) else text

def deterministic(text,settings,save):
    p=re.sub(r"^астра[, ]+","",text.strip().rstrip("?!"),flags=re.I)
    if re.fullmatch("который час|сколько (?:сейчас )?времени|какое сегодня число|какая сегодня дата|what time is it|котра година",p,re.I):
        return "get_time",dt.datetime.now().astimezone().strftime("%d.%m.%Y · %H:%M %Z")
    p=arithmetic_text(p)
    m=re.fullmatch(r"(?:(?:сколько будет|вычисли|посчитай|порахуй|calculate)\s+)?([0-9(),.+*/%\s\-]{1,120})[=]?",p,re.I)
    if m and re.search(r"[+*/%\-]",m[1]) and not re.fullmatch(r"\d{4}-\d\d-\d\d",p):
        try:return "calculator",calculate(m[1].strip())
        except (ArithmeticError,ValueError,SyntaxError):return "calculator","Проверь выражение, делитель и размер чисел."
    m=re.fullmatch(r"напомни(?: мне)? через (\d{1,4}) (секунд\w*|минут\w*|час\w*) (.{1,140})",p,re.I)
    if m:
        seconds=int(m[1])*{"сек":1,"мин":60,"час":3600}[m[2].lower()[:3]]
        if SENSITIVE.search(m[3]) or INJECTION.search(m[3]):return "reminders","Не сохраняю секреты или опасные команды в напоминаниях."
        if not 1<=seconds<=2678400 or len(settings.get("alarms",[]))>=100:return "reminders","Выбери срок от секунды до 31 дня. Лимит — 100 напоминаний."
        when=int(time.time())+seconds+1
        previous=settings.get("alarms",[])
        settings["alarms"]=[*previous,dict(when=when,text=m[3])]
        try:save()
        except Exception:
            settings["alarms"]=previous
            raise
        return "reminders","Напомню в "+dt.datetime.fromtimestamp(when).strftime("%H:%M:%S %d.%m")+". Оставь Астру запущенной."
    return None

def due(settings,save):
    now=time.time()
    items=[x["text"] for x in settings.get("alarms",[]) if x["when"]<=now]
    if items:
        settings["alarms"]=[x for x in settings["alarms"] if x["when"]>now]
        save()
    return dict(items=items)
