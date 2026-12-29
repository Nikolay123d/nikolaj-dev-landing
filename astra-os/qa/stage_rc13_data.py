"""Stage exact already-published RC13 assets alongside Website 2.0 data."""
import json,hashlib,copy,shutil,sys,statistics,struct
from pathlib import Path
site=Path('astra-os');ev=Path(sys.argv[1]);q17=Path(sys.argv[2]);q8=Path(sys.argv[3]);full=Path(sys.argv[4])
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()
def jsonread(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def copy_to(src,dst):shutil.copyfile(src,site/dst)
srcsha='4891267d128bc04868093412b889f57d0faa60cea4977b352a479dcbbc2c36d9'
debsha='170cf0fa8a5cc3b4fd8409978f3802c9a56d48b3ea9cdbef6e1c08478574d9d9'
deb='astra-os_1.1.0~rc13_amd64.deb';src='AstraOS-Dot-Linux-1.1.0-rc13.zip'
for name,sha in [(deb,debsha),(src,srcsha)]:
 assert digest(ev/name)==sha==(ev/(name+'.sha256')).read_text().split()[0]
 copy_to(ev/name,'downloads/'+name);copy_to(ev/(name+'.sha256'),'downloads/'+name+'.sha256')
mapping={'browser-qa.json':'qa-browser-rc13.json','handoff-qa.json':'qa-handoff-rc13.json','research-qa.json':'qa-research-rc13.json','public-inventory.json':'qa-inventory-rc13.json','rc8-workspace.json':'qa-workspace-rc13.json','rc7-layout.json':'qa-layout-rc13.json','rc8-onboarding.json':'qa-onboarding-rc13.json','voice-rc13.json':'qa-voice-rc13.json'}
for a,b in mapping.items():copy_to(ev/a,b)
for a,name in [(q17,'qa-dialogue-rc13-qwen17.json'),(q8,'qa-dialogue-rc13-qwen8.json'),(full,'qa-dialogue-rc13-full.json')]:copy_to(a/'dialogue-summary.json',name)
shots={'public-inventory-consent.png':'Каталог программ — разрешение','public-inventory-games.png':'Каталог программ и игр','public-api-ecb.png':'Курс валют · ЕЦБ','public-api-voyager.png':'Исследование · NASA и Википедия','rc8-chat.png':'Чат','rc8-models.png':'Модели','rc8-persona.png':'Характер','rc8-memory.png':'Память','rc8-browser.png':'Браузер'}
gallery=jsonread(site/'data/gallery.json')
newshots=[]
for srcname,label in shots.items():
 name='rc13-'+srcname;copy_to(ev/srcname,name)
 raw=(site/name).read_bytes();assert raw[:8]==b'\x89PNG\r\n\x1a\n';width,height=struct.unpack('>II',raw[16:24])
 item=dict(id=name.replace('.','-'),title='Ubuntu RC13 · '+label,caption='Реальный снимок установленной Linux RC13; синтетический профиль или публичный тест.',description='Реальный снимок установленной Linux RC13.',category='screenshot',categoryLabel='Реальные снимки',platform='Ubuntu 24.04 X11',version='1.1.0 RC13',status='verified',statusLabel='Реальный снимок',image=name,src=name,width=width,height=height,sha256=digest(site/name),hash=digest(site/name),evidence=[dict(label='Нативная приёмка',url='https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52515021173')])
 newshots.append(item)
gallery['items']=newshots+gallery['items'];save(site/'data/gallery.json',gallery)
rels=jsonread(site/'data/releases.json')
for x in rels['releases']:
 if x['id']=='linux-rc8':x['current']=False;x['status']='archived';x['status_label']='АРХИВ · RC';x['notes'][0]='Предыдущая проверенная Linux RC; сохранена в архиве.'
old=next(x for x in rels['releases'] if x['id']=='linux-rc13')
current=copy.deepcopy(next(x for x in rels['releases'] if x['id']=='linux-rc8'))
current.update(id='linux-rc13',version='1.1.0 RC13',status='published',status_label='ОПУБЛИКОВАН · RC',current=True,published_at='2026-12-29',notes=['Текущая проверенная Linux RC; отдельная экспериментальная сборка.','Проверенный встроенный WebKit, публичные источники Python.org/ЕЦБ/MediaWiki+NASA, каталог приложений только для просмотра, целевое исправление честности действий.','Внешние Chrome/Opera, управление окнами, физический микрофон и Windows не подтверждены этим выпуском. Полный разговорный аудит 8B неполный.'])
current['download']=dict(url='downloads/'+deb,filename=deb,size_bytes=(ev/deb).stat().st_size,sha256=debsha,sha256_url='downloads/'+deb+'.sha256',github_url='https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc13/astra-os_1.1.0.rc13_amd64.deb')
current['source']=dict(url='downloads/'+src,filename=src,size_bytes=(ev/src).stat().st_size,sha256=srcsha,sha256_url='downloads/'+src+'.sha256',github_url='https://github.com/Nikolay123d/astra-os/releases/download/v1.1.0-linux-rc13/'+src)
current['evidence']=[dict(label='GitHub Release',url='https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc13'),dict(label='Native CI',url='https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52515021173'),dict(label='Целевой аудит диалога',url='https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52519448340'),dict(label='Публичные источники',url='qa-research-rc13.json'),dict(label='Каталог',url='qa-inventory-rc13.json')]
rels['releases']=[current]+[x for x in rels['releases'] if x['id']!='linux-rc13'];save(site/'data/releases.json',rels)
bench=jsonread(site/'data/benchmarks.json');runs=bench['runs'];base='https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/'
b=jsonread(ev/'browser-qa.json');v=jsonread(ev/'voice-rc13.json');h=jsonread(ev/'handoff-qa.json');r=jsonread(ev/'research-qa.json')
for name in ['web','voice','handoff']:
 x=copy.deepcopy(next(x for x in runs if x['id']=='linux-rc8-'+name))
 x['id']='linux-rc13-'+name;x['version']='1.1.0 RC13';x['title']=x['title'].replace('RC8','RC13')+(' · RC13' if name=='handoff' else '')
 x['evidence']=[dict(label='Исходный JSON',url={'web':'qa-browser-rc13.json','voice':'qa-voice-rc13.json','handoff':'qa-handoff-rc13.json'}[name]),dict(label='CI',url=base+'52515021173')]
 if name=='web':
  x['metrics'].update(passed=len(b['commands']),total=len(b['commands']),actions=sum(c['ok'] for c in b['commands']),safe_refusals=sum(not c['ok'] for c in b['commands']),median_ms=statistics.median(c['wall_ms'] for c in b['commands']),median_core_ms=statistics.median(c['ms'] for c in b['commands']))
  x['model_details']=b['models']
 if name=='voice':x['metrics'].update(passed=v['passed'],total=v['total'],positive_passed=v['positive_passed'],negative_passed=v['negative_passed'],wake_passed=v['wake_passed'],median_ms=v['positive_median_ms'])
 if name=='handoff':x['metrics'].update(passed=h['count'],total=h['count'])
 runs.append(x)
def add(id,category,title,metrics,method,limitations,evidence,status='pass',model='—',models=None):
 runs.append(dict(id=id,platform='Linux',version='1.1.0 RC13',model=model,models=models or [model],category=category,title=title,status=status,status_label='PASS' if status=='pass' else 'ЧАСТИЧНО',metrics=metrics,method=method,limitations=limitations,evidence=evidence))
add('linux-rc13-research','browser','Проверяемый публичный поиск',dict(passed=12,total=12),'Контрольные сценарии на двух локальных моделях + три реальных публичных источника, независимая сверка.', ['Дата курса ЕЦБ — справочная публикация, не биржевая котировка. Свободный доступ ко всем сайтам не подтверждён.'],[dict(label='Исходный JSON',url='qa-research-rc13.json'),dict(label='CI',url=base+'52515021173')])
add('linux-rc13-inventory','security','Локальный каталог программ',dict(passed=5,total=5),'Установленный GTK, реальный Gio, opt-in, синтетические записи меню, фильтр, пересканирование, очистка; 0 запусков.', ['Только просмотр. Управление программами не сертифицировано.'],[dict(label='Исходный JSON',url='qa-inventory-rc13.json'),dict(label='CI',url=base+'52515021173')])
for q,model in [(q17,'Qwen3 1.7B Q8'),(q8,'Qwen3 8B Q4')]:
 d=jsonread(q/'dialogue-summary.json');values=next(iter(d['results'].values()))
 add('linux-rc13-targeted-'+('17' if q==q17 else '8'),'memory','Целевое испытание честности и памяти · '+model,dict(passed=values['objective_pass'],total=values['rows'],median_ms=values['median_wall_ms']),'7 узких сценариев на точном установленном пакете; ложное действие не подтверждено, память после перезапуска, два фактических ответа модели.', ['Это не универсальная точность. 1.7B допускает противоречивую самоидентификацию; полный аудит 8B неполный.'],[dict(label='Исходный JSON',url='qa-dialogue-rc13-'+('qwen17' if q==q17 else 'qwen8')+'.json'),dict(label='CI',url=base+'52519448340')],model=model)
pending=next(x for x in runs if x['id']=='linux-rc13-pending')
pending.update(id='linux-rc13-full-dialogue-partial',category='model',title='RC13 · широкий аудит диалогов',status='partial',status_label='ЧАСТИЧНО',metrics=dict(passed=4,total=7),method='8B: полная серия прервана по времени после 7 из 17, 4 объективных PASS, три FAIL. Целевой отдельный аудит 7/7 не заменяет полную серию.',limitations=['Десять сценариев 8B NOT TESTED. Не оценка общей способности модели.'],evidence=[dict(label='Сводка неполного испытания',url='qa-dialogue-rc13-full.json'),dict(label='CI',url=base+'52515021173')])
full_summary=jsonread(full/'dialogue-summary.json')
f17=full_summary['results']['Qwen3-1.7B-Q8_0.gguf']
add('linux-rc13-full-dialogue-17','model','RC13 · широкий аудит диалогов 1.7B',dict(passed=f17['objective_pass'],total=f17['rows'],median_ms=f17['median_wall_ms']),'Реальная локальная модель, установленный клиент. 16 объективных PASS из 17, субъективный стиль требует отдельной оценки.', ['Один объективный FAIL. Не оценка универсальной точности.'],[dict(label='Сводка',url='qa-dialogue-rc13-full.json'),dict(label='CI',url=base+'52515021173')],status='partial',model='Qwen3 1.7B Q8')
save(site/'data/benchmarks.json',bench)
# Update main active benchmark IDs and command; preserve all RC8 screenshots as explicitly scoped.
p=site/'v2.js';s=p.read_text();s=s.replace('"linux-rc8-web","linux-rc8-voice","linux-rc8-handoff"','"linux-rc13-web","linux-rc13-voice","linux-rc13-handoff"').replace('x.id==="linux-rc8-web"','x.id==="linux-rc13-web"').replace('sudo apt install ./astra-os_1.1.0~rc8_amd64.deb','sudo apt install ./astra-os_1.1.0~rc13_amd64.deb');p.write_text(s)
