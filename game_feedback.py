"""Optional card audio and one-shot win celebrations; no extra dependencies."""
import json
import math
import os
from pathlib import Path
import random


from settings_menu import Preferences, default_settings_path


class CardSounds:
    def __init__(self, app, settings_path=None, sound_dir=None):
        self.a=app
        self.path=Path(settings_path) if settings_path is not None else default_settings_path()
        shared=getattr(app,'settings',None)
        self.preferences=shared if shared is not None and shared.path==self.path else Preferences(self.path)
        self.clips={}
        self.channels=[]
        self.queue=[]
        self.last={}
        sound_dir=Path(sound_dir) if sound_dir is not None else Path(__file__).resolve().parent/'sounds'
        pg=app.pg
        try:
            if not pg.mixer.get_init(): pg.mixer.init(frequency=44100,size=-16,channels=2,buffer=512)
            for name in ('deal','move'):
                try:
                    sound=pg.mixer.Sound(str(sound_dir/(name+'.wav')))
                    sound.set_volume(1.0)
                    self.clips[name]=sound
                except (OSError,pg.error): pass
            self.channels=[pg.mixer.Channel(0),pg.mixer.Channel(1)]
        except pg.error: pass
        self.available=bool(self.clips and self.channels)
        self.apply_volume()

    @property
    def enabled(self):return self.preferences['sound_enabled']

    @enabled.setter
    def enabled(self,value):self.preferences.set('sound_enabled',value)

    @property
    def volume(self):return self.preferences['volume']

    def apply_volume(self):
        for channel in self.channels:
            try:channel.set_volume(self.volume if self.enabled else 0)
            except self.a.pg.error:pass

    @property
    def label(self):
        if not self.available: return 'Sound: N/A'
        return 'Sound: On' if self.enabled else 'Sound: Off'

    def play(self, kind, now=None):
        if not self.enabled or not self.available or kind not in self.clips: return False
        now=self.a.pg.time.get_ticks() if now is None else now
        gap=max(20,int(75/self.preferences['deal_speed'])) if kind=='deal' else 75
        if now-self.last.get(kind,-100000)<gap: return False
        try:
            channel=self.channels[0 if kind=='deal' else 1]
            channel.set_volume(self.volume)
            channel.play(self.clips[kind])
            self.last[kind]=now
            return True
        except self.a.pg.error:
            self.available=False
            self.queue=[]
            return False

    def deal(self, count, now):
        if self.enabled and self.available:
            self.queue=[]
            self.queue=[(now+i*max(30,int(90/self.preferences['deal_speed'])),'deal') for i in range(min(6,max(1,count)))]

    def tick(self, now):
        if not self.enabled:
            self.queue=[]
            return
        due=[item for item in self.queue if item[0]<=now]
        self.queue=[item for item in self.queue if item[0]>now]
        # On a slow frame play only one cue, rather than a burst of overdue sounds.
        if due: self.play(due[-1][1],now)

    def stop(self):
        self.queue=[]
        for channel in self.channels:
            try: channel.stop()
            except self.a.pg.error: pass

    def toggle(self):
        self.enabled=not self.enabled
        self.stop()
        self.last={}
        self.apply_volume()
        self.preferences.save()


class GameFeedback:
    def __init__(self,app):
        self.a=app
        self.reset()

    def reset(self):
        self.previous={}
        self.quiet_once=False
        self.celebrated=False
        self.started=None
        self.title=''
        self.particles=[]
        self.paused=None
        self.a.sound.stop()

    def victory(self):
        a=self.a
        if not a.game: return None
        if getattr(a,'collection',None):return 'You won!' if a.collection.model.human_won else None
        if a.extra:
            m=a.extra.model
            if not a.extra.is_trick: return 'You won!' if m.won else None
            if m.phase!='match_end': return None
            if a.game=='Hearts': return 'You won the match!' if m.scores.index(min(m.scores))==0 else None
            return 'You and North won!' if m.scores[0]>m.scores[1] else None
        if not a.done: return None
        if a.game in ('Eleven Out','Pyramid 13'):
            return 'You cleared the cards!' if not any(a.board) else None
        if a.game=='Memory': return 'All pairs found!'
        if a.game=='Blackjack': return 'You won!' if a.round_won else None
        if a.game=='Poker Squares': return 'Grid complete!'
        if a.game=='Higher or Lower': return 'Deck complete!'
        return None

    def celebrate(self,title,now):
        self.celebrated=True
        self.started=now
        self.title=title
        rng=random.Random(2026)
        colors=((255,210,75),(99,235,168),(255,111,129),(112,184,255),(242,235,213))
        self.particles=[(rng.uniform(220,880),rng.uniform(220,400),rng.uniform(-200,200),
                         rng.uniform(-370,-110),rng.uniform(3,8),rng.uniform(0,6.28),
                         rng.choice(colors)) for _ in range(130)]

    def render(self,scene,now):
        a=self.a
        if not a.game:
            return
        if a.help or getattr(a,'settings_open',False):
            if self.paused is None:
                self.paused=now
                a.sound.stop()
            return
        if self.paused is not None:
            if self.started is not None: self.started+=now-self.paused
            self.paused=None
        current={s['token']:s for s in scene}
        if self.quiet_once:
            self.previous=current
            self.quiet_once=False
        # Purely visual hover, selection and dragging do not change the scene signature.
        incoming=[s for token,s in current.items() if token not in self.previous]
        moved=any(token in self.previous and
                  (s['rect']!=self.previous[token]['rect'] or s['hidden']!=self.previous[token]['hidden'])
                  for token,s in current.items())
        removed=any(token not in current and not s['hidden'] for token,s in self.previous.items())
        if incoming and (not self.previous or len(incoming)>6):
            a.sound.deal(len(incoming),now)
        elif moved or removed:
            a.sound.play('move',now)
        elif incoming:
            a.sound.play('deal',now)
        self.previous=current
        a.sound.tick(now)
        title=self.victory()
        if title and not self.celebrated: self.celebrate(title,now)
        elif not title:
            self.celebrated=False
            self.started=None
            self.particles=[]
        if self.started is not None and now-self.started<3600:
            self.paint(now)

    def paint(self,now):
        a=self.a
        elapsed=max(0,(now-self.started)/1000)
        previous_clip=a.canvas.get_clip()
        a.canvas.set_clip(a.pg.Rect(0,78,1100,650))
        if a.effects.enabled:
            for x,y,vx,vy,size,angle,color in self.particles:
                px=x+vx*elapsed
                py=y+vy*elapsed+165*elapsed*elapsed
                if not 80<py<720: continue
                width=max(2,int(size*abs(math.cos(angle+elapsed*7))))
                a.pg.draw.rect(a.canvas,color,(int(px),int(py),width,int(size*1.7)),border_radius=1)
        bounce=math.sin(elapsed*5)*5*math.exp(-elapsed) if a.effects.enabled else 0
        rect=a.pg.Rect(245,315+int(bounce),610,115)
        shadow=rect.move(5,7)
        a.pg.draw.rect(a.canvas,(9,35,34),shadow,border_radius=18)
        a.pg.draw.rect(a.canvas,a.color('panel'),rect,border_radius=18)
        a.pg.draw.rect(a.canvas,a.color('accent'),rect,3,border_radius=18)
        text=a.big.render(self.title,True,a.color('foreground'))
        a.canvas.blit(text,text.get_rect(center=(rect.centerx,rect.centery-12)))
        subtitle=a.small.render('Congratulations!   New deal / New match starts again.',True,a.color('muted'))
        a.canvas.blit(subtitle,subtitle.get_rect(center=(rect.centerx,rect.centery+27)))
        a.canvas.set_clip(previous_clip)
