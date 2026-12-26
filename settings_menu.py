"""Validated preferences and a mouse-operated settings screen."""
import json
import math
import os
from pathlib import Path

DEFAULTS={'sound_enabled':True,'effects_enabled':True,'volume':0.60,'deal_speed':1.0,'move_speed':1.0}


def default_settings_path():
    root=Path(os.environ.get('APPDATA',Path.home())) if os.name=='nt' else Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config'))
    return root/'jh_card_collection'/'settings.json'


class Preferences:
    def __init__(self,path=None):
        self.path=Path(path) if path is not None else default_settings_path()
        self.values=DEFAULTS.copy()
        self.error=''
        try:
            data=json.loads(self.path.read_text(encoding='utf-8'))
            if isinstance(data,dict):
                for key in DEFAULTS:
                    if key in data:self.set(key,data[key])
        except (OSError,ValueError,TypeError):pass

    def __getitem__(self,key):return self.values[key]

    def set(self,key,value):
        if key not in DEFAULTS:return
        if isinstance(DEFAULTS[key],bool):
            if isinstance(value,bool):self.values[key]=value
        elif type(value) in (float,int) and math.isfinite(value):
            low,high=(0.0,1.0) if key=='volume' else (0.25,3.0)
            self.values[key]=max(low,min(high,float(value)))

    def reset(self):self.values=DEFAULTS.copy()

    def save(self):
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            data={}
            try:
                old=json.loads(self.path.read_text(encoding='utf-8'))
                if isinstance(old,dict):data=old
            except (OSError,ValueError,TypeError):pass
            data.update(self.values)
            temp=self.path.with_name(self.path.name+'.tmp')
            temp.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')
            temp.replace(self.path)
            self.error=''
            return True
        except (OSError,ValueError):
            self.error='Changes work now, but could not be saved for the next launch.'
            return False


class SettingsMenu:
    tracks={'volume':(400,265,450),'deal_speed':(400,350,450),'move_speed':(400,435,450)}

    def __init__(self,app):
        self.a=app
        self.active=None
        self.message=''
        self.preview_image=None

    def fraction(self,key):
        value=self.a.settings[key]
        return value if key=='volume' else (value-.25)/2.75

    def adjust(self,key,x):
        left,_,width=self.tracks[key]
        fraction=max(0,min(1,(x-left)/width))
        value=round(fraction,2) if key=='volume' else round(.25+fraction*2.75,2)
        self.a.settings.set(key,value)
        if key=='volume':self.a.sound.apply_volume()

    def save(self):
        self.a.settings.save()
        self.message=self.a.settings.error or 'Settings saved.'

    def defaults(self):
        self.a.settings.reset()
        self.a.sound.apply_volume()
        self.a.effects.enabled=self.a.settings['effects_enabled']
        self.save()

    def test_sound(self):
        if not self.a.sound.enabled:self.message='Turn Sound on to hear the preview.'
        elif not self.a.sound.available:self.message='No audio device or sound files are available.'
        elif self.a.settings['volume']==0:self.message='Volume is at 0%. Raise it to hear the preview.'
        else:
            self.a.sound.last={}
            self.a.sound.play('deal')
            self.message='Playing a card sound at the selected volume.'

    def handle(self,event):
        a=self.a;pg=a.pg
        if event.type==pg.KEYDOWN:
            if event.key in (pg.K_ESCAPE,pg.K_s):a.close_settings()
        elif event.type==getattr(pg,'WINDOWFOCUSLOST',-1):
            if self.active:self.save()
            self.active=None
        elif event.type==pg.MOUSEBUTTONDOWN and event.button==1:
            pos=a.canvas_pos(event.pos)
            for key,(x,y,w) in self.tracks.items():
                if pg.Rect(x-15,y-20,w+30,40).collidepoint(pos):
                    self.active=key;self.adjust(key,pos[0]);return
            for rect,action in a.buttons:
                if rect.collidepoint(pos):action();break
        elif event.type==pg.MOUSEMOTION and self.active:
            self.adjust(self.active,a.canvas_pos(event.pos)[0])
        elif event.type==pg.MOUSEBUTTONUP and event.button==1 and self.active:
            self.adjust(self.active,a.canvas_pos(event.pos)[0])
            self.active=None;self.save()

    def draw(self):
        a=self.a;pg=a.pg
        a.canvas.fill((16,78,65));a.buttons=[];a.hits=[]
        a.text('Settings',60,35,True)
        a.button('Done',890,30,a.close_settings,145)
        pg.draw.rect(a.canvas,(23,58,61),(105,135,890,520),border_radius=18)
        a.button(a.sound.label,150,170,a.sound.toggle,180)
        a.button('Visual FX: On' if a.effects.enabled else 'Visual FX: Off',360,170,a.toggle_effects,195)
        a.button('Test sound',735,170,self.test_sound,190)
        labels={'volume':'Volume','deal_speed':'Dealing speed','move_speed':'Movement speed'}
        for key,(x,y,w) in self.tracks.items():
            value=a.settings[key];fraction=self.fraction(key)
            a.text(labels[key],150,y-12)
            text=f'{round(value*100)}%' if key=='volume' else f'{value:.2f}x'
            a.text(text,885,y-12,color=(255,220,120))
            pg.draw.line(a.canvas,(90,123,123),(x,y),(x+w,y),8)
            pg.draw.line(a.canvas,(100,216,168),(x,y),(x+int(w*fraction),y),8)
            pg.draw.circle(a.canvas,(248,223,149),(int(x+w*fraction),y),12)
            pg.draw.circle(a.canvas,(29,67,64),(int(x+w*fraction),y),5)
            if key=='volume':low,high='Silent','Full volume'
            else:low,high='Slow (0.25x)','Fast (3.00x)'
            a.text(low,x,y+23,small=True);a.text(high,x+w-110,y+23,small=True)
        a.text('Live timing preview',150,530)
        a.text('No cards in your game are changed.',150,560,small=True)
        # A self-contained preview uses artwork, not the game model or hit regions.
        if self.preview_image is None:
            try:self.preview_image=pg.image.load(str(a.assets/'ace_of_spades.png')).convert_alpha()
            except (OSError,pg.error):
                self.preview_image=pg.Surface((70,100));self.preview_image.fill((250,246,233))
                self.preview_image.blit(a.font.render('A',True,(25,30,40)),(8,10))
        now=pg.time.get_ticks()/1000
        interval=.22/a.settings['deal_speed']
        duration=.65/a.settings['move_speed']
        phase=now%(2*interval+duration+.5)
        for n in range(3):
            travel=max(0,min(1,(phase-n*interval)/duration))
            eased=1-(1-travel)**3
            x=540+(100+n*70)*eased
            y=515+math.sin(travel*math.pi)*-12
            image=pg.transform.smoothscale(self.preview_image,(56,80))
            a.canvas.blit(image,(x,y))
        a.button('Restore defaults',150,685,self.defaults,205)
        a.button('Done',790,685,a.close_settings,145)
        a.text(self.message or 'Drag a slider. Changes apply immediately and save when released.',120,750,small=True)
