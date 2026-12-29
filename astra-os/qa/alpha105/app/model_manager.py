"""Astra OS: explicit, verified download of local CPU models. No keys or cloud fallback."""
from pathlib import Path
import hashlib, json, os, shutil, tarfile, threading, tempfile, urllib.request, re

BASE=Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')/'astra-os'/'local-ai'
VERSION='b13792'
RUNTIME_URL='https://github.com/ggml-org/llama.cpp/releases/download/b13792/llama-b13792-bin-ubuntu-x64.tar.gz'
RUNTIME_HASH='7529fb6e7737c5cabea88703ca02d604482d3557c81c079ae6a5c9054fac32b5'
RUNTIME_SIZE=24874748
CATALOG={
'qwen3-1.7b':{'label':'Qwen3 1.7B · Q8_0 (локально)','file':'Qwen3-1.7B-Q8_0.gguf','url':'https://huggingface.co/Qwen/Qwen3-1.7B-GGUF/resolve/90862c4b9d2787eaed51d12237eafdfe7c5f6077/Qwen3-1.7B-Q8_0.gguf','sha256':'061b54daade076b5d3362dac252678d17da8c68f07560be70818cace6590cb1a','bytes':1834426016},
'qwen3-4b':{'label':'Qwen3 4B · Q4_K_M (локально)','file':'Qwen3-4B-Q4_K_M.gguf','url':'https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/bc640142c66e1fdd12af0bd68f40445458f3869b/Qwen3-4B-Q4_K_M.gguf','sha256':'7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5','bytes':2497280256}}
LOCK=threading.RLock(); STATE={'state':'idle','progress':0,'error':'','installing':None}; VERIFIED={}

def _base():
 BASE.mkdir(parents=True,exist_ok=True,mode=0o700)
 if BASE.is_symlink() or BASE.resolve()!=BASE.absolute():raise ValueError('Небезопасный путь локальных моделей.')
 if BASE.stat().st_uid!=os.getuid() or BASE.stat().st_mode&0o077:raise ValueError('Каталог моделей должен принадлежать пользователю, права 0700.')
 return BASE

def _file_ok(path,size,digest):
 try:
  if path.is_symlink() or not path.is_file():return False
  st=path.stat(); marker=(str(path),st.st_size,st.st_mtime_ns,st.st_ino,digest)
  if st.st_size!=size:return False
  with LOCK:
   if marker in VERIFIED:return True
  h=hashlib.sha256()
  with path.open('rb') as f:
   while d:=f.read(4*1024*1024):h.update(d)
  if h.hexdigest()!=digest:return False
  st2=path.stat()
  if (st2.st_size,st2.st_mtime_ns,st2.st_ino)!=(st.st_size,st.st_mtime_ns,st.st_ino):return False
  with LOCK: VERIFIED[marker]=True
  return True
 except OSError:return False

def _config():
 try:
  p=BASE/'selected.json'
  if p.is_symlink():return None
  data=json.loads(p.read_text('utf8'))
  return data.get('selected') if data.get('selected') in CATALOG else None
 except (OSError,ValueError,TypeError):return None

def _runtime():return BASE/'runtime'/('llama-'+VERSION)/'llama-server'
def _runtime_manifest():return BASE/'runtime-manifest.json'
def _quick_runtime():
 try:return _runtime().is_file() and not _runtime().is_symlink() and _runtime_manifest().is_file()
 except OSError:return False

def _quick_model(info):
 try:
  p=BASE/'models'/info['file'];return p.is_file() and not p.is_symlink() and p.stat().st_size==info['bytes']
 except OSError:return False

def models():return [dict(id=i,label=v['label'],installed=_quick_model(v),bytes=v['bytes']) for i,v in CATALOG.items()]
def describe():
 with LOCK: return dict(selected=_config(),available=models(),runtime_ready=_quick_runtime(),**STATE)
status=describe

def select(model_id):
 if model_id not in CATALOG:raise ValueError('Неизвестная модель.')
 if not _quick_model(CATALOG[model_id]) or not _quick_runtime():raise ValueError('Сначала скачайте модель и runtime.')
 _base(); tmp=BASE/'selected.json.tmp'; fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump({'selected':model_id},f)
 os.replace(tmp,BASE/'selected.json');return describe()

def ready():
 m=_config(); return bool(m in CATALOG and _quick_runtime() and _quick_model(CATALOG[m]))

def resolve():
 """Verify all bundled runtime files and exact GGUF contents before launch."""
 _base(); mid=_config()
 if mid not in CATALOG:raise ValueError('Выберите локальную модель.')
 m=CATALOG[mid]; p=BASE/'models'/m['file']
 if not _file_ok(p,m['bytes'],m['sha256']):raise ValueError('Модель повреждена или не совпадает с SHA-256. Скачайте повторно.')
 archive=BASE/'runtime.tar.gz'
 if not _file_ok(archive,RUNTIME_SIZE,RUNTIME_HASH):raise ValueError('Runtime не совпадает с SHA-256. Скачайте повторно.')
 # The manifest is sourced from the verified original archive, never from mutable metadata alone.
 with tarfile.open(archive,'r:gz') as tar:
  for member in tar.getmembers():
   dest=BASE/'runtime'/member.name
   if member.isfile():
    f=tar.extractfile(member); h=hashlib.sha256();
    with f:
     while d:=f.read(1024*1024):h.update(d)
    if not _file_ok(dest,member.size,h.hexdigest()):raise ValueError('Повреждён файл runtime.')
   elif member.issym():
    if not dest.is_symlink() or os.readlink(dest)!=member.linkname:raise ValueError('Повреждена ссылка runtime.')
 exe=_runtime()
 if not exe.is_file() or exe.is_symlink() or not os.access(exe,os.X_OK):raise ValueError('Runtime не готов.')
 return exe,p,mid,m['label']

class HttpsRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if not newurl.startswith('https://'):raise ValueError('Небезопасное перенаправление.')
  return super().redirect_request(req,fp,code,msg,headers,newurl)

def _progress(done,total):
 with LOCK:STATE['progress']=min(99,round(done*100/max(1,total)))

def _download(url,dest,size,sha,offset,total):
 if _file_ok(dest,size,sha):_progress(offset+size,total);return
 if shutil.disk_usage(dest.parent).free < size+100*1024*1024:raise ValueError('Недостаточно места для скачивания.')
 h=hashlib.sha256();n=0; fd,tmp=tempfile.mkstemp(prefix='.download-',dir=dest.parent)
 try:
  opener=urllib.request.build_opener(HttpsRedirect())
  with os.fdopen(fd,'wb') as f,opener.open(urllib.request.Request(url,headers={'User-Agent':'Astra-OS-local-model'}),timeout=45) as r:
   if not r.url.startswith('https://'):raise ValueError('Загрузка должна идти по HTTPS.')
   while d:=r.read(4*1024*1024):
    n+=len(d)
    if n>size:raise ValueError('Неверный размер файла.')
    f.write(d);h.update(d);_progress(offset+n,total)
   f.flush();os.fsync(f.fileno())
  if n!=size or h.hexdigest()!=sha:raise ValueError('Размер или SHA-256 скачанного файла не совпал.')
  os.replace(tmp,dest)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def _extract(archive):
 staging=Path(tempfile.mkdtemp(prefix='.runtime-',dir=BASE))
 try:
  with tarfile.open(archive,'r:gz') as tar:
   for m in tar.getmembers():
    path=Path(m.name)
    if path.is_absolute() or '..' in path.parts or path.parts[0]!='llama-'+VERSION:raise ValueError('Недопустимый путь runtime.')
    if not (m.isfile() or m.isdir() or m.issym()):raise ValueError('Недопустимый тип файла runtime.')
    if m.issym() and (Path(m.linkname).is_absolute() or '..' in Path(m.linkname).parts or '/' in m.linkname):raise ValueError('Недопустимая ссылка runtime.')
   # Verified official archive; no owner/group restoration and no privileged mode.
   tar.extractall(staging,filter='data')
  current=BASE/'runtime'; old=BASE/'runtime-old'
  if old.exists():shutil.rmtree(old)
  if current.exists():os.replace(current,old)
  try:os.replace(staging,current)
  except Exception:
   if old.exists():os.replace(old,current)
   raise
  if old.exists():shutil.rmtree(old)
  _runtime_manifest().write_text(VERSION+'\n',encoding='ascii')
 finally:
  if staging.exists():shutil.rmtree(staging)

def _install_sync(mid):
 m=CATALOG[mid];_base();folder=BASE/'models';folder.mkdir(mode=0o700,exist_ok=True)
 if folder.is_symlink():raise ValueError('Недопустимый каталог моделей.')
 try:
  _download(RUNTIME_URL,BASE/'runtime.tar.gz',RUNTIME_SIZE,RUNTIME_HASH,0,RUNTIME_SIZE+m['bytes'])
  _extract(BASE/'runtime.tar.gz')
  _download(m['url'],folder/m['file'],m['bytes'],m['sha256'],RUNTIME_SIZE,RUNTIME_SIZE+m['bytes'])
  select(mid)
  with LOCK:STATE.update(state='ready',progress=100,error='',installing=None)
 except Exception:
  raise

def _work(mid):
 try:_install_sync(mid)
 except Exception as e:
  msg=str(e) if isinstance(e,ValueError) else 'Не удалось скачать или установить файлы. Проверьте сеть и свободное место.'
  with LOCK:STATE.update(state='error',error=msg,installing=None)

def install(model_id):
 if model_id not in CATALOG:raise ValueError('Неизвестная модель.')
 with LOCK:
  if STATE['state']=='downloading':return describe()
  STATE.update(state='downloading',progress=0,error='',installing=model_id)
  threading.Thread(target=_work,args=(model_id,),daemon=True).start()
 return describe()
