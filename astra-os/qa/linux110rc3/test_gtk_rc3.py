"""Headed GTK/WebKit integration. Drive the installed client with its actual local model."""
import sys,time,os,traceback
from pathlib import Path
assert os.environ.get("XDG_DATA_HOME") and os.environ.get("ASTRA_EVIDENCE"),"Use a dedicated test profile"
root=Path("/usr/lib/astra-os")
sys.path.insert(0,str(root))
import gi
gi.require_version("Gtk","3.0")
gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,Gdk,GLib
evidence=Path(os.environ["ASTRA_EVIDENCE"])
host={"__name__":"__main__","__file__":str(root/"desktop.py")}
context=GLib.MainContext.default()
success=False
def spin(seconds):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        context.iteration(False)
        time.sleep(.002)
def wait(condition,timeout=45):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        if condition():return
        spin(.12)
    raise RuntimeError("GTK stage timeout")
def js(expr):
    out=[]
    def got(view,task,*_):
        try:out.append(view.evaluate_javascript_finish(task).to_boolean())
        except Exception as e:out.append(e)
    host["view"].evaluate_javascript("!!("+expr+")",-1,None,None,None,got,None)
    wait(lambda:out,8)
    if isinstance(out[0],Exception):raise out[0]
    return out[0]
def capture(window,name,desktop=False):
    spin(.45)
    w=Gdk.get_default_root_window() if desktop else window.get_window()
    pix=Gdk.pixbuf_get_from_window(w,0,0,w.get_width(),w.get_height())
    assert pix and len(set(pix.get_pixels()[::101]))>50
    pix.savev(str(evidence/(name+".png")),"png",[],[])
    print("Captured",name,pix.get_width(),pix.get_height())
def run():
    global success
    win=host["win"]
    try:
        wait(lambda:js("document.querySelector('#downloadLocal')?.disabled===false && window.document.querySelector('#avatar iframe')?.contentWindow?.AstraOverlay?.station==='AstraStudio'"))
        assert not host["client"].valid and not host["client"].unlocked
        capture(win,"gate")
        js("document.getElementById('browseModels').click()")
        wait(lambda:js("document.getElementById('modelDialog').open&&document.getElementById('modelList').textContent.includes('Qwen3')"))
        capture(win,"manager")
        js("document.getElementById('closeModels').click()")
        js("document.getElementById('downloadLocal').click()")
        wait(lambda:js("!document.getElementById('chat').hidden"),100)
        assert host["client"].unlocked and not host["client"].valid
        js("document.getElementById('voice').checked=false")
        js("document.getElementById('draft').value='Как по-русски называется столица Франции? Ответь одним словом.'")
        js("document.getElementById('send').requestSubmit()")
        wait(lambda:js("document.getElementById('chat').innerText.includes('Париж')"),100)
        capture(win,"chat")
        js("document.getElementById('memory').click()")
        wait(lambda:js("document.getElementById('profileDialog').open&&document.getElementById('profileTitle').textContent.includes('Характер')"))
        capture(win,"persona")
        js("document.getElementById('memoryTab').click()")
        wait(lambda:js("!document.getElementById('memoryPanel').hidden"))
        capture(win,"memory")
        js("document.getElementById('closeProfile').click()")
        wait(lambda:not js("document.getElementById('profileDialog').open"))
        js("document.getElementById('patrol').click()")
        wait(lambda:host["desktop_avatar"] and host["desktop_avatar"].ready and host["desktop_avatar"].window.get_visible(),35)
        avatar=host["desktop_avatar"]
        print("Desktop visible, X11:",avatar.x11,"mask active:",avatar.window.get_window().is_shaped())
        capture(avatar.window,"desktop",True)
        avatar.restore()
        wait(lambda:not avatar.window.get_visible())
        js("document.getElementById('draft').value='Открой браузер'")
        js("document.getElementById('send').requestSubmit()")
        wait(lambda:host["browser"] and host["browser"].window.get_visible())
        assert host["browser"].tabs.get_n_pages()==1
        browser=host["browser"]
        browser.address.set_text("https://example.com/");browser.go()
        page=browser.tabs.get_nth_page(browser.tabs.get_current_page())
        wait(lambda:not page.is_loading() and "Example Domain" in (page.get_title() or ""),45)
        capture(browser.window,"browser")
        print("Isolated browser opened from command")
        success=True
    except Exception:traceback.print_exc()
original=Gtk.main
Gtk.main=run
try:exec(compile((root/"desktop.py").read_bytes(),host["__file__"],"exec"),host)
finally:Gtk.main=original
assert success
