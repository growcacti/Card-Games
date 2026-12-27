"""Window placement through display-owned windows and normal SDL events."""
WINDOW_DEFAULTS={'window_width':1100,'window_height':800,'window_x':-1,'window_y':-1,'fullscreen':False}


def fit_bounds(width,height,x,y,desktop):
    dw,dh=desktop
    w=min(max(640,width),dw);h=min(max(460,height),dh)
    if x<0 or y<0:x,y=(dw-w)//2,(dh-h)//2
    return w,h,max(0,min(x,dw-w)),max(0,min(y,dh-h))


class WindowSettings:
    """Use display events and SDL's documented placement hint, without borrowed windows."""
    def __init__(self,app):
        self.a=app;self.fullscreen=False;self.dirty_at=None;self.notice=''
        pg=app.pg;p=app.settings
        desktop=pg.display.get_desktop_sizes()[0]
        if pg.display.get_driver()=='dummy':desktop=(max(1100,desktop[0]),max(800,desktop[1]))
        self.normal=fit_bounds(*(p[k] for k in ('window_width','window_height','window_x','window_y')),desktop)
        self.open_window()
        if p['fullscreen']:self.toggle()

    def open_window(self,recreate=False):
        import os
        pg=self.a.pg
        if recreate:
            # Recreate the display through its owning module. This also restores
            # the requested window dimensions on SDL backends that keep desktop size.
            pg.display.quit();pg.display.init()
            kinds=[getattr(pg,n) for n in ('WINDOWMOVED','WINDOWRESIZED','WINDOWSIZECHANGED') if hasattr(pg,n)]
            pg.event.clear(kinds)
        old=os.environ.get('SDL_VIDEO_WINDOW_POS')
        os.environ['SDL_VIDEO_WINDOW_POS']=f'{self.normal[2]},{self.normal[3]}'
        try:self.a.screen=pg.display.set_mode(self.normal[:2],pg.RESIZABLE)
        finally:
            if old is None:os.environ.pop('SDL_VIDEO_WINDOW_POS',None)
            else:os.environ['SDL_VIDEO_WINDOW_POS']=old
        pg.display.set_caption('JH Card Collection')

    def capture(self):
        if not self.fullscreen:
            w,h=self.a.screen.get_size();self.normal=(w,h,*self.normal[2:])

    def save(self):
        self.capture()
        for key,value in zip(('window_width','window_height','window_x','window_y'),self.normal):self.a.settings.set(key,value)
        self.a.settings.set('fullscreen',self.fullscreen);self.a.settings.save();self.dirty_at=None

    def toggle(self):
        if hasattr(self.a,'drag'):self.a.drag.cancel()
        pg=self.a.pg
        try:
            if not self.fullscreen:
                self.capture();self.a.screen=pg.display.set_mode((0,0),pg.FULLSCREEN);self.fullscreen=True
            else:
                self.open_window(recreate=True);self.fullscreen=False
            self.save()
        except pg.error:
            self.fullscreen=False;self.open_window(recreate=True)
            self.notice='Fullscreen is unavailable on this display.'

    def reset(self):
        self.fullscreen=False
        self.normal=fit_bounds(1100,800,-1,-1,self.a.pg.display.get_desktop_sizes()[0])
        self.open_window(recreate=True);self.save()

    def handle(self,event):
        pg=self.a.pg
        if event.type==pg.KEYDOWN and event.key==pg.K_F11:self.toggle();return True
        if event.type==getattr(pg,'WINDOWMOVED',-2) and not self.fullscreen:
            x,y=getattr(event,'x',self.normal[2]),getattr(event,'y',self.normal[3])
            if type(x)==int and type(y)==int:self.normal=(*self.normal[:2],x,y)
        if event.type in (getattr(pg,'WINDOWMOVED',-2),getattr(pg,'WINDOWRESIZED',-3),getattr(pg,'WINDOWSIZECHANGED',-4),pg.VIDEORESIZE):
            self.dirty_at=pg.time.get_ticks()
        return False

    def tick(self):
        if self.dirty_at is not None and self.a.pg.time.get_ticks()-self.dirty_at>500:self.save()


class DisplayMenu:
    def __init__(self,app):self.a=app
    def handle(self,event):
        a=self.a;pg=a.pg
        if event.type==pg.KEYDOWN and event.key in (pg.K_ESCAPE,pg.K_s):a.close_settings()
        elif event.type==pg.MOUSEBUTTONDOWN and event.button==1:
            for rect,action in a.buttons:
                if rect.collidepoint(a.canvas_pos(event.pos)):action();break
    def draw(self):
        a=self.a;a.appearance.background();a.buttons=[];a.hits=[]
        a.text('Window & Fullscreen',60,40,True)
        a.button('Back to Settings',60,95,lambda:setattr(a.settings_panel,'tab','audio'),220)
        a.button('Done',890,30,a.close_settings)
        a.text('Fullscreen fills the display. F11 switches at any time.',100,210)
        a.button('Use window' if a.window.fullscreen else 'Enter fullscreen',100,275,a.window.toggle,240)
        a.text('Window size and position save automatically.',100,365)
        a.text('Fullscreen preference is remembered too.',100,410)
        a.text('Your desktop may control placement (especially Wayland).',100,455,small=True)
        a.button('Reset window placement',100,535,a.window.reset,300)
        if a.window.notice:a.text(a.window.notice,100,635,small=True,max_width=900)
