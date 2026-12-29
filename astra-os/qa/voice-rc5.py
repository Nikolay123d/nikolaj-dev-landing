import json,sys,subprocess,time,tempfile,statistics
from pathlib import Path
sys.path.insert(0,"/usr/lib/astra-os")
from listener import Listener
from browser_commands import parse
from os import environ
cases=[("привет астра открой браузер","open"),("открой новую вкладку","new"),("нажми синюю кнопку","click_color"),("включи видео","play"),("убавь громкость","volume_delta"),("поставь на паузу видео","pause"),("сделай видео на весь экран","fullscreen")]
rows=[]
def run():
  with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    for voice in ["Aleksandr","Elena","Irina"]:
      l=Listener()
      try:
        l.load()
        l.control("patrol")
        time.sleep(.6)
        for text,expected in cases:
          raw=d/"raw.wav";wav=d/"voice.wav"; raw.unlink(missing_ok=True)
          subprocess.run(["RHVoice-test","-p",voice,"-o",str(raw)],input=text.encode("utf8"),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
          subprocess.run(["sox",str(raw),"-r","16000","-c","1",str(wav),"pad","0.25","1.5"],check=True)
          start=time.monotonic()
          player=subprocess.Popen(["paplay","--device=astra_test",str(wav)])
          phrase="";mode=""
          for _ in range(160):
            q=l.control("poll");mode=q["mode"]
            if q.get("phrase"):phrase=q["phrase"];break
            if player.poll() is not None and time.monotonic()-start>7:break
            time.sleep(.08)
          player.wait(timeout=15)
          plan=parse(phrase);actual=plan["op"] if plan else None
          row=dict(voice=voice,input=text,recognized=phrase,operation=actual,expected=expected,passed=actual==expected,ms=round((time.monotonic()-start)*1000),mode=mode)
          rows.append(row);print(row,flush=True)
          # Never refeed a recording on failure; next command runs in explicit conversation mode.
          if mode!="talk":l.control("talk")
          time.sleep(.45)
      finally:l.control("off");l.process.join(3) if l.process else None
  report={"synthetic_virtual_microphone":True,"tests":rows,"passed":sum(x["passed"] for x in rows),"total":len(rows)}
  p=Path(environ["VOICE_REPORT"]);p.write_text(json.dumps(report,ensure_ascii=False,indent=2))
  print(report["passed"],report["total"],flush=True)
if __name__=="__main__":run()
