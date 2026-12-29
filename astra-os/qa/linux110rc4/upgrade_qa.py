"""Synthetic profile migration retained across actual beta3 -> RC3 -> RC4 Debian installs."""
import os,sys,pathlib
root=pathlib.Path('/usr/lib/astra-os');sys.path.insert(0,str(root))
from client import Client
home=pathlib.Path(os.environ['ASTRA_UPGRADE_HOME']);home.mkdir(mode=0o700,parents=True,exist_ok=True)
a=Client(home)
phase=sys.argv[1]
if phase=='old':
 assert not a.settings['sessions']; a.settings['sessions']=[dict(id='migration-canary',title='Тест',messages=[dict(role='user',text='Миграция КЕДР'),dict(role='assistant',text='Принято')])]
 a.settings['remember']=True;a.save();assert 'КЕДР'.encode() not in (home/'profile.enc').read_bytes();print('PASS public 1.0.2 beta3 synthetic encrypted history prepared')
elif phase in ('rc2','rc3','rc4'):
 from memory_store import record,FACT,PERSONA
 assert a.settings['remember'] and a.settings['sessions'][0]['title']=='Тест' and a.settings['sessions'][0]['messages'][0]['text']=='Миграция КЕДР'
 if phase=='rc2':
  row=record(FACT,'test','Проект называется КЕДР','QA synthetic',True);a.memory._commit({row['id']:row});a.memory.edit({'name':'Астра'})
  assert 'КЕДР'.encode() not in (home/'memory.sqlite3').read_bytes();print('PASS actual 1.0.2 beta3 -> 1.1.0 RC2 apt upgrade: encrypted history preserved and memory prepared')
 else:
  assert any('КЕДР' in x['text'] for x in a.memory.list());assert any(x['kind']=='name' and x['text']=='Астра' for x in a.memory.list(PERSONA))
  for n in ('profile.enc','memory.sqlite3'):assert 'КЕДР'.encode() not in (home/n).read_bytes()
  print('PASS actual '+phase+' apt upgrade: encrypted chat, memory, persona and settings preserved')
else:raise SystemExit('phase')
if hasattr(a,'local'):a.local.close()
