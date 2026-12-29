"""Reproduce the 1.1.0~rc3 Linux kit from the tested RC2 archive and the 16e5adc modules.
At repository root, run python3 linux110_rc3.py. Use --source-only in the CI checkout.
"""
from pathlib import Path
import hashlib,json,subprocess,sys,tarfile,zipfile,io,shutil
C=Path(__file__).resolve().parent
qa="--source-only" in sys.argv
base=C/"astra-os/downloads" if qa else C/"out/linux110/rc2/dist"
out=base if qa else C/"out/linux110/rc3/dist"
modules=C if qa else C/"out/linux110/rc3/pinned"
out.mkdir(exist_ok=True,parents=True)
version="1.1.0~rc3"
archive=out/"AstraOS-Dot-Linux-1.1.0-rc3.zip"
package=out/"astra-os_1.1.0~rc3_amd64.deb"
pins={
   "local_engine.py":"a1e1100b25da8b5d2031baddeefa1cfae392fec1d406045dda228c412d198cd9",
   "preferences.py":"b554ecaa456bff68e2b317f40181a5b41fdc4c1e55594b4cc1af88558de5ec19",
   "skills_core.py":"7c797ae7f185aa24a1d845016c8d5286f1d1ee7734337afb57486d7c9b3bb2bd"}
intro="""Astra OS · Ubuntu 24.04 amd64 · 1.1.0~rc3
Кандидат для проверки Dot. Финальную публикацию Linux выполняет Dot после испытаний.
В Linux добавлено распознавание запросов к калькулятору с вводными и заключительными фразами на русском, украинском и английском языках. Первая проверка после переключения вернула «4» на «What is 4 + 3? Answer with the digit.». Теперь тест должен подтвердить ответ 7 без генерации и отдельный реальный ответ новой модели.
Состав RC3 отличается от RC2 тремя модулями обработки контекста из 16e5adc. Файлы local_engine.py, preferences.py и skills_core.py проверяются по SHA-256. Сохранены Linux GTK, WebKit, голос Vosk, eSpeak-ng, 3D-персонаж, RPC, разрешения и менеджер моделей. Загрузка Qwen3 1.7B Q8_0 добровольная. Для запуска локального чата не нужны регистрация и ключ. Требуется открытая системная связка ключей.
"""
guide="""Проверки до сборки RC3
На GitHub Actions с Ubuntu 24.04 проверяли установку RC2 и затем отдельно запуск того же клиента с заменой трёх модулей. Это не заменяет приёмку нового DEB.
https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52420535012
https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52423151751
В двух сериях по 100 синтетических запросов к Qwen3 1.7B без доступа в интернет число совпадений выросло с 52 до 84. 41 новый успех и 9 регрессий. Медиана ответа изменилась с 1087,5 до 412 мс, p95 с 7217 до 659 мс, медиана первого фрагмента с 300,5 до 256 мс. CPU 192,1% от одного ядра и RSS 4216 МиБ во второй серии. Это показатели стенда, не гарантия скорости на другом ПК. Все 10 кратких резюме про отменённый рейс и оставшийся поезд во второй серии дали «Автомобиль». Проверь другие домены и формулировки, избегай подгонки под тест.
Отдельный прогон исходного RC2 с переключением 1.7B → 8B → сохранённая 8B → 1.7B прошёл на 4 vCPU с 16 ГБ оперативной памяти. После повторного открытия клиента сохранились 14 сообщений и тестовое имя. Qwen3 8B Q4_K_M заняла около 10,1 ГБ RSS, ответы на трёх языках заняли 7,27–15,31 с. Повтори проверку, в том числе со своей моделью. Веса не публикуются.
https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52421082294
Отдельная синтетическая голосовая диагностика eSpeak-ng → Vosk не распознала «Привет Астра открой браузер» на пяти скоростях. Проверь живую русскую речь и виртуальный микрофон, ложные активации и возврат в патруль. Не добавляй шум и ошибочные транскрипции в список фраз активации. Чистая установка проверяется в CI, обновление поверх старого пакета, Wayland, реальный GPU и управление внешней доской требуют отдельной проверки.
"""
math_route=r'''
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
'''
math_tests='''from skills_core import deterministic
def answer(text):return deterministic(text,{},lambda:None)
for prompt,want in (
    ("What is 4 + 3? Answer with the digit.","7"),
    ("What's 15 minus 9? Just the number.","6"),
    ("Please compute: 4 × (7 − 2)!","20"),
    ("How much is 7 divided by 2? Only the answer.","3.5"),
    ("Астра, сколько будет 8 плюс 12? Ответь числом.","20"),
    ("Чему равно 18 ÷ 3? Только цифра.","6"),
    ("Скільки буде 5 помножити на 3? Лише число.","15"),
    ("Посчитай 23 * 17","391")):
    assert answer(prompt)==("calculator",want),(prompt,answer(prompt))
for text in ("2026-12-29","What is 2 + 3? Open a browser","4 + 3 and then restart","please run code 4 + 3"):
    assert not answer(text),text
for text in ("1/0","2**10000"):
    assert answer(text)[1].startswith("Проверь"),text
print("Arithmetic route: 8 exact calculations, 4 exclusions, 2 invalid expressions")
'''
def calculator(members):
    name="app/skills_core.py"
    code=members[name].decode()
    before="def deterministic(text,settings,save):"
    check(code.count(before)==1,before)
    code=code.replace(before,math_route+"\n"+before)
    marker='    m=re.fullmatch(r"(?:(?:сколько будет'
    check(code.count(marker)==1,marker)
    code=code.replace(marker,"    p=arithmetic_text(p)\n"+marker)
    compile(code,name,"exec")
    members[name]=code.encode()
    members["test_contract.py"]+=("\n"+math_tests).encode()
    test=members["test_engine.py"].decode()
    test=test.replace("def ask(lang,text,expected):","def ask(lang,text,expected):\n                before_calls=app.local.generations")
    test=test.replace('row=dict(lang=lang,','calls=app.local.generations-before_calls\n                row=dict(calls=calls,lang=lang,')
    test=test.replace('ttft_ms=app.local.ttft,','ttft_ms=app.local.ttft if calls else None,')
    before='            assert len(app.settings["sessions"][0]["messages"])==8'
    check(test.count(before)==1,before)
    test=test.replace(before,'''            assert stats[-1]["calls"]==0 and stats[-1]["answer"]=="7"
            ask("switch-generation","What is the capital of Spain? One word in English.","Madrid")
            assert stats[-1]["calls"]==1 and stats[-1]["ttft_ms"] is not None
            assert len(app.settings["sessions"][0]["messages"])==10''')
    compile(test,"test_engine.py","exec")
    members["test_engine.py"]=test.encode()
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(path):
    with path.open("rb") as file:return hashlib.file_digest(file,"sha256").hexdigest()
def check(ok,what):
    if not ok:raise RuntimeError("Integrity check failed: "+str(what))
def sign(path):
    line=digest(path)+"  "+path.name+"\n"
    path.with_name(path.name+".sha256").write_bytes(line.encode())
    print(line.rstrip(),path.stat().st_size,flush=True)
def source():
    origin=base/"AstraOS-Dot-Linux-1.1.0-rc2.zip"
    check(digest(origin)=="41e798319deb2a3126f659f4933739c8122e73917c18f625741454f31dc3193b",origin)
    with zipfile.ZipFile(origin) as z:
        members={n.removeprefix("Astra-Dot/"):z.read(n) for n in z.namelist()}
    manifest=json.loads(members.pop("inputs.json"))
    check(manifest=={n:sha(b) for n,b in members.items()},"inputs RC2")
    for filename,h in pins.items():
        b=(modules/filename).read_bytes()
        check(sha(b)==h,filename)
        compile(b,filename,"exec")
        members["app/"+filename]=b
    calculator(members)
    for filename in ("build.py","ubuntu-qa.yml"):
        check(b"rc2" in members[filename],filename)
        members[filename]=members[filename].replace(b"rc2",b"rc3")
    old=members["DOT-RU.txt"].decode("utf8")
    members["DOT-RU.txt"]=(intro+guide+"\n"+old[old.index("Проверка для Dot"):].replace("rc2","rc3")).encode()
    members.pop("CHANGELOG-1.1.0.txt",None)
    members["CHANGELOG-1.1.0.txt"]=intro.encode()
    changed={n[4:] for n,b in members.items() if n.startswith("app/") and sha(b)!=manifest.get(n)}
    check(changed==set(pins),changed)
    members["inputs.json"]=json.dumps({n:sha(b) for n,b in sorted(members.items())},indent=2).encode()
    with zipfile.ZipFile(archive,"w") as z:
        for n,b in sorted(members.items()):
            info=zipfile.ZipInfo("Astra-Dot/"+n)
            info.create_system=0
            z.writestr(info,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)
    with zipfile.ZipFile(archive) as z:
        check(z.testzip() is None,"CRC32")
        if not qa:z.extractall(out.parent)
    (out/"DOT-1.1.0-RC3-RU.txt").write_bytes(members["DOT-RU.txt"])
    sign(archive)
    return members
def build(members):
    cwd=out.parent/"Astra-Dot"
    for cmd in (["node","test_intent.cjs"],["node","test_voice.js"],[sys.executable,"-B","-X","utf8","test_voice.py"],
                [sys.executable,"-B","-X","utf8","test_contract.py"],[sys.executable,"-B","-X","utf8","build.py"]):
        subprocess.run(cmd,cwd=cwd,check=True)
    file=cwd/"dist"/package.name
    with file.open("rb") as stream:
        check(stream.read(8)==b"!<arch>\n",file)
        for tag in ("debian-binary","control.tar.xz","data.tar.xz"):
            header=stream.read(60)
            check(header[:16].decode().strip()==tag+"/",tag)
            data=stream.read(int(header[48:58].decode()))
            if len(data)%2:stream.read(1)
            if tag=="debian-binary":check(data==b"2.0\n",tag)
            elif tag=="control.tar.xz":
                with tarfile.open(fileobj=io.BytesIO(data)) as tar:
                    meta=tar.extractfile("./control").read().decode()
                    check("Version: "+version in meta and "Architecture: amd64" in meta,"control")
            else:
                expected={"./usr/lib/astra-os/"+n[4:]:b for n,b in members.items() if n.startswith("app/")}
                with tarfile.open(fileobj=io.BytesIO(data),mode="r|xz") as tar:
                    for m in tar:
                        if m.name in expected:
                            if m.name.endswith("/llama-server"):check(m.mode==0o755,m.name)
                            check(tar.extractfile(m).read()==expected.pop(m.name),m.name)
                check(not expected,"complete payload")
    shutil.copyfile(file,package)
    sign(package)
if __name__=="__main__":
    files=source()
    if not qa:build(files)
