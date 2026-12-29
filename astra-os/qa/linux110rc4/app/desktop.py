"""GTK3 host. Only the packaged UI has a message bridge. Remote views use a separate context."""
import os,sys
os.umask(0o077)
from pathlib import Path
import gi,json,mimetypes,subprocess,math
import cairo
gi.require_foreign("cairo")
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit,quote
gi.require_version("Gtk","3.0")
gi.require_version("WebKit2","4.1")
from gi.repository import Gtk,Gdk,WebKit2 as WK,GLib,Gio
from client import Client,REGISTRY,HOME,ROOT
from secure import protect

WEB=ROOT/"web"
def resources(req,*_):
    path=urlsplit(req.get_uri())
    f=WEB/path.path.lstrip("/")
    if path.netloc!="local" or f.parent!=WEB or not f.is_file() or f.is_symlink():
        req.finish(Gio.MemoryInputStream.new(),0,"text/plain")
        return
    data=f.read_bytes()
    mime={".js":"application/javascript",".glb":"model/gltf-binary"}.get(f.suffix) or mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    req.finish(Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(data)),len(data),mime)

def send(msg):
    view.evaluate_javascript("receiveAstra("+json.dumps(msg)+")",-1,None,None,None,None,None)
    return False

class Browse:
    def __init__(self):
        storage=WK.WebsiteDataManager(base_data_directory=str(HOME/"browser"),base_cache_directory=str(HOME/"cache"))
        self.ctx=WK.WebContext.new_with_website_data_manager(storage)
        self.window=Gtk.Window(title="Astra OS · Браузер")
        self.window.set_default_size(1120,780)
        self.window.connect("delete-event",self.close)
        body=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.window.add(body)
        bar=Gtk.Box()
        self.address=Gtk.Entry()
        self.address.connect("activate",self.go)
        bar.pack_start(self.address,True,True,6)
        for label,cb in (("Открыть",self.go),("Новая вкладка",lambda *_:self.open("https://www.google.com/",True)),("Вернуть управление Астре",self.close)):
            b=Gtk.Button(label=label)
            b.connect("clicked",cb)
            bar.pack_start(b,False,False,2)
        self.load_state={}
        self.tabs=Gtk.Notebook()
        self.tabs.set_scrollable(True)
        self.tabs.connect("switch-page",lambda _,w,n:self.address.set_text(w.get_uri() or ""))
        body.pack_start(bar,False,False,4)
        body.pack_start(self.tabs,True,True,0)
    def close(self,*_):
        self.window.hide()
        win.present()
        send("appstatus Управление возвращено Астре.")
        return True
    def go(self,*_):
        text=self.address.get_text().strip()
        self.open(text if text.startswith("https://") else "https://www.google.com/search?q="+quote(text))
    def open(self,url,new=False):
        if not url.startswith("https://") or not urlsplit(url).hostname:return
        if new or self.tabs.get_n_pages()==0:
            page=WK.WebView.new_with_context(self.ctx)
            state={"tracking":False,"failed":False};self.load_state[page]=state
            def load_failed(*_):
                state["failed"]=True
                return False
            def load_changed(p,event):
                if event==WK.LoadEvent.FINISHED and state["tracking"]:
                    state["tracking"]=False
                    if not state["failed"] and (p.get_uri() or "").startswith("https://"):
                        # Native WebKit signal, not a model or UI claim. This
                        # records browser load completion, not HTTP content success.
                        try:client.memory.event("open_browser","WebKit завершил загрузку HTTPS-страницы без сигнала ошибки.")
                        except Exception:pass
            page.connect("load-failed",load_failed)
            page.connect("load-changed",load_changed)
            page.connect("permission-request",lambda _,req:(req.deny(),True)[1])
            def restrict(_,decision,kind):
                if kind==WK.PolicyDecisionType.NAVIGATION_ACTION and not decision.get_navigation_action().get_request().get_uri().startswith("https://"):
                    decision.ignore()
                    return True
                return False
            page.connect("decide-policy",restrict)
            title=Gtk.Label(label="Поиск")
            page.connect("notify::title",lambda p,_:title.set_text((p.get_title() or "Поиск")[:30]))
            page.connect("notify::uri",lambda p,_:self.address.set_text(p.get_uri() or ""))
            title.show()
            page.show()
            self.tabs.append_page(page,title)
            self.tabs.set_current_page(-1)
        else:page=self.tabs.get_nth_page(self.tabs.get_current_page())
        self.load_state[page].update(tracking=True,failed=False)
        page.load_uri(url)
        self.window.show_all()
        self.window.present()

class DesktopAvatar:
    """Independent, unprivileged 3D window. Only a narrow return/resize bridge."""
    def __init__(self):
        self.epoch=0
        self.ready=False
        self.placed=False
        self.walking=False
        self.dx=-3
        self.hunt=False
        GLib.timeout_add(45,self.walk)
        self.state="idle 0"
        self.badge="badge none"
        self.office="office dismiss"
        self.window=Gtk.Window(title="Астра — голограмма")
        self.window.set_default_size(365,560)
        self.window.set_decorated(False)
        self.window.set_skip_taskbar_hint(True)
        self.window.set_keep_above(True)
        self.window.set_focus_on_map(False)
        self.window.set_app_paintable(True)
        screen=self.window.get_screen()
        visual=screen.get_rgba_visual() if screen.is_composited() else None
        if visual:
            self.window.set_visual(visual)
            self.window.connect("draw",self.clear_background)
        self.x11="X11" in Gdk.Display.get_default().__gtype__.name
        self.window.connect("delete-event",self.restore)
        self.window.connect("key-press-event",self.key)
        self.view=WK.WebView.new_with_context(ctx)
        self.view.connect("decide-policy",guard)
        color=Gdk.RGBA();color.parse("#071622");color.alpha=0 if visual else 1
        self.view.set_background_color(color)
        manager=self.view.get_user_content_manager()
        manager.register_script_message_handler("astraOverlay")
        manager.connect("script-message-received::astraOverlay",self.command)
        manager.add_script(WK.UserScript.new(
            "window.astraLinuxDesktop=true;const overlayBridge=new EventTarget();"
            "overlayBridge.postMessage=v=>window.webkit.messageHandlers.astraOverlay.postMessage(v);"
            "window.chrome={webview:overlayBridge};"
            "function receiveOverlay(v){overlayBridge.dispatchEvent(new MessageEvent('message',{data:v}))}",
            WK.UserContentInjectedFrames.TOP_FRAME,WK.UserScriptInjectionTime.START,None,None))
        self.view.connect("button-press-event",self.pointer)
        self.window.add(self.view)
        self.view.load_uri("astra://local/astra_gideon_3d_overlay.html")
    def clear_background(self,_,cr):
        cr.save();cr.set_operator(cairo.OPERATOR_SOURCE);cr.set_source_rgba(0,0,0,0);cr.paint();cr.restore();return False
    def shape(self,bits):
        # Ordinary X11 window shaping: transparent areas are not visually or interactively present.
        if not self.x11 or len(bits)!=64*96 or set(bits)-{"0","1"} or "1" not in bits:return
        gdk=self.window.get_window()
        if not gdk:return
        w,h=self.window.get_size();region=cairo.Region()
        for y in range(96):
            row=bits[y*64:(y+1)*64];x=0
            while x<64:
                if row[x]=="0":x+=1;continue
                start=x
                while x<64 and row[x]=="1":x+=1
                left=math.floor(start*w/64);top=math.floor(y*h/96)
                right=math.ceil(x*w/64);bottom=math.ceil((y+1)*h/96)
                region.union(cairo.RectangleInt(left,top,right-left,bottom-top))
        if not region.is_empty():
            gdk.shape_combine_region(region,0,0);gdk.input_shape_combine_region(region,0,0)
    def key(self,_,event):
        if event.keyval==Gdk.KEY_Escape:return self.restore()
        return False
    def pointer(self,_,event):
        if event.button!=1:return False
        if event.type==Gdk.EventType.DOUBLE_BUTTON_PRESS:return self.restore()
        # Let the visible chat button receive its click; grab only the canvas.
        w,h=self.window.get_size()
        if event.x>0.72*w and event.y<0.30*h:return False
        if event.y>=0.905*h:self.window.begin_resize_drag(Gdk.WindowEdge.SOUTH_EAST,1,int(event.x_root),int(event.y_root),event.time)
        else:self.window.begin_move_drag(1,int(event.x_root),int(event.y_root),event.time)
        return True
    def send(self,value):
        if self.ready:self.view.evaluate_javascript("receiveOverlay("+json.dumps(value)+")",-1,None,None,None,None,None)
        return False
    def command(self,_,event):
        if self.view.get_uri()!="astra://local/astra_gideon_3d_overlay.html":return
        value=event.get_js_value().to_string()
        if value in ("patrol","talk"):self.restore()
        elif value in ("grow","shrink"):
            w,h=self.window.get_size();d=1.12 if value=="grow" else 1/1.12
            self.window.resize(max(220,min(720,round(w*d))),max(320,min(950,round(h*d))))
        elif value.startswith("linux-mask "):self.shape(value[11:])
        elif value=="ready":
            self.ready=True
            for msg in (self.state,self.badge,self.office):self.send(msg)
        elif value in ("fallback","procedural"):
            send("appstatus 3D-окно использует резервное отображение.")
    def show(self):
        self.window.show_all()
        screen=self.window.get_screen()
        monitor=screen.get_primary_monitor();monitor=monitor if monitor>=0 else 0
        bounds=screen.get_monitor_workarea(monitor)
        w,h=self.window.get_size()
        if not self.placed:
            self.window.move(max(bounds.x,bounds.x+bounds.width-w-24),max(bounds.y,bounds.y+bounds.height-h-42));self.placed=True
        self.window.present()
        win.iconify()
    def walk(self):
        active=self.hunt and self.x11 and self.window.get_visible() and self.ready and self.office=="office dismiss" and self.state.startswith("idle")
        if active:
            display=Gdk.Display.get_default()
            pointer=display.get_default_seat().get_pointer()
            x,y=self.window.get_position()
            w,h=self.window.get_size()
            _,px,py=pointer.get_position()
            if x-8<=px<=x+w+8 and y-8<=py<=y+h+8:active=False
            else:
                r=display.get_monitor_at_point(x+w//2,y+h//2).get_workarea()
                if x+self.dx<r.x or x+w+self.dx>r.x+r.width:
                    self.dx=-self.dx
                    self.walking=False
                self.window.move(max(r.x,min(x+self.dx,r.x+r.width-w)),max(r.y,min(y,r.y+r.height-h)))
        if active!=self.walking:
            self.walking=active
            self.send(self.state+(" walk "+str(self.dx//3) if active else ""))
        return True
    def restore(self,*_):
        self.window.hide();win.deiconify();win.present();return True
    def mood(self,value):self.state=value;self.send(value)
    def activity(self,value):self.badge="badge "+value;self.send(self.badge)
    def work(self,value):
        self.epoch+=1;epoch=self.epoch
        self.office="office alert" if value!="0" else "office dismiss";self.send(self.office)
        if value!="0":
            def sit():
                if self.epoch==epoch:self.office="office sit";self.send(self.office)
                return False
            GLib.timeout_add(480,sit)

RPC_OPS=frozenset(("init","test","enter","remove","chat","stop","quotas","listen","voice","memory","models","mode","download","pause-download","connect-model","local-status","reminders-due"))

def rpc_message(value):
    """Only accept the UI's bounded, correlated JSON request envelope."""
    if len(value)>7100000:return None
    try:a=json.loads(value)
    except (ValueError,TypeError):return None
    if not isinstance(a,dict) or type(a.get("i")) is not int or not 1<=a["i"]<=2**53-1:return None
    if len(value)>95000 and a.get('op')!='memory':return None
    return a

def handle(a):
    try:
        if not isinstance(a.get("op"),str) or a["op"] not in RPC_OPS:
            result={"error":"Модуль недоступен"}
        elif a["op"]=="voice":result={}
        else:result=client.handle(a)
    except Exception:result={"error":"Проверь доступ к связке ключей Linux, сеть и настройки."}
    GLib.idle_add(send,"reply "+json.dumps(dict(i=a["i"],**result)))

voice=None
browser=None
desktop_avatar=None
def command(_,event):
    global voice,browser,desktop_avatar
    if view.get_uri()!="astra://local/index.html":return
    msg=event.get_js_value().to_string()
    cmd,_,value=msg.partition(" ")
    if cmd=="rpc":
        obj=rpc_message(value)
        if obj is not None:pool.submit(handle,obj)
    elif cmd=="confirm-web" and client.unlocked and len(value)<=160 and (not value or value.isprintable()):
        dialog=Gtk.MessageDialog(transient_for=win,modal=True,message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.OK_CANCEL,text="Открыть встроенный браузер?")
        dialog.format_secondary_text("Отправить запрос в Google — "+value if value else "Открыть страницу Google")
        try:
            if dialog.run()==Gtk.ResponseType.OK and client.unlocked:
                if not browser:browser=Browse()
                browser.open("https://www.google.com/"+("search?q="+quote(value) if value else ""),True)
            else:send("appstatus Отменено.")
        finally:dialog.destroy()
    elif cmd=="pick-model" and value in ("file","folder"):
        folder=value=="folder"
        action=Gtk.FileChooserAction.SELECT_FOLDER if folder else Gtk.FileChooserAction.OPEN
        dialog=Gtk.FileChooserDialog(title="Папка с моделями" if folder else "Выбрать модель GGUF",parent=win,action=action)
        dialog.add_buttons("Отмена",Gtk.ResponseType.CANCEL,"Выбрать",Gtk.ResponseType.ACCEPT)
        dialog.set_local_only(True)
        if not folder:
            filt=Gtk.FileFilter()
            filt.set_name("GGUF")
            filt.add_pattern("*.[gG][gG][uU][fF]")
            dialog.add_filter(filt)
        try:
            if dialog.run()==Gtk.ResponseType.ACCEPT:
                path=Path(dialog.get_filename())
                if (folder and path.is_dir()) or (not folder and path.is_file() and path.suffix.lower()==".gguf"):
                    send("model-picked 1" if client.local.add_path(path) else "model-picked Проверьте путь к модели.")
                else:send("appstatus Проверьте путь к модели.")
            else:send("model-picked 0")
        except Exception:send("appstatus Не удалось добавить модель. Проверьте доступ к файлу.")
        finally:dialog.destroy()
    elif cmd=="legal":
        Gio.AppInfo.launch_default_for_uri("https://nikolay123d.github.io/nikolaj-dev-landing/astra-os/legal.html",None)
    elif cmd=="provider" and value.isdigit() and int(value)<len(REGISTRY):
        Gio.AppInfo.launch_default_for_uri(list(REGISTRY.values())[int(value)][2],None)
    elif cmd=="web" and client.unlocked:
        if not browser:browser=Browse()
        browser.open(value,True)
    elif cmd=="speak":
        if voice and voice.poll() is None:voice.terminate()
        if value and client.unlocked:
            try:
                voice=subprocess.Popen(["espeak-ng","-v","ru","-s","145","--stdin"],stdin=subprocess.PIPE)
            except OSError:
                voice=None
                send("appstatus Озвучка недоступна: проверь espeak-ng.")
                send("talking 0")
                return
            def voice_state(p,state):
                if voice is p:send("talking "+state)
                return False
            def say(p):
                try:
                    GLib.idle_add(voice_state,p,"1")
                    p.communicate(value[:4500].encode("utf-8"))
                finally:GLib.idle_add(voice_state,p,"0")
            pool.submit(say,voice)
    elif cmd=="desk-mode" and client.unlocked:
        if not desktop_avatar and value=="patrol":desktop_avatar=DesktopAvatar()
        if desktop_avatar:desktop_avatar.hunt=value=="patrol"
    elif cmd=="desktop-avatar" and client.unlocked:
        if not desktop_avatar:desktop_avatar=DesktopAvatar()
        desktop_avatar.show()
    elif cmd=="desk-state" and desktop_avatar:desktop_avatar.mood(value)
    elif cmd=="desk-work" and desktop_avatar:desktop_avatar.work(value)
    elif cmd=="desk-badge" and desktop_avatar:desktop_avatar.activity(value)
    elif cmd=="minimize":win.iconify()
    elif cmd=="ui-ready" and "--smoke" in sys.argv:
        print("PASS Linux GTK -> JS -> Python -> gate",flush=True)
        global ready
        if "--smoke-scene" in sys.argv:
            view.evaluate_javascript("""let t=setInterval(()=>{
              try{
                const a=document.querySelector('#avatar iframe').contentWindow.AstraOverlay;
                if(a?.loadError){clearInterval(t);linuxHost.postMessage('scene-error '+a.loadError)}
                if(a?.station==='AstraStudio'){
                  if(a.seated&&!window.standRequested){window.standRequested=true;work(false)}
                  else if(window.standRequested&&a.standing){clearInterval(t);linuxHost.postMessage('scene-ready')}
                  else if(!window.sitRequested){window.sitRequested=true;work(true)}
                }
              }catch(e){clearInterval(t);linuxHost.postMessage('scene-error '+e.message)}
            },200)""",-1,None,None,None,None,None)
        else:
            GLib.timeout_add(1000,Gtk.main_quit)
            ready=True
    elif cmd in ("scene-ready","scene-error") and "--smoke-scene" in sys.argv:
        ready=cmd=="scene-ready"
        print("PASS AstraStudio seated and stood" if ready else "Scene error "+value[:160],flush=True)
        GLib.timeout_add(300,Gtk.main_quit)

def guard(_,decision,kind):
    if kind==WK.PolicyDecisionType.NAVIGATION_ACTION:
        uri=decision.get_navigation_action().get_request().get_uri()
        if uri not in ("astra://local/index.html","astra://local/astra_gideon_3d_overlay.html","about:blank"):
            decision.ignore()
            return True
    return False

if __name__=="__main__":
    ready=False
    try:client=Client(HOME)
    except Exception:
        d=Gtk.MessageDialog(text="Не удалось открыть профиль. Разблокируйте системную связку ключей Linux.",buttons=Gtk.ButtonsType.CLOSE)
        d.run()
        sys.exit(1)
    client.stream=lambda i,payload:GLib.idle_add(send,"reply "+json.dumps(dict(i=i,**payload)))
    pool=ThreadPoolExecutor(8)
    ctx=WK.WebContext.new_ephemeral()
    ctx.register_uri_scheme("astra",resources)
    sec=ctx.get_security_manager()
    sec.register_uri_scheme_as_secure("astra")
    sec.register_uri_scheme_as_cors_enabled("astra")
    view=WK.WebView.new_with_context(ctx)
    view.connect("decide-policy",guard)
    manager=view.get_user_content_manager()
    manager.connect("script-message-received::astra",command)
    manager.register_script_message_handler("astra")
    win=Gtk.Window(title="Astra OS")
    win.set_default_size(1280,800)
    win.set_icon_from_file(str(WEB/"logo.png"))
    win.connect("destroy",Gtk.main_quit)
    win.add(view)
    view.load_uri("astra://local/index.html")
    win.show_all()
    def pulse():
        if client.unlocked and client.listener.mode!="off":send("listen-tick 1")
        return True
    GLib.timeout_add(360,pulse)
    if "--smoke" in sys.argv:GLib.timeout_add_seconds(30,Gtk.main_quit)
    Gtk.main()
    client.cancel.set()
    client.local.close()
    client.listener.control('off')
    if voice and voice.poll() is None:voice.terminate()
    pool.shutdown(wait=False,cancel_futures=True)
    if "--smoke" in sys.argv and not ready:sys.exit(1)
