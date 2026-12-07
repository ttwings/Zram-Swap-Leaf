"""Handheld SDL2 UI; uses Leaf's installed CJK font and Wayland compositor."""
import contextlib
import ctypes as C
import os
from pathlib import Path
import queue
import struct
import threading
import time

from backend import MIB, ZramError, atomic_write
from i18n import english


class Color(C.Structure):
    _fields_ = [('r',C.c_uint8),('g',C.c_uint8),('b',C.c_uint8),('a',C.c_uint8)]


class Rect(C.Structure):
    _fields_ = [('x',C.c_int),('y',C.c_int),('w',C.c_int),('h',C.c_int)]


class Screen:
    BG=(15,22,31); TEXT=(229,235,243); MUTED=(150,166,184); GREEN=(113,224,174)
    def __init__(self):
        self.s=C.CDLL('libSDL2-2.0.so.0')
        self.t=C.CDLL('libSDL2_ttf-2.0.so.0')
        self.window=self.renderer=None
        self.fonts={}; self.joys=[]; self.held={}; self.textures={}
        self.translate=lambda text:text
        p=C.c_void_p; i=C.c_int; c=C.c_char_p
        bindings = [
            ('SDL_Init',[C.c_uint32],i),('SDL_GetError',[],c),
            ('SDL_CreateWindow',[c,i,i,i,i,C.c_uint32],p),
            ('SDL_CreateRenderer',[p,i,C.c_uint32],p),('SDL_RenderSetLogicalSize',[p,i,i],i),
            ('SDL_SetRenderDrawColor',[p,C.c_uint8,C.c_uint8,C.c_uint8,C.c_uint8],i),
            ('SDL_RenderClear',[p],i),('SDL_RenderFillRect',[p,C.POINTER(Rect)],i),
            ('SDL_CreateTextureFromSurface',[p,p],p),('SDL_QueryTexture',[p,p,p,C.POINTER(i),C.POINTER(i)],i),
            ('SDL_RenderCopy',[p,p,C.POINTER(Rect),C.POINTER(Rect)],i),
            ('SDL_DestroyTexture',[p],None),('SDL_FreeSurface',[p],None),
            ('SDL_RenderPresent',[p],None),('SDL_PollEvent',[p],i),
            ('SDL_GetRendererOutputSize',[p,C.POINTER(i),C.POINTER(i)],i),
            ('SDL_NumJoysticks',[],i),('SDL_JoystickOpen',[i],p),('SDL_JoystickClose',[p],None),
            ('SDL_DestroyRenderer',[p],None),('SDL_DestroyWindow',[p],None),('SDL_Quit',[],None),
            ('SDL_RenderReadPixels',[p,C.POINTER(Rect),C.c_uint32,p,i],i)]
        for name,args,ret in bindings:
            f=getattr(self.s,name);f.argtypes=args;f.restype=ret
        for name,args,ret in [('TTF_Init',[],i),('TTF_OpenFont',[c,i],p),
                              ('TTF_RenderUTF8_Blended',[p,c,Color],p),
                              ('TTF_CloseFont',[p],None),('TTF_Quit',[],None)]:
            f=getattr(self.t,name);f.argtypes=args;f.restype=ret
        try:
            if self.s.SDL_Init(0x20|0x200)!=0 or self.t.TTF_Init()!=0:
                raise RuntimeError(self.s.SDL_GetError().decode(errors='replace'))
            self.window=self.s.SDL_CreateWindow(b'Zram Swap',0x2fff0000,0x2fff0000,960,720,0x1001)
            if not self.window:
                raise RuntimeError(self.s.SDL_GetError().decode(errors='replace'))
            self.renderer=self.s.SDL_CreateRenderer(self.window,-1,0x2|0x4)
            if not self.renderer:
                self.renderer=self.s.SDL_CreateRenderer(self.window,-1,0)
            if not self.renderer:
                raise RuntimeError('SDL renderer unavailable')
            self.s.SDL_RenderSetLogicalSize(self.renderer,960,720)
            platform=Path(os.environ.get('SYSTEM_PATH','/mnt/sdcard/.system/leaf/platforms/mlp1'))
            font=platform/'launcher/res/fonts/SourceHanSansCN/SourceHanSansCN-Regular.otf'
            for size in (22,25,28,34,42):
                self.fonts[size]=self.t.TTF_OpenFont(str(font).encode(),size)
                if not self.fonts[size]:
                    raise RuntimeError('Leaf 中文字体缺失')
            for n in range(self.s.SDL_NumJoysticks()):
                joy=self.s.SDL_JoystickOpen(n)
                if joy:self.joys.append(joy)
        except BaseException:
            self.close();raise

    def box(self,x,y,w,h,color):
        self.s.SDL_SetRenderDrawColor(self.renderer,*color,255)
        r=Rect(x,y,w,h);self.s.SDL_RenderFillRect(self.renderer,C.byref(r))

    def text(self,text,x,y,size=28,color=None,right=None,maxw=None):
        text=self.translate(text)
        color=color or self.TEXT
        key=(text,size,color)
        if key not in self.textures:
            if len(self.textures)>180:
                for tex,_,_ in self.textures.values():self.s.SDL_DestroyTexture(tex)
                self.textures.clear()
            surface=self.t.TTF_RenderUTF8_Blended(self.fonts[size],text.encode(),Color(*color,255))
            if not surface:return
            tex=self.s.SDL_CreateTextureFromSurface(self.renderer,surface);self.s.SDL_FreeSurface(surface)
            if not tex:return
            w,h=C.c_int(),C.c_int();self.s.SDL_QueryTexture(tex,None,None,C.byref(w),C.byref(h))
            self.textures[key]=(tex,w.value,h.value)
        tex,w,h=self.textures[key]
        if maxw and w>maxw:
            h=int(h*maxw/w);w=maxw
        r=Rect(right-w if right is not None else x,y,w,h)
        self.s.SDL_RenderCopy(self.renderer,tex,None,C.byref(r))

    def events(self):
        event=C.create_string_buffer(64)
        result=[]
        keymap={1073741906:'up',1073741905:'down',1073741904:'left',1073741903:'right',13:'a',27:'b',8:'b',120:'x'}
        while self.s.SDL_PollEvent(event):
            data=event.raw; kind=struct.unpack_from('<I',data)[0]
            if kind==0x100:result.append('b')
            elif kind==0x300:
                key=keymap.get(struct.unpack_from('<i',data,20)[0])
                if key:result.append(key)
            elif kind==0x603:
                # Loong Gamepad: physical A=1, B=0, X=2 (same as Leaf).
                key={1:'a',0:'b',2:'x'}.get(data[12])
                if key:result.append(key)
            elif kind==0x602:
                which=struct.unpack_from('<i',data,8)[0]
                hat=data[13]
                for bit,key in [(1,'up'),(4,'down'),(8,'left'),(2,'right')]:
                    slot=('hat',which,data[12],key)
                    self.press(slot,key,bool(hat&bit),result)
            elif kind==0x600:
                which=struct.unpack_from('<i',data,8)[0];axis=data[12]
                value=struct.unpack_from('<h',data,16)[0]
                if axis<2:
                    for sign,key in [(-1,'left' if axis==0 else 'up'),(1,'right' if axis==0 else 'down')]:
                        self.press(('axis',which,axis,sign),key,value*sign>16000,result)
        now=time.monotonic()
        for slot,(key,next_at) in list(self.held.items()):
            if now>=next_at:
                result.append(key);self.held[slot]=(key,now+0.16)
        return result

    def press(self,slot,key,down,result):
        if down and slot not in self.held:
            result.append(key);self.held[slot]=(key,time.monotonic()+0.4)
        if not down:self.held.pop(slot,None)

    def close(self):
        for tex,_,_ in self.textures.values():self.s.SDL_DestroyTexture(tex)
        self.textures.clear()
        for joy in self.joys:self.s.SDL_JoystickClose(joy)
        self.joys=[]
        for font in self.fonts.values():self.t.TTF_CloseFont(font)
        self.fonts={}
        if self.renderer:self.s.SDL_DestroyRenderer(self.renderer);self.renderer=None
        if self.window:self.s.SDL_DestroyWindow(self.window);self.window=None
        self.t.TTF_Quit();self.s.SDL_Quit()

    def capture(self,path):
        import zlib
        w,h=C.c_int(),C.c_int()
        self.s.SDL_GetRendererOutputSize(self.renderer,C.byref(w),C.byref(h))
        pixels=C.create_string_buffer(w.value*h.value*4)
        # SDL_PIXELFORMAT_ABGR8888 has RGBA byte order on little-endian ARM64.
        if self.s.SDL_RenderReadPixels(self.renderer,None,0x16762004,pixels,w.value*4):
            raise RuntimeError('SDL capture failed')
        def chunk(kind,data):
            return struct.pack('!I',len(data))+kind+data+struct.pack('!I',zlib.crc32(kind+data)&0xffffffff)
        stride=w.value*4;raw=pixels.raw
        data=b''.join(b'\0'+raw[y*stride:(y+1)*stride] for y in range(h.value))
        Path(path).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!IIBBBBB',w.value,h.value,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(data))+chunk(b'IEND',b''))


class App:
    def __init__(self,backend):
        self.b=backend;self.cfg=backend.config();self.saved=dict(self.cfg)
        self.status=backend.status();self.service={};self.service_error=''
        self.cursor=0;self.modal=None;self.message='方向键选择，左右修改；更改后选择“保存并应用”'
        self.busy=False;self.results=queue.Queue();self.next_refresh=0;self.worker=None
        self.reading=False;self.poll_results=queue.Queue()
        try:
            import json
            self.language=json.loads(self.b.read(self.b.state/'ui.json','{}')).get('language','zh')
        except (ValueError,TypeError):self.language='zh'

    def translate(self,text):
        return english(text) if self.language=='en' else text

    def refresh(self):
        if self.reading or self.busy:return
        self.reading=True
        def work():
            try:
                status=self.b.status()
                try:service=self.b.ctl('status');error=''
                except Exception as e:service={};error=str(e)
                self.poll_results.put((status,service,error))
            finally:self.reading=False
        threading.Thread(target=work,daemon=True).start()

    def action(self,func,message,reset_config=False):
        if self.busy:return
        self.busy=True;self.message=message;self.modal=None
        def work():
            try:
                func();self.results.put((True,'操作完成，已核对实际状态',reset_config))
            except Exception as e:self.results.put((False,str(e),False))
        self.worker=threading.Thread(target=work,daemon=False);self.worker.start()

    def cycle(self,key,values,direction):
        try:index=values.index(self.cfg[key])
        except ValueError:index=0
        self.cfg[key]=values[(index+direction)%len(values)]

    def key(self,key):
        if self.busy:return True
        if self.modal:
            if key=='b':self.modal=None
            elif key=='a':
                action=self.modal[0]
                if action=='exit':return False
                if action=='toggle':self.action(self.b.app_toggle,'正在切换 zram，请稍候…')
                elif action=='apply':
                    cfg=dict(self.cfg)
                    self.action(lambda:self.b.app_apply(cfg),'正在保存并应用，请稍候…',True)
                elif action=='auto':
                    self.action(self.b.app_auto,'正在更新开机自启…')
            return True
        if key=='b':
            if self.cfg!=self.saved:self.modal=('exit','放弃未保存的修改并返回？','按 A 返回，按 B 继续设置')
            else:return False
        elif key=='x':self.refresh()
        elif key in ('up','down'):self.cursor=(self.cursor+(1 if key=='down' else -1))%7
        elif key in ('left','right','a'):
            direction=-1 if key=='left' else 1
            if self.cursor==0 and key=='a':
                on=self.status['active']
                self.modal=('toggle','关闭 zram？' if on else '开启 zram？','此操作只切换当前运行状态；开机自启单独设置')
            elif self.cursor==1:self.cycle('SIZE_MB',[128,256,384,512,640,768,1024],direction)
            elif self.cursor==2:self.cycle('ALGO',['auto']+self.status['algorithms'],direction)
            elif self.cursor==3:self.cycle('SWAPPINESS',[0,20,40,60,80,100,120,150,180,200],direction)
            elif self.cursor==4 and key=='a':
                on=self.service.get('desired_enabled',False)
                self.modal=('auto','关闭开机自启？' if on else '开启开机自启？','Leaf 会同时停止服务' if on else '保存开机自启，本次运行状态保持不变')
            elif self.cursor==5:
                self.language='en' if self.language!='en' else 'zh'
                import json
                try:atomic_write(self.b.state/'ui.json',json.dumps(dict(language=self.language))+'\n')
                except OSError:self.message='Language changed; could not save preference.'
            elif self.cursor==6 and key=='a':
                warning='正在使用时会重新建立 zram，请先退出游戏'
                if not self.status['active']:warning='当前未开启：只保存配置，下次开启生效'
                self.modal=('apply','保存并应用 %d MB / %s？' % (self.cfg['SIZE_MB'],self.cfg['ALGO']),warning)
        return True

    def draw(self,s):
        s.translate=self.translate
        s.box(0,0,960,720,s.BG)
        s.text('Zram Swap',38,20,42,s.GREEN)
        s.text('0.2.0',0,36,22,s.MUTED,right=922)
        st=self.status;active=st['active']
        actual='已启用' if active else '未启用'
        if not st['supported']:actual='内核不支持'
        s.text(actual,40,84,34,s.GREEN if active else s.MUTED)
        s.text('实际容量 %d MB   ·   已用 %.1f MB' % (st['size']/MIB,st['used']/MIB),240,91,28)
        fraction=min(1,st['used']/max(st['size'],1))
        s.box(40,140,880,6,(44,57,71));s.box(40,140,int(880*fraction),6,s.GREEN)
        s.text('算法 %s   ·   占用内存 %.1f MB   ·   可用内存 %.0f MB' % (st['algo'] or '—',st['physical']/MIB,st['memory'].get('MemAvailable',0)/MIB),40,160,25,s.MUTED)
        states={'running':'运行中','starting':'启动中','stopping':'停止中','stopped':'已停止','disabled':'已关闭','failed':'失败','backoff':'重试中','unavailable':'不可用','stale-generation':'需刷新'}
        state=self.service.get('effective_state','')
        service='服务：'+states.get(state,state or '连接中')
        if self.service_error:service='服务：无法连接（按 X 刷新）'
        if bool(active)!=(state in ('running','starting')) and state:
            service+=' · 与内核状态不同，请查看日志'
        s.text(service,40,199,22,s.MUTED,maxw=880)
        rows=[('当前运行状态','A：关闭' if active else 'A：开启'),
              ('配置容量','‹  %d MB  ›' % self.cfg['SIZE_MB']),
              ('压缩算法','‹  %s  ›' % self.cfg['ALGO']),
              ('换页倾向','‹  %d  ›' % self.cfg['SWAPPINESS']),
              ('随 Leaf 启动','开启' if self.service.get('desired_enabled') else '关闭'),
              ('语言 / Language','English' if self.language=='en' else '简体中文'),
              ('保存并应用设置','有未保存修改' if self.cfg!=self.saved else '应用')]
        for i,(label,value) in enumerate(rows):
            y=240+i*44
            if i==self.cursor:s.box(30,y,900,42,(39,62,68))
            s.text(label,48,y+5,28)
            s.text(value,0,y+7,25,s.GREEN if i==self.cursor else s.MUTED,right=904,maxw=430)
        s.text(self.message,40,558,22,s.GREEN if not self.service_error else s.MUTED,maxw=880)
        s.text('容量是压缩交换空间；512 MB 默认，768 MB 可选',40,599,22,s.MUTED)
        s.text('A 确定    B 返回    ↑↓ 选择    ←→ 修改    X 刷新',40,656,25)
        if self.modal:
            s.box(58,238,844,240,(30,44,57))
            s.box(58,238,844,5,s.GREEN)
            s.text(self.modal[1],92,270,34,maxw=776)
            s.text(self.modal[2],92,334,25,s.MUTED,maxw=776)
            s.text('A 确定           B 取消',92,414,28,s.GREEN)
        if self.busy:
            s.box(58,267,844,155,(30,44,57))
            s.text(self.message,90,300,28,s.GREEN,maxw=780)
            s.text('正在核对内核和服务状态，请勿关机',90,360,25,s.MUTED)
        capture=os.environ.pop('ZRAM_PREVIEW_PNG',None)
        if capture:s.capture(capture)
        s.s.SDL_RenderPresent(s.renderer)

    def run(self):
        screen=Screen();running=True
        try:
            while running:
                now=time.monotonic()
                if now>=self.next_refresh:
                    self.next_refresh=now+1;self.refresh()
                while not self.poll_results.empty():
                    self.status,self.service,self.service_error=self.poll_results.get()
                while not self.results.empty():
                    ok,message,reset_config=self.results.get();self.busy=False
                    self.message=message
                    if ok:
                        self.saved=self.b.config()
                        if reset_config:self.cfg=dict(self.saved)
                    self.status=self.b.status();self.refresh()
                for key in screen.events():
                    if not self.key(key):running=False;break
                self.draw(screen)
                time.sleep(0.025)
        finally:
            screen.close()
            if self.worker and self.worker.is_alive():self.worker.join()
        return 0
