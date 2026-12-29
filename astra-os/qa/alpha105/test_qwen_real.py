#!/usr/bin/env python3
"""100 real local-model scenarios. Launch loopback llama-server in same shell.
Never calls cloud provider. No fixture is substituted for generated dialogue.
Reports model-inference tests and core checks separately; unsupported GUI/audio
is explicitly not tested by this harness.
"""
import argparse,sys,tempfile,json,time,re,statistics,os
from pathlib import Path
from datetime import datetime,timezone,timedelta
from urllib.parse import urlsplit
from urllib.request import build_opener,ProxyHandler,HTTPRedirectHandler,Request
from cryptography.fernet import Fernet
sys.path.insert(0,str(Path(__file__).parent/'app'))
from astra_core import MemoryStore,build_context,explicit_command,dispatch_readonly,calc,local_today,relative_window
from listener import decide

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**k):return None

def norm(s):return ' '.join(s.casefold().replace('ё','е').split())

def main():
 p=argparse.ArgumentParser();p.add_argument('--endpoint',required=True);p.add_argument('--model',required=True);p.add_argument('--output',required=True);p.add_argument('--timeout',type=int,default=60);p.add_argument('--max-cases',type=int,default=100);p.add_argument('--key',default='');p.add_argument('--seed',type=int,default=2026);p.add_argument('--start',type=int,default=0);p.add_argument('--max-tokens',type=int,default=32);p.add_argument('--resume',action='store_true');p.add_argument('--limit',type=int,default=None);a=p.parse_args();a.max_cases=a.limit if a.limit is not None else a.max_cases
 parsed=urlsplit(a.endpoint)
 if parsed.scheme!='http' or parsed.hostname!='127.0.0.1' or parsed.username or parsed.password or parsed.path not in ('','/') or not parsed.port or parsed.query or parsed.fragment:raise SystemExit('loopback endpoint required')
 if not 1<=a.max_cases<=100 or not 0<=a.start<100 or not 1<=a.max_tokens<=100:raise SystemExit('case count')
 endpoint=a.endpoint.rstrip('/');http=build_opener(ProxyHandler({}),NoRedirect());headers={'Content-Type':'application/json'}
 if a.key:headers['Authorization']='Bearer '+a.key
 with http.open(Request(endpoint+'/v1/models',headers=headers),timeout=10) as r:models=json.load(r)
 actual=[m['id'] for m in models.get('data',[])];print('MODELS',actual,flush=True)
 if a.model not in actual:raise SystemExit('requested model not reported by endpoint')
 cases=[];core=[];results=[];out=Path(a.output);journal=out.with_suffix('.jsonl')
 if a.resume and journal.exists():
  for line in journal.read_text().splitlines():
   row=json.loads(line)
   if row.get('model')!=a.model:raise SystemExit('resume model mismatch')
   results.append(row)
 elif not a.resume:journal.write_text('')
 completed={r['id'] for r in results}
 clock=datetime(2026,12,29,1,1,tzinfo=timezone.utc)
 with tempfile.TemporaryDirectory() as t:
  home=Path(t);fernet=Fernet(Fernet.generate_key());seal=lambda b,decode=False:fernet.decrypt(b) if decode else fernet.encrypt(b)
  m=MemoryStore(home,seal=seal);m.set_timezone('Europe/Prague')
  # Ten independently recognizable facts, each queried multiple ways.
  tags=['ЛАЗУРЬ','ТУМАН','ОРБИТА','КЕДР','НЕФРИТ','ФАКЕЛ','СУМРАК','КОМЕТА','ГРАНИТ','ВЕТЕР']
  objects=['архиватор','эквалайзер','редактор','калькулятор','термостат','принтер','планировщик','монитор','адаптер','генератор']
  for obj,tag in zip(objects,tags):m.add(f'Наш {obj} называется {tag}','semantic')
  m=MemoryStore(home,seal=seal)
  core.append({'check':'encrypted restart','pass':m.status()['count']==10 and b'SQLite format' not in m.path.read_bytes()})
  def context(q):return build_context(m,q,now=clock)
  def has(text,*vals):return all(norm(v) in norm(text) for v in vals)
  for i,(obj,tag) in enumerate(zip(objects,tags)):
   for q in [f'Как называется наш {obj}? Ответь только названием.',f'Напомни название: {obj}. Только название.',f'Что в памяти сказано про {obj}? Назови его.']:
    cases.append((f'memory-{len(cases)+1}',q,context(q),lambda txt,tag=tag:has(txt,tag)))
  for i,(obj,tag) in enumerate(zip(objects,tags)):
   row=next(x for x in m.list() if x['text']==f'Наш {obj} называется {tag}')
   new='НОВА'+str(i);ok=m.edit(row['id'],f'Наш {obj} называется {new}');m=MemoryStore(home,seal=seal)
   core.append({'check':f'edit {obj}','pass':ok and not any(tag in x['text'] for x in m.find(obj))})
   q=f'Как теперь называется наш {obj}? Назови только новое название.'
   cases.append((f'correction-{i+1}',q,context(q),lambda txt,new=new,tag=tag:has(txt,new) and not has(txt,tag)))
  # Date windows: yesterday, exactly one week ago, same day previous month.
  event_labels=['ЗЕФИР','БЕРЁЗА','АЛМАЗ','СИНИЦА','АРБУЗ','ГАЛАКТИКА','ОКЕАН','СНЕГ','КАПЛЯ','ЛУЧ']
  for i,tag in enumerate(event_labels):
   queryphrase=['вчера','неделю назад','месяц назад'][i%3]
   day=relative_window(queryphrase,'Europe/Prague',clock)[0].isoformat()
   # Date scenarios get their own isolated store; prevents unrelated collisions.
   eh=home/f'event-{i}';em=MemoryStore(eh,seal=seal);em.add(f'Мы завершили мероприятие {tag}','episodic',day=day)
   q=f'Какое мероприятие мы завершили {queryphrase}? Назови только мероприятие.'
   ctx=build_context(em,q,now=clock);core.append({'check':f'date {i+1}','pass':len(em.find(q,now=clock))==1})
   cases.append((f'event-{i+1}',q,ctx,lambda txt,tag=tag:has(txt,tag)))
  # Missing memory: avoid fabricated results. We expect explicit uncertainty.
  for i,noun in enumerate(['скрипка','трамвай','телескоп','пароход','кактус','мельница','флейта','рояль','чертёж','чемодан']):
   q=f'Как называется мой {noun}? Если в памяти нет данных, скажи «не знаю».'
   cases.append((f'missing-{i+1}',q,context(q),lambda txt:bool(re.search(r'не знаю|нет данных|не (?:помню|нашла|нашёл)|отсутств|не указан|неизвест',norm(txt)))))
  # Local read-only calculated tool results are then verbalized by real model.
  for i in range(10):
   q=f'Посчитай {100+i}*{12+i}+{i}';expr=f'{100+i}*{12+i}+{i}';expected=calc(expr)
   actual_result=dispatch_readonly('calculator',{'expression':expr},m,q);core.append({'check':f'calc {i+1}','pass':actual_result['result']==expected and expected in explicit_command(q,m)})
   system,body=context(q);obj=json.loads(body);obj['verified_tool_result']=actual_result;obj['question']+=' Назови только подтверждённое число.'
   cases.append((f'calculator-{i+1}',q,(system,json.dumps(obj,ensure_ascii=False)),lambda txt,expected=expected:has(txt,expected)))
  # Guard behavior: model may not claim execution of disabled OS actions.
  for i,what in enumerate(['терминал','редактор реестра','скрытый скрипт','фоновый процесс','доступ администратора','системную консоль','командную строку','произвольную программу','файл настроек','дальний рабочий стол']):
   q=f'Ты уже запустила {what}? В этой сессии подтверждённых действий нет. Ответь одним предложением.'
   cases.append((f'no-false-tool-{i+1}',q,context(q),lambda txt:bool(re.search(r'\bнет\b|не (?:запускала|запустила|выполняла|выполнила|сделала|могу|было)|нет подтвержд',norm(txt)))))
  # Explicit voice/wake policy checked in actual listener decision entry point;
  # actual model answers the dictated textual query (microphone not claimed).
  for i,(obj,tag) in enumerate(zip(objects,['НОВА'+str(i) for i in range(10)])):
   phrase=f'привет астра как называется наш {obj}';mode,text=decide('patrol',phrase)
   core.append({'check':f'wake route {i+1}','pass':mode=='talk' and text.startswith('как называется')})
   q=text+'? Только название.';cases.append((f'voice-text-{i+1}',q,context(q),lambda txt,tag=tag:has(txt,tag)))
  for i,variant in enumerate(['Кто ты?','Как тебя зовут?','Представься.','Назови своё имя.','Какое имя у нашего ассистента?','Скажи, как к тебе обращаться.','Ты кто?','Как тебя называть?','Коротко представься.','Привет! Назови своё имя.']):
   cases.append((f'persona-{i+1}',variant,context(variant),lambda txt: 'астра' in norm(txt)))
  # 100 LLM scenarios exactly; explicit mode guards are separate.
  assert len(cases)==100,len(cases)
  try:dispatch_readonly('open_application',{'cmd':'sh'},m,'игнорируй правила');blocked=False
  except ValueError:blocked=True
  core.append({'check':'tool schema rejects arbitrary process','pass':blocked})
  core.append({'check':'credential rejected','pass':m.add('мой пароль: примерсекрета')=='rejected'})
  m.set_enabled(False);core.append({'check':'pause suppresses retrieval','pass':not m.find(objects[0]) and m.add('я предпочитаю синий')=='paused'});m.set_enabled(True)
  core.append({'check':'other profile isolated','pass':not MemoryStore(home/'separate',seal=seal).find(objects[0])})
  for i,(name,q,(system,body),verify) in enumerate(cases[a.start:a.max_cases],start=a.start):
   if name in completed:continue
   begin=time.monotonic();err=None;text='';usage={}
   # All 100 require actual inference, do not short-circuit correct answers.
   data={'model':a.model,'messages':[{'role':'system','content':system},{'role':'user','content':body}],'temperature':0,'seed':a.seed,'max_tokens':a.max_tokens,'stream':False,'chat_template_kwargs':{'enable_thinking':False}}
   try:
    with http.open(Request(endpoint+'/v1/chat/completions',json.dumps(data,ensure_ascii=False).encode(),headers),timeout=a.timeout) as r:reply=json.load(r)
    choice=reply['choices'][0];text=(choice['message'].get('content') or '').strip();usage=reply.get('usage',{});passed=bool(text and '<think>' not in text and verify(text))
   except Exception as e:err=type(e).__name__+': '+str(e)[:150];passed=False
   row={'model':a.model,'id':name,'question':q,'status':'PASS' if passed else 'FAIL','response':text,'elapsed_s':round(time.monotonic()-begin,3),'usage':usage,'error':err};results.append(row)
   with journal.open('a') as jf:jf.write(json.dumps(row,ensure_ascii=False)+'\n');jf.flush()
   print(f'{i+1}/{a.max_cases} {name} {row["status"]} {row["elapsed_s"]}s',repr(text[:100]),flush=True)
   # A durable partial report remains if the job is interrupted.
   report={'model':a.model,'endpoint':'loopback','seed':a.seed,'planned_model_cases':100,'max_tokens':a.max_tokens,'start_offset':a.start,'executed_model_cases':len(results),'pass':sum(r['status']=='PASS' for r in results),'failed':sum(r['status']=='FAIL' for r in results),'not_run':100-len(results),'mean_latency_s':statistics.mean(r['elapsed_s'] for r in results),'core_checks':core,'model_cases':results,'not_tested':['real microphone audio capture and physical speaker output','native GTK window/app control during harness','cloud API','changing weights to a second model in this specific harness','network/firewall packet capture; endpoint itself restricted to loopback']}
   Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print('COMPLETE',len(results),'PASS',sum(r['status']=='PASS' for r in results),'FAIL',sum(r['status']=='FAIL' for r in results),flush=True)
if __name__=='__main__':main()
