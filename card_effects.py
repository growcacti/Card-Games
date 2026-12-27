"""Card motion, spring-like snapping and mouse dragging, independent of game rules."""
from dataclasses import dataclass
import math


@dataclass
class Flight:
    start: object
    end: object
    began: int
    duration: int
    spec: dict
    vanishing: bool = False
    delay: int = 0

    def progress(self, now):
        return max(0.0, min(1.0, (now-self.began-self.delay)/self.duration))

    def rect(self, now):
        t=self.progress(now)
        # Smooth deceleration: exact landing without overshoot or unstable physics.
        eased=1-(1-t)**3
        return tuple(a+(b-a)*eased for a,b in zip(self.start,self.end))


class CardEffects:
    def __init__(self, app):
        self.a=app
        self.enabled=True
        self.scene=[]
        self.previous={}
        self.flights={}
        self.departures=[]
        self.forced={}
        self.drag=None
        self.pointer=(0,0)
        self.drop_glow=None
        self.pulses=[]
        self.initial=True
        self.quiet_once=False
        self.flips={}
        self.now=0

    def reset(self):
        self.scene=[]
        self.previous={}
        self.flights={}
        self.departures=[]
        self.forced={}
        self.drag=None
        self.drop_glow=None
        self.pulses=[]
        self.initial=True
        self.quiet_once=False
        self.flips={}

    def toggle(self):
        self.enabled=not self.enabled
        self.flights.clear()
        self.departures.clear()
        self.pulses.clear()
        self.forced.clear()
        self.initial=False
        self.flips.clear()

    @property
    def busy(self):
        return bool(self.flights or self.departures or self.flips)

    def begin(self):
        self.scene=[]

    def record(self, card, rect, image_key, index, selected, hidden, clip=None):
        self.scene.append(dict(token=card.uid, card=card, rect=tuple(rect),
                               key=image_key, index=index, selected=selected, hidden=hidden, clip=tuple(clip) if clip is not None else None))

    def by_index(self, index):
        return next((s for s in reversed(self.scene) if s['index']==index),None)

    def origin(self, spec):
        a=self.a
        if not self.initial and spec['hidden']:
            return spec['rect']
        index=spec['index']
        if not self.initial and isinstance(index,tuple) and index[0]=='extra':
            key=index[1]
            if key[0]=='foundation' or key[:2]==('source','waste'):
                return spec['rect']
        if getattr(a,'collection',None) and not self.initial and index is None:
            m=a.collection.model;p=getattr(m,'last_actor',1)
            x,y=((510,620),(70,360),(450,360),(800,360))[p]
            return x,y,spec['rect'][2],spec['rect'][3]
        if a.extra and a.extra.is_trick:
            for p,c in a.extra.model.trick:
                if c.uid==spec['token']:
                    x,y=((490,620),(60,338),(700,225),(840,338))[p]
                    return x,y,spec['rect'][2],spec['rect'][3]
            return (700,225,spec['rect'][2],spec['rect'][3])
        if a.game=='Poker Squares': return (825,270,84,120)
        if a.game=='Memory': return (500,300,84,120)
        if a.extra and a.extra.name=='Spider (1 suit)': return (400,150,84,112)
        return (35,185,spec['rect'][2],spec['rect'][3])

    def live_tokens(self):
        """Covered pile tops stay in the game and must not fly to a discard pile."""
        a=self.a
        cards=[]
        if getattr(a,"collection",None):
            cards=a.collection.model.live_cards()
        elif a.extra:
            m=a.extra.model
            if a.extra.is_trick:
                cards=[c for hand in m.hands for c in hand]+[c for _,c in m.trick]
            else:
                cards=m.stock+m.waste+[c for col in m.cols for c in col]
                cards += [c for c in m.cells if c]+[c for pile in m.foundations.values() for c in pile]
        else:
            cards=list(a.deck.cards)
            if a.game in ('Eleven Out','Pyramid 13','Memory','Poker Squares'):
                cards += [c for c in a.board if c]
            if a.game=='Pyramid 13': cards += a.waste
            if a.game=='Blackjack': cards += a.player+a.dealer
            if a.game in ('Poker Squares','Higher or Lower') and a.current: cards.append(a.current)
            if a.game=='Higher or Lower' and a.previous: cards.append(a.previous)
        return {c.uid for c in cards}

    def sink(self, spec):
        a=self.a
        if a.extra and a.extra.is_trick:
            m=a.extra.model
            if any(c.uid==spec['token'] for _,c in m.last_trick):
                x,y=((510,690),(65,340),(700,225),(855,340))[m.turn]
                return x,y,28,39
        x,y,w,h=spec['rect']
        return (1025,110,max(10,w*0.35),max(15,h*0.35))

    def painted_rect(self, spec, now=None):
        flight=self.flights.get(spec['token'])
        return flight.rect(self.now if now is None else now) if flight else spec['rect']

    def start_drag(self, specs, pointer):
        if not specs: return
        self.pointer=pointer
        self.a.sound.play('move')
        lead=specs[0]['rect']
        self.drag=dict(specs=[dict(s) for s in specs], anchor=pointer,
                       offset=(pointer[0]-lead[0],pointer[1]-lead[1]))
        for s in specs: self.flights.pop(s['token'],None)

    def drag_rects(self):
        if not self.drag: return []
        x=self.pointer[0]-self.drag['offset'][0]
        y=self.pointer[1]-self.drag['offset'][1]
        first=self.drag['specs'][0]['rect']
        return [(s,(x+s['rect'][0]-first[0],y+s['rect'][1]-first[1],s['rect'][2],s['rect'][3]))
                for s in self.drag['specs']]

    def finish_drag(self):
        # The rule model is already committed (or unchanged for an invalid drop).
        # Seed the next frame from the exact mouse position, avoiding a visible jump.
        for spec,rect in self.drag_rects(): self.forced[spec['token']]=rect
        self.drag=None
        self.drop_glow=None

    def cancel_drag(self):
        self.finish_drag()

    def pulse(self, rect, good=True):
        if self.enabled: self.pulses.append((tuple(rect),self.a.pg.time.get_ticks(),good))

    def draw_card(self,spec,rect,alpha=255,lift=False,glow=False,respect_clip=True):
        a=self.a
        x,y,w,h=rect
        flip=self.flips.get(spec['token']) if not lift else None
        if flip:
            began,old,duration=flip
            t=max(0,min(1,(self.now-began)/duration))
            if t<0.5: spec=old
            slim=max(.03,abs(math.cos(math.pi*t)))
            x+=w*(1-slim)/2
            w*=slim
        if w<1 or h<1: return
        old_clip=a.canvas.get_clip()
        if respect_clip and not lift and spec.get('clip') is not None:a.canvas.set_clip(spec['clip'])
        # Small diffuse shadow makes the picked-up stack visibly float over the felt.
        shadow=a.pg.Surface((int(w)+20,int(h)+20),a.pg.SRCALPHA)
        for margin,opacity in ((9,12),(6,19),(3,30)):
            a.pg.draw.rect(shadow,(0,0,0,int(opacity*alpha/255)),
                           (10-margin,10-margin,int(w)+2*margin,int(h)+2*margin),border_radius=8)
        if a.settings['card_shadows']:a.canvas.blit(shadow,(x+3,y+5 if lift else y+1))
        image=a.pg.transform.smoothscale(a.images[spec['key']],(max(1,int(w)),max(1,int(h))))
        if alpha!=255:
            image=image.copy();image.set_alpha(alpha)
        a.canvas.blit(image,(x,y))
        if spec['selected'] or glow:
            a.pg.draw.rect(a.canvas,a.color('accent'),a.pg.Rect(x,y,w,h).inflate(4,4),3,border_radius=5)
        a.canvas.set_clip(old_clip)

    def render(self, now=None):
        a=self.a
        now=a.pg.time.get_ticks() if now is None else now
        self.now=now
        current={s['token']:s for s in self.scene}
        if a.help or getattr(a,'settings_open',False) or not a.game:
            self.previous={}
            self.flights.clear();self.departures.clear();self.flips.clear()
            return
        if self.quiet_once:
            self.previous=current
            self.flights.clear();self.departures.clear();self.forced.clear();self.flips.clear()
            self.quiet_once=False
            self.initial=False
        moving={s['token'] for s in self.drag['specs']} if self.drag else set()
        if self.enabled:
            for n,spec in enumerate(self.scene):
                token=spec['token']
                if token in moving: continue
                old=self.previous.get(token)
                forced=self.forced.pop(token,None)
                played=(a.extra and a.extra.is_trick and
                        any(card.uid==token for _,card in a.extra.model.trick))
                from_stock=old is not None and old['index']==('extra',('stock',))
                dealing=forced is None and not played and (old is None or from_stock)
                speed=a.settings['deal_speed'] if dealing else a.settings['move_speed']
                if old and old['hidden']!=spec['hidden']:
                    self.flips[token]=(now,old,max(40,int(300/speed)))
                changed=old is not None and old['rect']!=spec['rect']
                if forced is not None or changed or old is None:
                    start=forced if forced is not None else self.painted_rect(old,now) if old else self.origin(spec)
                    delay=int(min(n*15,250)/a.settings['deal_speed']) if self.initial else 0
                    if tuple(start)!=spec['rect']:
                        duration=max(35,int((230 if forced is not None else 300)/speed))
                        self.flights[token]=Flight(start,spec['rect'],now,duration,spec,delay=delay)
                        self.flights[token].unclipped=forced is not None or (old is not None and old.get('clip')!=spec.get('clip'))
                elif token in self.flights:
                    self.flights[token].spec=spec
            live=self.live_tokens()
            for token,old in self.previous.items():
                if token not in current:
                    flight=self.flights.pop(token,None)
                    start=self.forced.pop(token,None) or (flight.rect(now) if flight else old['rect'])
                    # A face-down pile placeholder changing its top card should not fly away.
                    if not old['hidden'] and token not in live:
                        self.departures.append(Flight(start,self.sink(old),now,max(35,int(260/a.settings['move_speed'])),old,True))
        else:
            self.flights.clear();self.departures.clear();self.forced.clear();self.flips.clear()
        self.flips={t:f for t,f in self.flips.items() if now-f[0]<f[2] and t in current}
        self.initial=False
        self.previous=current
        self.flights={t:f for t,f in self.flights.items() if f.progress(now)<1 and t in current}
        self.departures=[f for f in self.departures if f.progress(now)<1]
        # Paint still cards first, then traveling cards, then the lifted mouse stack.
        for s in self.scene:
            if s['token'] not in moving and s['token'] not in self.flights:
                self.draw_card(s,s['rect'])
        for token,f in self.flights.items():
            if token not in moving:
                self.draw_card(current[token],f.rect(now),respect_clip=not getattr(f,'unclipped',False))
                if f.progress(now)>.96:
                    self.pulses.append((f.end,now,True))
        for f in self.departures:
            self.draw_card(f.spec,f.rect(now),alpha=int(255*(1-f.progress(now))),respect_clip=False)
        if self.drop_glow:
            rect,good=self.drop_glow
            color=(108,245,161) if good else (255,110,100)
            a.pg.draw.rect(a.canvas,color,a.pg.Rect(rect).inflate(8,8),4,border_radius=8)
        self.pulses=[p for p in self.pulses if now-p[1]<320]
        for rect,began,good in self.pulses:
            t=(now-began)/320
            x,y,w,h=rect
            layer=a.pg.Surface((int(w)+42,int(h)+42),a.pg.SRCALPHA)
            color=(100,244,160,int(140*(1-t))) if good else (255,100,90,int(140*(1-t)))
            a.pg.draw.rect(layer,color,(21-int(t*12),21-int(t*12),int(w+t*24),int(h+t*24)),3,border_radius=9)
            a.canvas.blit(layer,(x-21,y-21))
        for spec,rect in self.drag_rects(): self.draw_card(spec,rect,lift=True,glow=True)


class DragController:
    """Input starts as a click; movement beyond six canvas pixels lifts the card."""
    def __init__(self, app):
        self.a=app
        self.pending=None
        self.active=False
        self.source=None
        self.hover=None

    @property
    def engaged(self): return self.pending is not None or self.active

    def reset(self):
        self.pending=None
        self.active=False
        self.source=None
        self.hover=None
        self.a.effects.drag=None
        self.a.effects.drop_glow=None

    def hit(self,pos):
        return next(((rect,index) for rect,index in reversed(self.a.hits) if rect.collidepoint(pos)),None)

    def source_for(self,index):
        a=self.a
        if getattr(a,"collection",None) and isinstance(index,tuple) and index[0]=="collection":
            v=a.collection;m=v.model
            keys=v.selected if index[1] in v.selected else {index[1]}
            cards=[c for c in m.hands[v.visible_hand()] if c.uid in keys]
            if any(action.cards and set(action.cards)==keys for action in v.choices()):return ("collection",None,cards)
            return None
        if a.extra and isinstance(index,tuple) and index[0]=='extra':
            key=index[1]
            m=a.extra.model
            if not a.extra.is_trick:
                if key[0]=='tableau': source=('col',key[1],key[2])
                elif key[0]=='source': source=key[1:]
                elif key[0]=='foundation': source=('foundation',key[1],0)
                else: return None
                cards=m.source_cards(source)
                if cards and not m.won: return ('solitaire',source,cards)
            elif key[0]=='hand' and m.phase=='play' and m.turn==0 and key[1] in m.legal_indices(0):
                return ('trick',key[1],[m.hands[0][key[1]]])
        if a.game=='Poker Squares' and index==('poker_next',) and not a.done:
            return ('poker',None,[a.current])
        if a.game=='Eleven Out' and isinstance(index,int) and not a.done and a.board[index]:
            return ('eleven',index,[a.board[index]])
        if a.game=='Pyramid 13' and isinstance(index,int) and not a.done and a.exposed(index):
            return ('pyramid',index,[a.pyramid_card(index)])
        return None

    def down(self,pos):
        a=self.a
        if a.effects.busy or a.help: return False
        hit=self.hit(pos)
        if hit:
            _,index=hit
            self.pending=dict(pos=pos,index=index,source=self.source_for(index))
            return True
        return False

    def motion(self,pos):
        a=self.a
        if self.pending and not self.active:
            dx,dy=pos[0]-self.pending['pos'][0],pos[1]-self.pending['pos'][1]
            if dx*dx+dy*dy>=36 and self.pending['source']:
                self.source=self.pending['source']
                cards=self.source[2]
                specs=[]
                for card in cards:
                    spec=next((s for s in a.effects.scene if s['token']==card.uid),None)
                    if spec is None: return
                    specs.append(spec)
                a.effects.start_drag(specs,self.pending['pos'])
                self.active=True
                if a.extra and not a.extra.is_trick: a.extra.clear()
        if self.active:
            a.effects.pointer=pos
            self.hover=self.target(pos)
            a.effects.drop_glow=(self.hover[1],self.hover[2]) if self.hover else None

    def solitaire_targets(self):
        a=self.a
        if hasattr(a.extra,'drop_zones'):return a.extra.drop_zones
        m=a.extra.model
        result=[]
        for rect,index in a.hits:
            if not isinstance(index,tuple) or index[0]!='extra': continue
            key=index[1]
            if key[0]=='dest' and key[1] in ('col','foundation','cell'):
                dest=key[1:]
                zone=rect.copy()
                if dest[0]=='col': zone.height=720-zone.top
                result.append((dest,zone))
        return result

    def target(self,pos):
        a=self.a
        kind,source,cards=self.source
        drag=a.effects.drag_rects()
        center=(drag[0][1][0]+drag[0][1][2]/2,drag[0][1][1]+drag[0][1][3]/2)
        if kind=='solitaire':
            targets=self.solitaire_targets()
            for point in (pos,center):
                inside=[(dest,r) for dest,r in targets if r.collidepoint(point)]
                if not inside:
                    inside=[(dest,r) for dest,r in targets if r.inflate(26,26).collidepoint(point)]
                if inside:
                    dest,r=min(inside,key=lambda dr: abs(dr[1].centerx-point[0]))
                    return dest,r,a.extra.model.can_move(source,dest)
        elif kind in ('trick','collection'):
            rect=a.pg.Rect(300,265,440,275)
            if rect.collidepoint(pos) or rect.collidepoint(center): return 'table',rect,True
        elif kind=='poker':
            for point in (pos,center):
                for i in range(25):
                    rect=a.layout.poker_rect(i).clip(a.layout.view)
                    if rect.collidepoint(point): return i,rect,a.board[i] is None
        elif kind in ('eleven','pyramid'):
            for rect,index in reversed(a.hits):
                if not isinstance(index,int) or index==source: continue
                if rect.collidepoint(pos) or rect.collidepoint(center):
                    if kind=='eleven':
                        target=a.board[index]
                        good=target and target.rank<=10 and cards[0].rank<=10 and target.rank+cards[0].rank==11
                    else:
                        good=a.exposed(index) and cards[0].rank+a.pyramid_card(index).rank==13
                    return index,rect,bool(good)
        return None

    def up(self,pos):
        a=self.a
        if not self.pending and not self.active: return False
        if not self.active:
            pending=self.pending
            self.pending=None
            # An ordinary click still uses the existing game-specific selection logic.
            hit=self.hit(pos)
            if hit and hit[1]==pending['index']: a.select(pending['index'])
            return True
        self.motion(pos)
        target=self.hover
        kind,source,cards=self.source
        accepted=False
        if target and target[2]:
            dest,rect,_=target
            if kind=='solitaire':
                accepted=a.extra.model.move(source,dest)
                if accepted:a.extra.reveal_destination(dest)
            elif kind=='collection':
                accepted=a.collection.drop(cards)
            elif kind=='trick':
                accepted=a.extra.model.play(source)
                a.extra.last_ai=a.pg.time.get_ticks()
            elif kind=='poker':
                a.select(dest); accepted=True
            elif kind=='eleven':
                a.selected=[source,dest];a.remove();accepted=True
            elif kind=='pyramid':
                a.selected=[source,dest];a.pyramid_remove();accepted=True
            if accepted: a.effects.pulse(rect)
        if not accepted:
            a.sound.play('move')
            message='Drop on a legal destination. Card returned to its original position.'
            if getattr(a,'collection',None):a.collection.model.message=message
            elif a.extra: a.extra.model.message=message
            else: a.message=message
            for _,rect in a.effects.drag_rects(): a.effects.pulse(rect,False)
        a.effects.finish_drag()
        if a.extra and not a.extra.is_trick: a.extra.clear()
        self.pending=None
        self.active=False
        self.source=None
        self.hover=None
        return True

    def cancel(self):
        if self.active: self.a.effects.cancel_drag()
        self.pending=None
        self.active=False
        self.source=None
        self.hover=None
