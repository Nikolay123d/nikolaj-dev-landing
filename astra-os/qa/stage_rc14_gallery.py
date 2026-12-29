"""Preserve original real screenshot files; add RC14 evidence and display derivatives."""
import hashlib,json
from pathlib import Path
from PIL import Image,ImageOps
root=Path('astra-os')
p=root/'data/gallery.json';data=json.loads(p.read_text());new=[]
shots={'rc8-chat':'Чат','rc8-browser':'Браузер','rc8-persona':'Характер','rc8-memory':'Память','rc8-models':'Модели','public-api-ecb':'Публичный курс ЕЦБ','public-api-voyager':'Исследование NASA и Википедия','public-inventory-consent':'Каталог: согласие','public-inventory-games':'Каталог приложений и игр'}
for k,title in shots.items():
 name='rc14-'+k;path=root/(name+'.png');raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest()
 with Image.open(path) as orig:
  w,h=orig.size
  for suffix,width,quality in [('view',1120,84),('thumb',220,73)]:
   im=ImageOps.exif_transpose(orig).convert('RGB');im.thumbnail((width,width),Image.Resampling.LANCZOS);im.save(root/'previews'/(name+'-'+suffix+'.webp'),'WEBP',quality=quality,method=6)
 new.append(dict(id=name+'-png',title='Ubuntu RC14 · '+title,caption='Реальный снимок установленной Linux RC14. Синтетический профиль или контрольный публичный тест.',description='Подлинный снимок Linux RC14; не концепция.',summary='Реальный снимок Linux RC14.',category='screenshot',categoryLabel='Реальные снимки',platform='Ubuntu 24.04 X11',version='1.1.0 RC14',status='verified',statusLabel='Реальный снимок',image=name+'.png',src=name+'.png',preview='previews/'+name+'-view.webp',thumbnail='previews/'+name+'-thumb.webp',width=w,height=h,bytes=len(raw),sha256=sha,hash=sha,evidence=[dict(label='Нативный CI',url='https://github.com/Nikolay123d/nikolaj-dev-landing/actions/runs/52529035967'),dict(label='Официальный выпуск',url='https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14')]))
assert not any(x['id'].startswith('rc14-') for x in data['items'])
for x in data['items']:
 if x['id'].startswith('rc13-'):
  x.update(category='archive',categoryLabel='Архив',status='legacy',statusLabel='Реальный архивный снимок RC13')
data['items']=new+data['items'];p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
for name in ['features','faq']:
 p=root/'data'/(name+'.json');d=json.loads(p.read_text())
 for x in d['items']:
  for k in ['summary','description','answer','platform']:
   if isinstance(x.get(k),str):x[k]=x[k].replace('не функция публичной RC13','не функция публичной RC14').replace('Linux RC13 остаются','Linux RC14 остаются').replace('RC13 не включает экспериментальный адаптер','RC14 не включает экспериментальный адаптер')
  if x.get('id')=='installation':
   x['summary']=x['description']='Windows beta и установленный Linux RC14 остаются отдельными сборками.'
   x['platform']='Linux RC14 · Windows beta'
   x['details'][-1]='RC14 — текущая Linux RC. Windows 1.1.1 RC1 — отдельный неподписанный тестовый выпуск, некоммерческое тестирование; основная beta сохранена.'
   for key in ['source','evidence']:
    if x.get(key):x[key][0]={'label':'Linux Release','url':'https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14'}
 if name=='features':
  d['items'].insert(0,dict(id='rc14-command-mode',title='Команды без модели',category='product',categoryLabel='Приложение',summary='Режим разрешённых команд работает без загрузки модели или API-ключа.',description='Режим разрешённых команд работает без загрузки модели или API-ключа.',details=['Linux RC14: 14/14 нативных проверок режима команд, 7/7 модульных.','Составное открытие WebKit и поиск требуют подтверждения. Нативный контрольный сценарий не проверял произвольный Google или внешний Chrome/Opera.','Микрофон: отдельное согласие, проверка виртуального состояния, физическое устройство не проверено.'],platform='Ubuntu 24.04 · Linux RC14',status='verified',statusLabel='Проверено в стенде',evidence=[dict(label='Нативные проверки RC14',url='qa-commands-rc14.json')],source=[dict(label='Официальный RC14',url='https://github.com/Nikolay123d/astra-os/releases/tag/v1.1.0-linux-rc14')]))
 p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print('RC14 originals, gallery derivatives, and feature scope updated')
