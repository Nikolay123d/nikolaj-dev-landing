"""Client routing integration. Stub model verifies routing, not intelligence."""
import sys,tempfile,unittest,types
from pathlib import Path
from unittest.mock import patch
from contextlib import contextmanager
from cryptography.fernet import Fernet
sys.path.insert(0,str(Path(__file__).parent/'app'))
try:import secretstorage
except ImportError:sys.modules['secretstorage']=types.ModuleType('secretstorage') # only in test; ephemeral encryption key below
import secure
from client import Client,REGISTRY

class Model:
 def __init__(self):self.calls=[];self.cancelled=None
 @contextmanager
 def turn(self,mid):yield
 def generate(self,system,prompt,**kwargs):
  self.calls.append((system,prompt));
  if kwargs['partial']:kwargs['partial']('Промежуточный текст')
  return 'Тест маршрута.'
 def cancel(self,mid):self.cancelled=mid
class Test(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.home=Path(self.tmp.name)
  self.cipher=patch.object(secure,'_cipher',Fernet(Fernet.generate_key()));self.cipher.start();self.addCleanup(self.cipher.stop)
  self.model=Model();self.selected='qwen3-1.7b';self.ready=True
  self.mm=types.SimpleNamespace(ready=lambda:self.ready,describe=lambda:dict(selected=self.selected,available=[dict(id=self.selected,label=self.selected,installed=self.ready)],runtime_ready=self.ready))
  self.modules=patch.dict(sys.modules,{'model_manager':self.mm,'local_qwen':types.SimpleNamespace(model=self.model)});self.modules.start();self.addCleanup(self.modules.stop)
  self.app=Client(self.home);self.cloud=patch.object(self.app.s,'answer',side_effect=AssertionError('cloud forbidden'));self.cloud.start();self.addCleanup(self.cloud.stop)
 def enter(self):self.assertTrue(self.app.handle({'op':'enter-local'})['entered'])
 def chat(self,text,i=1,**kwargs):return self.app.handle(dict(op='chat',i=i,text=text,**kwargs))
 def test_no_key_local_entry_and_restart(self):
  self.enter();self.assertEqual(self.app.mode,'local');self.assertFalse(self.app.valid)
  restarted=Client(self.home);self.assertEqual(restarted.mode,'local');self.assertFalse(restarted.unlocked);self.assertTrue(restarted.enter_local()['entered'])
 def test_local_no_fallback(self):
  self.enter();self.chat('Кто ты?');self.assertEqual(len(self.model.calls),1);self.ready=False
  self.assertIn('Облачный резерв выключен',self.chat('Другой вопрос')['error'])
 def test_deterministic_bypass_and_progress(self):
  self.enter();self.assertIn('4',self.chat('2+2')['session']['messages'][-1]['text']);self.assertEqual(self.model.calls,[])
  progress=[];self.app.progress=lambda i,t:progress.append((i,t));self.chat('Что у тебя на уме?',i=2);self.assertEqual(progress,[(2,'Промежуточный текст')])
 def test_memory_persists_on_model_change(self):
  self.enter();self.chat('Запомни мой проект называется Гранит');self.selected='qwen3-4b';self.chat('Как называется мой проект?',i=2)
  self.assertIn('Гранит',self.model.calls[0][1]);self.assertEqual(self.app.memory.status()['count'],1)
 def test_cloud_saved_history_excludes_local_turns(self):
  self.enter();row=self.chat('локальная приватная фраза')['session'];self.app.mode='cloud';self.app.valid.add('groq')
  with patch.object(self.app,'order',return_value=['groq']),patch.object(self.app.s,'answer',return_value=('groq','OK')) as c:
   self.chat('Новый облачный вопрос',i=2,sid=row['id']);self.assertNotIn('локальная приватная фраза',c.call_args.args[0])
 def test_memory_ui_lock(self):
  self.assertIn('error',self.app.handle({'op':'memory','action':'list'}));self.enter();self.assertIn('records',self.app.handle({'op':'memory','action':'list'}))
if __name__=='__main__':unittest.main(verbosity=2)
