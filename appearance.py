"""Table themes, fonts, textures and live appearance controls. Pygame only at runtime."""
from pathlib import Path
import math
import random

THEMES={
 'Emerald':{'background':'#104E41','foreground':'#F0F3E8','panel':'#173A3D','button':'#28434E','button_text':'#F0F3E8','accent':'#F5CD70'},
 'Midnight':{'background':'#141B2D','foreground':'#EDF1FF','panel':'#202A42','button':'#303E5C','button_text':'#F3F5FF','accent':'#A9BBFF'},
 'Burgundy':{'background':'#4A2133','foreground':'#FFF0E4','panel':'#311D2B','button':'#68364B','button_text':'#FFF2E6','accent':'#EBC583'},
 'Ocean':{'background':'#153F5B','foreground':'#EAF7FF','panel':'#142D43','button':'#285672','button_text':'#F0FAFF','accent':'#70DFDB'},
 'Ivory':{'background':'#E2DFD0','foreground':'#202F36','panel':'#F4F0E4','button':'#CCD2CD','button_text':'#182F36','accent':'#78531B'},
}
VISUAL_DEFAULTS=dict(THEMES['Emerald'],theme='Emerald',font_family='Built-in',font_path='',font_size=26,
                     background_style='Felt',background_image='',background_dim=.65,card_back='cardback1',card_shadows=True)
COLOR_KEYS=('background','foreground','panel','button','button_text','accent')


def rgb(value):return tuple(int(value[i:i+2],16) for i in (1,3,5))
def hex_color(value):return '#'+''.join(f'{max(0,min(255,int(c))):02X}' for c in value)
def mix(a,b,t):return tuple(int(x*(1-t)+y*t) for x,y in zip(a,b))


class Appearance:
    def __init__(self,app):
        self.a=app;self.cache_key=None;self.surface=None;self.font_key=None;self.font_cache={};self.warning=''
        self.apply()

    def color(self,role):
        p=self.a.settings
        if role=='muted':return mix(rgb(p['foreground']),rgb(p['background']),.22)
        if role=='slot':return mix(rgb(p['foreground']),rgb(p['background']),.55)
        return rgb(p[role])

    def apply(self):
        a=self.a;p=a.settings
        key=(p['font_family'],p['font_path'],p['font_size'])
        if key!=self.font_key:
            self.font_cache={};self.font_key=key
            a.font=self.font(26);a.big=self.font(42,True);a.small=self.font(22)
        self.cache_key=None

    def font(self,size,bold=False):
        a=self.a;p=a.settings;px=max(12,round(size*p['font_size']/26))
        key=(px,bold)
        if key in self.font_cache:return self.font_cache[key]
        try:
            if p['font_path']:
                f=a.pg.font.Font(p['font_path'],px);f.set_bold(bold)
            elif p['font_family']=='Built-in':f=a.pg.font.Font(None,px)
            else:f=a.pg.font.SysFont(p['font_family'],px,bold=bold)
        except (OSError,a.pg.error,ValueError):
            f=a.pg.font.Font(None,px)
            self.warning='Custom font is unavailable; using the built-in font.'
        self.font_cache[key]=f;return f

    def fit(self,text,width,height=32,big=False,small=False):
        base=42 if big else 22 if small else 26
        f=self.font(base,big)
        while (f.size(str(text))[0]>width or f.get_height()>height) and base>12:
            base-=1;f=self.font(base,big)
        return f

    def background(self):
        a=self.a;p=a.settings
        key=tuple(p[k] for k in ('background','background_style','background_image','background_dim'))
        if key!=self.cache_key:
            self.cache_key=key
            self.surface=a.pg.Surface((1100,800));base=self.color('background');self.surface.fill(base)
            style=p['background_style']
            if style in ('Felt','Gradient'):
                for y in range(800):
                    shade=mix(base,(0,0,0),.13*abs(y-360)/440)
                    a.pg.draw.line(self.surface,shade,(0,y),(1100,y))
            if style=='Felt':
                rng=random.Random(27)
                for _ in range(19000):
                    x,y=rng.randrange(1100),rng.randrange(800)
                    color=mix(base,(255,255,255),rng.uniform(.015,.065))
                    self.surface.set_at((x,y),color)
            if style=='Image' and p['background_image']:
                try:
                    image=a.pg.image.load(p['background_image']).convert()
                    scale=max(1100/image.get_width(),800/image.get_height())
                    image=a.pg.transform.smoothscale(image,(math.ceil(image.get_width()*scale),math.ceil(image.get_height()*scale)))
                    self.surface.blit(image,((1100-image.get_width())//2,(800-image.get_height())//2))
                    overlay=a.pg.Surface((1100,800));overlay.fill(base);overlay.set_alpha(round(255*p['background_dim']))
                    self.surface.blit(overlay,(0,0))
                except (OSError,a.pg.error,ValueError):self.warning='Background image is unavailable; using the table color.'
            # A restrained inset border gives the table a finished edge.
            a.pg.draw.rect(self.surface,mix(base,self.color('foreground'),.16),(12,12,1076,776),2,border_radius=24)
        a.canvas.blit(self.surface,(0,0))

    def theme(self,name):
        for key,value in THEMES[name].items():self.a.settings.set(key,value)
        self.a.settings.set('theme',name);self.apply()


class AppearanceMenu:
    def __init__(self,app):
        self.a=app;self.message='';self.picker=None;self.active=None;self.font_page=None
        self.fonts=['Built-in']+sorted(set(app.pg.font.get_fonts()))
        self.font_offset=0
        self.preview_images={}

    def change(self,key,value,save=True):
        self.a.settings.set(key,value)
        self.a.appearance.apply()
        if save:self.save()

    def save(self):
        self.a.settings.save();self.message=self.a.settings.error or 'Appearance saved.'

    def reset(self):
        for key,value in VISUAL_DEFAULTS.items():self.a.settings.set(key,value)
        self.a.appearance.apply();self.save()

    def select_theme(self,name):self.a.appearance.theme(name);self.save()

    def cycle(self,key,choices):
        current=self.a.settings[key]
        n=choices.index(current) if current in choices else -1
        self.change(key,choices[(n+1)%len(choices)])

    def choose_file(self,kind):
        try:
            import tkinter as tk
            from tkinter import filedialog
            root=tk.Tk();root.withdraw();root.attributes('-topmost',True)
            try:
                types=[('Font files','*.ttf *.otf'),('All files','*')] if kind=='font' else [('Images','*.png *.jpg *.jpeg *.bmp *.webp'),('All files','*')]
                file=filedialog.askopenfilename(title='Choose a font' if kind=='font' else 'Choose a table background',filetypes=types)
            finally:root.destroy()
            if file:self.load_file(file,kind)
        except Exception:
            self.message='File picker unavailable. Drag a font or image file onto this window instead.'

    def load_file(self,file,kind=None):
        a=self.a;path=Path(file).expanduser()
        kind=kind or ('font' if path.suffix.lower() in ('.ttf','.otf') else 'image')
        try:
            if kind=='font':
                a.pg.font.Font(str(path),26)
                a.settings.set('font_path',str(path.resolve()))
            else:
                a.pg.image.load(str(path))
                a.settings.set('background_image',str(path.resolve()));a.settings.set('background_style','Image')
            a.appearance.warning='';a.appearance.apply();self.save()
        except (OSError,a.pg.error,ValueError):self.message='That file could not be opened. Choose a valid font or image.'

    def open_color(self,key):
        self.picker={'key':key,'original':self.a.settings[key],'hex':self.a.settings[key][1:]}
        self.active=None

    def set_color(self,key,value):
        self.change(key,value,False)
        self.picker['hex']=self.a.settings[key][1:]

    def close_color(self,accept=True):
        if not accept:self.change(self.picker['key'],self.picker['original'],False)
        self.picker=None;self.active=None
        if accept:self.save()

    def set_channel(self,channel,x):
        values=list(rgb(self.a.settings[self.picker['key']]))
        values[channel]=round(max(0,min(1,(x-400)/400))*255)
        self.set_color(self.picker['key'],hex_color(values))

    def handle(self,event):
        a=self.a;pg=a.pg
        if self.picker:
            if event.type==pg.KEYDOWN:
                if event.key==pg.K_ESCAPE:self.close_color(False)
                elif event.key in (pg.K_RETURN,pg.K_KP_ENTER):
                    if len(self.picker['hex'])==6:self.set_color(self.picker['key'],'#'+self.picker['hex']);self.close_color()
                elif event.key==pg.K_BACKSPACE:self.picker['hex']=self.picker['hex'][:-1]
                elif event.unicode and all(c in '0123456789abcdefABCDEF' for c in event.unicode):
                    self.picker['hex']=(self.picker['hex']+event.unicode.upper())[-6:]
                    if len(self.picker['hex'])==6:self.change(self.picker['key'],'#'+self.picker['hex'],False)
            elif event.type==pg.MOUSEBUTTONDOWN and event.button==1:
                pos=a.canvas_pos(event.pos)
                for channel,y in enumerate((300,355,410)):
                    if pg.Rect(385,y-20,430,40).collidepoint(pos):
                        self.active=channel;self.set_channel(channel,pos[0]);return
                for rect,action in a.buttons:
                    if rect.collidepoint(pos):action();break
            elif event.type==pg.MOUSEMOTION and self.active is not None:self.set_channel(self.active,a.canvas_pos(event.pos)[0])
            elif event.type==pg.MOUSEBUTTONUP:self.active=None
            elif event.type==getattr(pg,'WINDOWFOCUSLOST',-1):self.active=None
            return
        if self.font_page:
            if event.type==pg.KEYDOWN and event.key==pg.K_ESCAPE:self.font_page=None
            elif event.type==pg.MOUSEWHEEL:self.font_offset=max(0,min(max(0,len(self.fonts)-10),self.font_offset-event.y*3))
            elif event.type==pg.MOUSEBUTTONDOWN and event.button==1:
                pos=a.canvas_pos(event.pos)
                for rect,action in a.buttons:
                    if rect.collidepoint(pos):action();break
            return
        if event.type==pg.MOUSEBUTTONDOWN and event.button==1:
            pos=a.canvas_pos(event.pos)
            if pg.Rect(240,622,355,36).collidepoint(pos):self.active='dim';self.change('background_dim',max(0,min(1,(pos[0]-250)/330)),False);return
        if event.type==pg.MOUSEMOTION and self.active=='dim':self.change('background_dim',max(0,min(1,(a.canvas_pos(event.pos)[0]-250)/330)),False);return
        if event.type==pg.MOUSEBUTTONUP and self.active=='dim':self.active=None;self.save();return
        if event.type==getattr(pg,'WINDOWFOCUSLOST',-1) and self.active=='dim':self.active=None;self.save();return
        if event.type==pg.KEYDOWN and event.key in (pg.K_ESCAPE,pg.K_s):a.close_settings()
        elif event.type==pg.MOUSEBUTTONDOWN and event.button==1:
            pos=a.canvas_pos(event.pos)
            for rect,action in a.buttons:
                if rect.collidepoint(pos):action();break

    def font_choice(self,name):
        self.a.settings.set('font_path','');self.change('font_family',name);self.font_page=None

    def page_fonts(self,delta):self.font_offset=max(0,min(max(0,len(self.fonts)-10),self.font_offset+delta))

    def draw(self):
        a=self.a;pg=a.pg;p=a.settings
        a.appearance.background();a.buttons=[];a.hits=[]
        if self.picker:self.draw_color();return
        if self.font_page:self.draw_fonts();return
        a.text('Settings',60,30,True)
        a.button('Audio & Motion',60,90,lambda:setattr(a.settings_panel,'tab','audio'),210)
        a.button('Appearance',285,90,lambda:None,190)
        a.button('Cards',490,90,lambda:setattr(a.settings_panel,'tab','cards'),150)
        a.button('Done',890,30,a.close_settings,145)
        pg.draw.rect(a.canvas,a.color('panel'),(55,150,590,530),border_radius=18)
        a.text('Color themes',80,166,small=True)
        for i,name in enumerate(THEMES):a.button(name,75+i*112,197,lambda name=name:self.select_theme(name),105)
        a.text('Font',80,265)
        name=Path(p['font_path']).name if p['font_path'] else p['font_family']
        a.button(name,200,250,lambda:setattr(self,'font_page',True),250)
        a.button('Load font...',465,250,lambda:self.choose_file('font'),155)
        a.text('Text size',80,318)
        a.button('-',200,305,lambda:self.change('font_size',p['font_size']-1),50)
        a.text(f"{p['font_size']} px",270,316)
        a.button('+',365,305,lambda:self.change('font_size',p['font_size']+1),50)
        a.text('Table',80,372)
        a.button(p['background_style'],200,360,lambda:self.cycle('background_style',['Felt','Gradient','Plain','Image']),220)
        a.button('Load image...',440,360,lambda:self.choose_file('image'),180)
        a.text('Card backs',80,430)
        a.button('Ornate' if p['card_back']=='cardback1' else 'Classic',230,415,lambda:self.cycle('card_back',['cardback1','cardback']),175)
        a.button('Shadows: On' if p['card_shadows'] else 'Shadows: Off',430,415,lambda:self.change('card_shadows',not p['card_shadows']),190)
        labels={'background':'Table color','foreground':'Text color','panel':'Panels','button':'Buttons','button_text':'Button text','accent':'Accent'}
        for n,key in enumerate(COLOR_KEYS):
            x=75+(n%3)*182;y=485+(n//3)*55
            a.button(labels[key],x,y,lambda key=key:self.open_color(key),172)
            pg.draw.rect(a.canvas,rgb(p[key]),(x+145,y+12,16,16),border_radius=3)
            pg.draw.rect(a.canvas,a.color('foreground'),(x+145,y+12,16,16),1,border_radius=3)
        a.text('Image tint',80,631,small=True)
        pg.draw.line(a.canvas,a.color('slot'),(250,640),(580,640),7)
        pg.draw.circle(a.canvas,a.color('accent'),(round(250+330*p['background_dim']),640),10)
        self.preview()
        a.button('Reset appearance',690,620,self.reset,345,safe=True)
        a.text('Live preview | Colors, fonts and backgrounds are saved automatically.',65,716,small=True)
        a.text(self.message or a.appearance.warning or 'Drop a .ttf/.otf font or an image here, or use the Load buttons.',65,755,small=True)

    def preview(self):
        a=self.a;pg=a.pg
        pg.draw.rect(a.canvas,a.color('panel'),(675,150,370,445),border_radius=18)
        a.text('Live table preview',700,176,True,max_width=310)
        a.text('Your cards. Your style.',700,227,small=True,max_width=315)
        a.button('Sample button',710,275,lambda:None,295)
        if a.appearance.surface is not None:
            a.canvas.blit(a.appearance.surface,(695,335),a.pg.Rect(390,280,330,175))
        pg.draw.rect(a.canvas,a.color('slot'),(695,335,330,175),1,border_radius=6)
        for n,key in enumerate(('ace_of_spades','queen_of_hearts',a.settings['card_back'])):
            if key not in self.preview_images:
                try:self.preview_images[key]=pg.transform.smoothscale(pg.image.load(str(a.assets/(key+'.png'))).convert_alpha(),(80,114))
                except (OSError,pg.error):self.preview_images[key]=None
            image=self.preview_images[key]
            if image is None:continue
            x=725+n*70;y=365+n*10
            if a.settings['card_shadows']:pg.draw.rect(a.canvas,(12,18,22),(x+5,y+7,80,114),border_radius=6)
            a.canvas.blit(image,(x,y))
            if n==1:pg.draw.rect(a.canvas,a.color('accent'),(x-3,y-3,86,120),3,border_radius=6)
        a.text('A highlighted card',710,530,color=a.color('accent'),max_width=300)

    def draw_color(self):
        a=self.a;pg=a.pg;p=self.picker
        # Recovery controls have fixed contrast even when the selected palette is unreadable.
        pg.draw.rect(a.canvas,(27,39,49),(210,150,680,510),border_radius=18)
        a.text('Edit '+p['key'].replace('_',' '),245,180,True,color=(245,245,245),max_width=600)
        values=rgb(a.settings[p['key']])
        pg.draw.rect(a.canvas,values,(260,245,95,200),border_radius=8)
        for channel,y in enumerate((300,355,410)):
            a.text(('Red','Green','Blue')[channel],270,y-15,color=(245,245,245))
            pg.draw.line(a.canvas,(115,130,140),(400,y),(800,y),8)
            pg.draw.circle(a.canvas,(245,215,130),(round(400+400*values[channel]/255),y),11)
            a.text(str(values[channel]),820,y-12,color=(245,245,245))
        a.text('Hex: #'+p['hex'],400,475,color=(245,245,245))
        a.text('Type 6 hex digits; Backspace edits. Enter applies.',245,530,small=True,color=(245,245,245),max_width=600)
        a.button('Cancel',245,585,lambda:self.close_color(False),150,safe=True)
        a.button('Apply',700,585,self.close_color,150,safe=True)

    def draw_fonts(self):
        a=self.a
        a.text('Choose a font',60,35,True)
        a.button('Back',890,30,lambda:setattr(self,'font_page',None),145,safe=True)
        a.text('Installed fonts; use Load font for your own TTF/OTF file.',65,105,small=True)
        for n,name in enumerate(self.fonts[self.font_offset:self.font_offset+10]):
            a.button(name,100,160+n*47,lambda name=name:self.font_choice(name),900)
        a.button('Previous',100,670,lambda:self.page_fonts(-10),170)
        a.button('Next',820,670,lambda:self.page_fonts(10),170)
        a.text(f'{self.font_offset+1} - {min(len(self.fonts),self.font_offset+10)} of {len(self.fonts)}',425,683,small=True)
