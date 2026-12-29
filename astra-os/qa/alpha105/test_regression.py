"""Offline regression: real encryption with ephemeral test-only Fernet key; no service traffic."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.fernet import Fernet
sys.path.insert(0,str(Path(__file__).parent/"app"))
import secure
from client import Client,REGISTRY
class ClientRegression(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.home=Path(self.temp.name)
        self.cipher=patch.object(secure,"_cipher",Fernet(Fernet.generate_key()))
        self.cipher.start()
        self.addCleanup(self.cipher.stop)
        self.addCleanup(self.temp.cleanup)
        self.app=Client(self.home)
        self.key="gsk_"+"a"*48
        self.network=patch("expert_api.call",side_effect=AssertionError("network not allowed"))
        self.network.start()
        self.addCleanup(self.network.stop)
    def enter(self):
        with patch.object(self.app,"verify",return_value="OK"):
            self.assertEqual(self.app.test("groq",self.key,"")["status"],"OK")
            self.assertTrue(self.app.enter(list(REGISTRY))["entered"])
    def chat(self,i=1,**kwargs):
        return self.app.handle(dict(op="chat",i=i,text="Назови число четыре",**kwargs))
    def test_locked(self):
        self.assertFalse(self.app.describe()["ready"])
        self.assertIn("error",self.chat())
    def test_encrypted_restart(self):
        self.enter()
        self.assertEqual(Client(self.home).s.load()["groq"],self.key)
        self.assertFalse(Client(self.home).unlocked)
        self.assertTrue(all(self.key.encode() not in p.read_bytes() for p in self.home.rglob("*") if p.is_file()))
    def test_repeat_valid_answer(self):
        self.enter()
        def answer(line,kind,progress,cancelled,accept=None,**kwargs):
            return ("groq","4") if accept is None or accept("4") else None
        with patch.object(self.app.s,"answer",side_effect=answer):
            first=self.chat()["session"]
            second=self.chat(i=2,sid=first["id"])["session"]
        self.assertEqual([x["text"] for x in second["messages"]],["Назови число четыре","4","Назови число четыре","4"])
        self.assertEqual(len(Client(self.home).settings["sessions"][0]["messages"]),4)
    def test_failed_first_turn_leaves_no_empty_session(self):
        self.enter()
        with patch.object(self.app.s,"answer",return_value=None):
            self.assertIn("error",self.chat())
        self.assertEqual(self.app.settings["sessions"],[])
    def test_cancelled_turn_leaves_no_empty_session(self):
        self.enter()
        def cancel(*args,**kwargs):
            self.app.cancel.set()
            return ("groq","4")
        with patch.object(self.app.s,"answer",side_effect=cancel):
            self.assertEqual(self.chat()["error"],"Остановлено")
        self.assertEqual(self.app.settings["sessions"],[])
        self.assertIsNone(self.app.active)
    def test_failed_save_rolls_back_history(self):
        self.enter()
        with patch.object(self.app.s,"answer",return_value=("groq","4")),patch.object(self.app,"save",side_effect=OSError("test")):
            with self.assertRaises(OSError):self.chat()
        self.assertEqual(self.app.settings["sessions"],[])
        self.assertIsNone(self.app.active)
if __name__=="__main__":unittest.main(verbosity=2)
