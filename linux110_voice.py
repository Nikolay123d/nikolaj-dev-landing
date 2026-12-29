"""Ubuntu speech diagnostic. Feed only generated audio into the installed recognizer, never the microphone."""
import json,sys,subprocess,tempfile,time
from pathlib import Path
assert sys.platform=="linux"
sys.path.insert(0,"/usr/lib/astra-os")
from listener import Listener,decide
voice=Listener()
voice.load()
def recognize(wav):
    pcm=subprocess.check_output(["sox",str(wav),"-b","16","-c","1","-r","16000","-e","signed-integer","-t","raw","-","pad","0.3","1.8"])
    rec=voice.lib.vosk_recognizer_new(voice.model,16000)
    assert rec
    lines=[]
    try:
        for i in range(0,len(pcm),3200):
            frame=pcm[i:i+3200]
            accepted=voice.lib.vosk_recognizer_accept_waveform(rec,frame,len(frame))
            assert accepted>=0
            if accepted:
                text=json.loads(voice.lib.vosk_recognizer_result(rec))["text"]
                if text:lines.append(text)
    finally:
        voice.lib.vosk_recognizer_free(rec)
    return lines
def exercise():
    ok=False
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/"generated.wav"
        for speed in [145,130,160,110,175]:
            t=time.monotonic()
            subprocess.run(["espeak-ng","-v","ru","-s",str(speed),"-w",str(path),"привет астра открой браузер"],check=True)
            result=recognize(path)
            mode="patrol"
            for line in result:
                mode,command=decide(mode,line)
                if mode=="talk" and command=="открой браузер":ok=True
            print({"synthetic":True,"rate":speed,"transcript":result,"mode":mode,"seconds":round(time.monotonic()-t,3)})
            if ok:return
    raise RuntimeError("The installed recognizer did not decode the synthetic wake phrase and command")
if __name__=="__main__":exercise()
