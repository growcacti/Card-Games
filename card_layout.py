"""Card sizing and spacing shared by drawing, hit testing and drop targets."""
import math

CARD_DEFAULTS={'card_scale':1.0,'side_spacing':1.0,'stack_spacing':1.0}


class CardLayout:
    def __init__(self,app):self.a=app;self.reset()
    def reset(self):
        self.offset=0;self.maximum=0;self.view=None;self.scroll_drag=False;self.track=None;self.thumb=None
    @property
    def scale(self):return self.a.settings['card_scale']
    @property
    def side(self):return self.a.settings['side_spacing']
    @property
    def stack(self):return self.a.settings['stack_spacing']
    def size(self,w=84,h=120,cap=None):
        factor=min(self.scale,cap) if cap else self.scale
        return round(w*factor),round(h*factor)
    def row(self,count,w,base_gap,available=1040,center=550):
        count=max(1,count)
        w=math.floor(min(w,(available-6*(count-1))/count))
        gap=min(base_gap*self.side,max(0,(available-count*w)/max(1,count-1)))
        total=count*w+(count-1)*gap
        return w,w+gap,center-total/2
    def quiet(self):
        self.a.effects.quiet_once=True
        self.a.feedback.quiet_once=True
    def viewport(self,rect,content_height):
        self.view=self.a.pg.Rect(rect);self.maximum=max(0,content_height-self.view.height)
        self.offset=max(0,min(self.maximum,self.offset))
        self.track=self.a.pg.Rect(self.view.right+4,self.view.top,12,self.view.height)
        h=max(28,self.view.height*self.view.height/max(self.view.height,content_height))
        y=self.view.top+(self.view.height-h)*(self.offset/self.maximum if self.maximum else 0)
        self.thumb=self.a.pg.Rect(self.track.x,round(y),12,round(h))
    def draw_scrollbar(self):
        if self.maximum<=0:return
        a=self.a
        a.pg.draw.rect(a.canvas,a.color('panel'),self.track,border_radius=6)
        a.pg.draw.rect(a.canvas,a.color('accent'),self.thumb,border_radius=6)
    def scroll_to(self,value):
        self.offset=max(0,min(self.maximum,value));self.quiet()
    def scroll_point(self,y):
        travel=self.track.height-self.thumb.height
        fraction=(y-self.track.top-self.thumb.height/2)/max(1,travel)
        self.scroll_to(self.maximum*fraction)
    def handle_scroll(self,event):
        a=self.a;pg=a.pg
        if not self.view or self.maximum<=0:return False
        if event.type==pg.MOUSEWHEEL:
            self.scroll_to(self.offset-event.y*65);return True
        if event.type==pg.MOUSEBUTTONDOWN and event.button==1:
            pos=a.canvas_pos(event.pos)
            if self.track.inflate(8,0).collidepoint(pos):
                a.drag.cancel();self.scroll_drag=True;self.scroll_point(pos[1]);return True
        if event.type==pg.MOUSEMOTION and self.scroll_drag:
            self.scroll_point(a.canvas_pos(event.pos)[1]);return True
        if event.type==pg.MOUSEBUTTONUP and event.button==1 and self.scroll_drag:
            self.scroll_drag=False;return True
        if event.type==getattr(pg,'WINDOWFOCUSLOST',-1):self.scroll_drag=False
        return False
    def solitaire(self,model):
        n=len(model.cols);base_gap=22 if n==10 else 48 if n==8 else 62
        w,h=self.size(84,112)
        # FreeCell's eight top cells and Spider's ten columns fit horizontally.
        max_w=118 if n==8 else 100 if n==10 else w
        w=min(w,max_w);h=round(w*112/84)
        w,step,left=self.row(n,w,base_gap,1050)
        h=round(w*112/84)
        top=205 if n==10 else max(345,185+h+48)
        stack=31*self.stack
        content=max([h]+[(len(col)-1)*stack+h for col in model.cols if col])
        self.viewport((20,top,1055,720-top),content)
        return dict(w=round(w),h=h,step=step,left=left,top=top,stack=stack)
    def poker(self):
        w,h=self.size(84,95)
        w,step,left=self.row(5,w,26,690,372);h=round(w*95/84)
        row_step=h+14*self.stack
        self.viewport((20,150,760,535),4*row_step+h)
        return dict(w=round(w),h=h,step=step,left=left,row_step=row_step)
    def poker_rect(self,i):
        d=self.poker()
        return self.a.pg.Rect(round(d['left']+(i%5)*d['step']),round(150+(i//5)*d['row_step']-self.offset),d['w'],d['h'])
    def memory(self):
        n=8 if self.scale>1.12 else 6;rows=24//n
        w,h=self.size();w=min(w,(1040-(n-1)*6)/n);h=round(w*120/84)
        h=min(h,(555-(rows-1)*6)/rows);w=round(h*84/120)
        w,step,left=self.row(n,w,46,1040,527)
        gap=min(17*self.stack,max(6,(555-rows*h)/(rows-1)))
        return dict(n=n,w=round(w),h=round(h),step=step,left=left,row_step=h+gap)
    def eleven(self):
        w,h=self.size();h=min(h,(555-16)/3);w=round(h*84/120)
        w,step,left=self.row(3,w,61,720,497)
        gap=min(38*self.stack,max(8,(555-3*h)/2))
        return dict(w=round(w),h=round(h),step=step,left=left,row_step=h+gap)
    def pyramid(self):
        w,h=self.size();w=min(w,98);h=round(w*120/84)
        gap=min(10*self.side,(750-7*w)/6)
        return dict(w=w,h=h,step=w+gap,row_step=min(63*self.stack,(715-155-h)/6))
    def hand(self,count):
        w,h=self.size(72,104)
        step=min(w+6*self.side,(1030-w)/max(1,count-1))
        return dict(w=w,h=h,step=step,left=35,y=704-h)


class CardSettingsMenu:
    tracks={'card_scale':(400,265,450),'side_spacing':(400,350,450),'stack_spacing':(400,435,450)}
    bounds={'card_scale':(.75,1.5),'side_spacing':(.5,1.5),'stack_spacing':(.65,2.0)}
    def __init__(self,app):self.a=app;self.active=None;self.message='';self.images={}
    def adjust(self,key,x):
        start,_,width=self.tracks[key];low,high=self.bounds[key]
        value=round(low+max(0,min(1,(x-start)/width))*(high-low),2)
        self.a.settings.set(key,value)
    def save(self):
        self.a.settings.save();self.a.layout.quiet()
        self.message=self.a.settings.error or 'Card layout saved.'
    def defaults(self):
        for key,value in CARD_DEFAULTS.items():self.a.settings.set(key,value)
        self.save()
    def handle(self,event):
        a=self.a;pg=a.pg
        if event.type==pg.KEYDOWN and event.key in (pg.K_ESCAPE,pg.K_s):a.close_settings()
        elif event.type==pg.MOUSEBUTTONDOWN and event.button==1:
            pos=a.canvas_pos(event.pos)
            for key,(x,y,w) in self.tracks.items():
                if pg.Rect(x-15,y-20,w+30,40).collidepoint(pos):self.active=key;self.adjust(key,pos[0]);return
            for rect,action in a.buttons:
                if rect.collidepoint(pos):action();break
        elif event.type==pg.MOUSEMOTION and self.active:self.adjust(self.active,a.canvas_pos(event.pos)[0])
        elif event.type==pg.MOUSEBUTTONUP and event.button==1 and self.active:
            self.adjust(self.active,a.canvas_pos(event.pos)[0]);self.active=None;self.save()
        elif event.type==getattr(pg,'WINDOWFOCUSLOST',-1) and self.active:self.active=None;self.save()
    def draw(self):
        a=self.a;pg=a.pg
        a.appearance.background();a.buttons=[];a.hits=[]
        a.text('Settings',60,30,True);a.button('Done',890,30,a.close_settings,145)
        a.button('Audio & Motion',60,90,lambda:setattr(a.settings_panel,'tab','audio'),210)
        a.button('Appearance',285,90,lambda:setattr(a.settings_panel,'tab','appearance'),190)
        a.button('Cards',490,90,lambda:None,150)
        pg.draw.rect(a.canvas,a.color('panel'),(105,145,890,520),border_radius=18)
        a.text('Card size & spacing',150,175,True)
        labels={'card_scale':'Card size','side_spacing':'Side spacing','stack_spacing':'Stack spacing'}
        for key,(x,y,w) in self.tracks.items():
            low,high=self.bounds[key];value=a.settings[key];fraction=(value-low)/(high-low)
            a.text(labels[key],150,y-12);a.text(f'{round(value*100)}%',885,y-12,color=a.color('accent'))
            pg.draw.line(a.canvas,a.color('slot'),(x,y),(x+w,y),8)
            pg.draw.line(a.canvas,a.color('accent'),(x,y),(round(x+w*fraction),y),8)
            pg.draw.circle(a.canvas,a.color('accent'),(round(x+w*fraction),y),12)
            a.text(f'{round(low*100)}%',x,y+23,small=True);a.text(f'{round(high*100)}%',x+w-50,y+23,small=True)
        a.text('Live card preview',150,525)
        a.text('Long columns can scroll.',150,560,small=True)
        w,h=a.layout.size(60,84);gap=20*a.layout.side;stack=22*a.layout.stack
        for i,key in enumerate(('king_of_spades','queen_of_hearts','jack_of_clubs')):
            if key not in self.images:
                try:self.images[key]=pg.image.load(str(a.assets/(key+'.png'))).convert_alpha()
                except (OSError,pg.error):self.images[key]=None
            image=self.images[key]
            if image:
                a.canvas.blit(pg.transform.smoothscale(image,(w,h)),(535+i*gap,490+i*stack/2))
        a.button('Reset card layout',150,690,self.defaults,230)
        a.button('Done',790,690,a.close_settings,145)
        a.text(self.message or 'Changes save automatically. Dense layouts fit to the window.',100,750,small=True)
