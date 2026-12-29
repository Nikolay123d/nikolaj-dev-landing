"""Capture the installed package in a clean fixture-only profile. No real API key."""
import json,os,runpy,sys,time,traceback
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'/usr/lib/astra-os')
import gi
gi.require_version('Gtk','3.0');gi.require_version('Gdk','3.0');gi.require_version('WebKit2','4.1')
from gi.repository import Gtk,Gdk,GLib
import client,expert_api
OUT=Path(os.environ['ASTRA_SHOTS']);OUT.mkdir(parents=True,exist_ok=True)
client.LABELS['groq']='Groq · тестовая заглушка'
client.Client.verify=lambda self,p,k:'OK' if p=='groq' else 'Нет доступа'
def simulated(self,*args,**kwargs):
    time.sleep(5)
    return 'groq','Это тестовый ответ без обращения к API.\n\nВ Linux Астра открывает отдельное окно браузера. Вы можете просматривать страницы, вводить адрес и открывать новые вкладки.\n\nПроверка интерфейса: история, карточка чата и 3D-модель.'
expert_api.Store.answer=simulated
def refuse_network(*a,**kw):raise AssertionError('Unexpected model API request')
expert_api.call=refuse_network
oldmain=Gtk.main
started=time.monotonic();state='gate';fail=False;finished=False;pending=False;browser_start=0;gate_seen=0;overlay_seen=0;model_seen=0;captured=[]
def shoot(window,name):
    gdk=window.get_window();assert gdk is not None
    w,h=gdk.get_width(),gdk.get_height()
    pix=Gdk.pixbuf_get_from_window(gdk,0,0,w,h);assert pix is not None
    assert w>800 and h>500
    pix.savev(str(OUT/(name+'.png')),'png',[],[])
    captured.append(name);print('CAPTURE',name,w,h,flush=True)
def quit_bad(exc):
    global fail
    print('FAIL',str(exc),flush=True);traceback.print_exc();fail=True;Gtk.main_quit()
def loop():
    global pending, state, browser_start,finished,overlay_seen
    try:
        if time.monotonic()-started>120:raise RuntimeError('Capture timeout in '+state)
        mod=sys.modules['__main__'];view=mod.view;win=mod.win
        if state=='browser':
            b=mod.browser
            if b and b.tabs.get_n_pages():
                page=b.tabs.get_nth_page(b.tabs.get_current_page())
                if page.get_uri() and 'example.com' not in page.get_uri():
                    # Use the actual browser's address entry, not a mock page.
                    b.address.set_text('https://example.com/');b.go()
                if 'example.com' in (page.get_uri() or '') and not page.is_loading() and 'Example Domain' in (page.get_title() or ''):
                    shoot(b.window,'linux-browser');print('PASS public browser Example Domain; no external model API used',flush=True)
                    state='overlay';view.evaluate_javascript("document.getElementById('patrol').click()",-1,None,None,None,None,None)
            return True
        if state=='overlay':
            avatar=mod.desktop_avatar
            if avatar is None or not avatar.ready:return True
            if not avatar.window.get_visible():raise RuntimeError('External avatar not visible')
            if not (win.get_window().get_state() & Gdk.WindowState.ICONIFIED):return True
            if not (avatar.window.get_window().get_state() & Gdk.WindowState.ABOVE):return True
            if not overlay_seen:
                avatar.window.move(760,310)
                overlay_seen=time.monotonic();return True
            if time.monotonic()-overlay_seen<2.0:return True
            root=Gdk.get_default_root_window();w,h=root.get_width(),root.get_height()
            pix=Gdk.pixbuf_get_from_window(root,0,0,w,h);assert pix is not None
            pix.savev(str(OUT/'linux-desktop.png'),'png',[],[]);captured.append('linux-desktop')
            print('CAPTURE linux-desktop',w,h,'composited',avatar.window.get_screen().is_composited(),flush=True)
            avatar.view.evaluate_javascript("document.getElementById('patrol').click()",-1,None,None,None,None,None)
            state='restore';return True
        if state=='restore':
            if mod.desktop_avatar.window.get_visible() or win.get_window().get_state() & Gdk.WindowState.ICONIFIED:return True
            print('PASS standalone 3D window above other windows; chat minimized and restored through its own button',flush=True)
            finished=True;Gtk.main_quit();return False
        if pending:return True
        pending=True
        js="""JSON.stringify((()=>{const a=document.querySelector('#avatar iframe')?.contentWindow?.AstraOverlay;return {station:a?.station||'',standing:!!a?.standing,seated:!!a?.seated,error:a?.loadError||'',gate:!document.getElementById('gate').hidden,providerCount:document.getElementById('provider').options.length,status:document.getElementById('status').innerText,entry:!document.getElementById('enter').disabled,modal:document.getElementById('modal').open?document.getElementById('modal').innerText:'',chat:!document.getElementById('chat').hidden,work:!document.getElementById('stop').hidden,text:document.getElementById('messages').innerText||''}})())"""
        def done(v,res,*_):
            global pending,state,gate_seen,model_seen
            pending=False
            try:
                x=json.loads(v.evaluate_javascript_finish(res).to_string())
                if x['error']:raise RuntimeError(x['error'])
                if state=='gate' and x['gate'] and x['station']=='AstraStudio' and x['standing'] and x['providerCount']>0 and 'Профиль Linux' in x['status']:
                    if not gate_seen:gate_seen=time.monotonic();return
                    if time.monotonic()-gate_seen<1.0:return
                    shoot(win,'linux-gate');state='models'
                    view.evaluate_javascript("document.getElementById('localSetup').click()",-1,None,None,None,None,None)
                elif state=='models' and 'Qwen3 1.7B' in x.get('modal','') and 'Qwen3 4B' in x.get('modal',''):
                    if not model_seen:model_seen=time.monotonic();return
                    if time.monotonic()-model_seen<1.0:return
                    shoot(win,'linux-models');state='verified'
                    view.evaluate_javascript("document.getElementById('modal').close();document.getElementById('key').value='gsk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';document.getElementById('test').click();",-1,None,None,None,None,None)
                elif state=='verified' and x['entry']:
                    state='enter';view.evaluate_javascript("document.getElementById('enter').click()",-1,None,None,None,None,None)
                elif state=='enter' and x['chat'] and x['standing']:
                    state='working';view.evaluate_javascript("document.getElementById('voice').checked=false;document.getElementById('draft').value='Астра, как работает браузер в Linux?';document.getElementById('send').requestSubmit()",-1,None,None,None,None,None)
                elif state=='working' and x['work'] and x['seated']:
                    shoot(win,'linux-working');state='answer'
                elif state=='answer' and not x['work'] and x['standing'] and 'Это тестовый ответ' in x['text']:
                    shoot(win,'linux-chat');state='memory';view.evaluate_javascript("document.getElementById('memory').click()",-1,None,None,None,None,None)
                elif state=='memory' and 'Характер Астры' in x.get('modal','') and 'Записи памяти' in x.get('modal',''):
                    shoot(win,'linux-memory');state='browser';view.evaluate_javascript("document.getElementById('modal').close();document.getElementById('web').click()",-1,None,None,None,None,None)
            except Exception as e:quit_bad(e)
        view.evaluate_javascript(js,-1,None,None,None,done,None)
        return True
    except Exception as e:quit_bad(e);return False

def main():
    GLib.timeout_add(260,loop)
    oldmain()
Gtk.main=main
runpy.run_module('desktop',run_name='__main__',alter_sys=True)
assert not fail and finished and len(captured)==7, captured
print('PASS actual installed GTK/WebKit window: gate, 3D seated, chat, real separate browser and standalone desktop avatar; test key and model mocked',flush=True)
