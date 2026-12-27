"""Versioned JSON checkpoints. Only cards and plain data are read from disk."""
import json
import math
import os
from pathlib import Path
import random
import tempfile
from datetime import datetime, timezone

VERSION=1
MAX_BYTES=32*1024*1024
COMMON=('round_won','done','message','selected','history','score','streak','best','attempts')
SPECIFIC={
    'Eleven Out':('board',), 'Pyramid 13':('board','waste'),
    'Poker Squares':('board','current'), 'Memory':('board','matched','revealed'),
    'Blackjack':('player','dealer'), 'Higher or Lower':('current','previous')}
EXTRA_UI=('selected','hint_dest','bid_value')
COLLECTION_UI=('selected','action_page','pile_page')
OPTIONAL_MODEL={'last_actor','trick_winner','exchanges','exchange_index'}
PHASES={'play','bid','pass','trick_end','hand_end','match_end','exchange','discard','offer','peg','attack','defend'}


class InvalidSave(ValueError):pass


class CardData:
    """A card table preserves unique identities, including duplicate Spider ranks."""
    def __init__(self,card_type,cards=None):
        self.card_type=card_type;self.cards={};self.decoded={}
        if cards is not None:
            if not isinstance(cards,dict) or len(cards)>20000:raise InvalidSave('Invalid card table')
            for key,value in cards.items():
                if not isinstance(value,list) or len(value)!=2:raise InvalidSave('Invalid card')
                rank,suit=value
                if not key.isdigit() or len(key)>16 or type(rank)!=int or not 1<=rank<=13 or suit not in ('clubs','diamonds','hearts','spades'):raise InvalidSave('Invalid card')
                uid=int(key)
                if uid in self.decoded:raise InvalidSave('Duplicate card identity')
                self.decoded[uid]=card_type(rank,suit,uid=uid)
    def encode(self,value,depth=0):
        if depth>80:raise InvalidSave('Save nesting too deep')
        if isinstance(value,self.card_type):
            key=str(value.uid);entry=[value.rank,value.suit]
            if key in self.cards and self.cards[key]!=entry:raise InvalidSave('Conflicting card identity')
            self.cards[key]=entry;return {'card':value.uid}
        if value is None or type(value) in (bool,int,str):return value
        if type(value)==float and math.isfinite(value):return value
        if isinstance(value,(list,tuple,set)):
            values=list(value)
            if isinstance(value,set):values.sort(key=repr)
            return {'type':'tuple' if isinstance(value,tuple) else 'set' if isinstance(value,set) else 'list',
                    'items':[self.encode(v,depth+1) for v in values]}
        if isinstance(value,dict):return {'type':'dict','items':[[self.encode(k,depth+1),self.encode(v,depth+1)] for k,v in sorted(value.items(),key=lambda pair:repr(pair[0]))]}
        raise InvalidSave('Unsupported save value')
    def decode(self,value,depth=0):
        if depth>80:raise InvalidSave('Save nesting too deep')
        if value is None or type(value) in (bool,int,str):return value
        if type(value)==float and math.isfinite(value):return value
        if not isinstance(value,dict):raise InvalidSave('Invalid save data')
        if set(value)=={'card'}:
            uid=value['card']
            if type(uid)!=int or uid not in self.decoded:raise InvalidSave('Missing card')
            return self.decoded[uid]
        if set(value)!={'type','items'} or not isinstance(value['items'],list):raise InvalidSave('Invalid container')
        tag=value['type'];items=value['items']
        if tag=='dict':
            if any(not isinstance(pair,list) or len(pair)!=2 for pair in items):raise InvalidSave('Invalid mapping')
            return {self.decode(k,depth+1):self.decode(v,depth+1) for k,v in items}
        decoded=[self.decode(v,depth+1) for v in items]
        if tag=='list':return decoded
        if tag=='tuple':return tuple(decoded)
        if tag=='set':return set(decoded)
        raise InvalidSave('Unknown container')


def model_state(model):return {k:v for k,v in vars(model).items() if k!='deck_factory'}


def snapshot(app):
    from card_games import Card
    if not app.game:return None
    fields=COMMON+SPECIFIC.get(app.game,())
    state={'app':{key:getattr(app,key) for key in fields},'deck':app.deck.cards,
           'offset':app.layout.offset,'random':random.getstate()}
    if app.extra:
        state['model']=model_state(app.extra.model)
        state['ui']={k:getattr(app.extra,k) for k in EXTRA_UI};state['family']='extra'
    elif app.collection:
        state['model']=model_state(app.collection.model)
        state['ui']={k:getattr(app.collection,k) for k in COLLECTION_UI};state['family']='collection'
    else:state['family']='basic'
    if app.game=='Memory':
        now=app.settings_started if app.settings_open and app.settings_started is not None else app.pg.time.get_ticks()
        state['memory_remaining']=max(0,min(1000,app.hide_at-now)) if len(app.revealed)==2 else 0
    codec=CardData(Card);packed=codec.encode(state)
    return {'game':app.game,'state':packed,'cards':codec.cards}


def _plain_fields(saved,template,optional=()):
    if not isinstance(saved,dict) or set(template)-set(saved) or set(saved)-set(template)-set(optional):raise InvalidSave('Missing or unknown state fields')
    for key,value in saved.items():
        if not isinstance(key,str) or key.startswith('_'):raise InvalidSave('Invalid field name')
        sample=template.get(key)
        if sample is None:continue
        if type(sample) in (str,bool,int,float):
            if type(sample)==float and type(value) in (int,float):continue
            if type(value)!=type(sample):raise InvalidSave('Invalid field type')
        elif isinstance(sample,(list,tuple,set,dict)) and type(value)!=type(sample):raise InvalidSave('Invalid field type')


def prepare(app,entry):
    """Build a detached candidate; a failed load leaves the running table intact."""
    from card_games import Card,Deck,RULES
    from extra_games import EXTRA_RULES,ExtraView
    from collection_view import COLLECTION_RULES,CollectionView
    if not isinstance(entry,dict) or set(entry)!={'game','state','cards'} or entry['game'] not in RULES:raise InvalidSave('Unknown game')
    name=entry['game'];codec=CardData(Card,entry['cards']);data=codec.decode(entry['state'])
    family='extra' if name in EXTRA_RULES else 'collection' if name in COLLECTION_RULES else 'basic'
    required={'app','deck','offset','random','family'}|({'model','ui'} if family!='basic' else set())|({'memory_remaining'} if name=='Memory' else set())
    if not isinstance(data,dict) or set(data)!=required or data['family']!=family:raise InvalidSave('Wrong game format')
    fields=COMMON+SPECIFIC.get(name,())
    if not isinstance(data['app'],dict) or set(data['app'])!=set(fields):raise InvalidSave('Missing game state')
    for key in ('round_won','done'):
        if type(data['app'][key])!=bool:raise InvalidSave('Invalid result flag')
    for key in ('score','streak','best','attempts'):
        if type(data['app'][key])!=int:raise InvalidSave('Invalid score')
    if not isinstance(data['app']['message'],str) or not isinstance(data['app']['history'],list) or not isinstance(data['app']['selected'],list):raise InvalidSave('Invalid game controls')
    def cardlist(values,empty=False):
        if not isinstance(values,list) or len(values)>104 or any(not isinstance(c,Card) and not(empty and c is None) for c in values):raise InvalidSave('Invalid card pile')
    cardlist(data['deck'])
    if type(data['offset']) not in (int,float) or not 0<=data['offset']<=100000:raise InvalidSave('Invalid scroll position')
    rng=random.Random();rng.setstate(data['random'])
    view=None
    if family!='basic':
        view=ExtraView(app,name,Card,Deck) if family=='extra' else CollectionView(app,name,lambda:Deck().cards)
        template=model_state(view.model);_plain_fields(data['model'],template,OPTIONAL_MODEL)
        _plain_fields(data['ui'],{k:getattr(view,k) for k in (EXTRA_UI if family=='extra' else COLLECTION_UI)})
        # Methods and constructors are never loaded from disk.
        for key in data['model']:
            if callable(getattr(type(view.model),key,None)):raise InvalidSave('Invalid model field')
        for key in ('stock','waste','discard','table'):
            if key in data['model']:cardlist(data['model'][key])
        m=data['model']
        if 'hands' in m:
            count=4 if name in ('Hearts','Spades') else view.model.players
            if not isinstance(m['hands'],list) or len(m['hands'])!=count:raise InvalidSave('Invalid player hands')
            for hand in m['hands']:cardlist(hand)
            if type(m['turn'])!=int or not 0<=m['turn']<count or m['phase'] not in PHASES:raise InvalidSave('Invalid turn')
        if 'cols' in m:
            expected=10 if name=='Spider (1 suit)' else 8 if name=='FreeCell' else 7
            if len(m['cols'])!=expected or len(m['hidden'])!=expected:raise InvalidSave('Invalid tableau')
            for col,h in zip(m['cols'],m['hidden']):
                cardlist(col)
                if type(h)!=int or not 0<=h<=max(0,len(col)-1):raise InvalidSave('Invalid hidden cards')
        for key in ('melds','books','kept','declared','proofs'):
            if key in m:
                if not isinstance(m[key],list):raise InvalidSave('Invalid card groups')
                for pile in m[key]:cardlist(pile)
        for key in ('trick','last_trick'):
            if key in m:
                if not isinstance(m[key],list) or len(m[key])>4:raise InvalidSave('Invalid trick')
                for pair in m[key]:
                    if not isinstance(pair,tuple) or len(pair)!=2 or type(pair[0])!=int or not 0<=pair[0]<len(m['hands']) or not isinstance(pair[1],Card):raise InvalidSave('Invalid played card')
        if 'pairs' in m:
            if not isinstance(m['pairs'],list) or len(m['pairs'])>6:raise InvalidSave('Invalid attacks')
            for pair in m['pairs']:
                if not isinstance(pair,list) or len(pair)!=2 or not isinstance(pair[0],Card) or (pair[1] is not None and not isinstance(pair[1],Card)):raise InvalidSave('Invalid defense')
        if 'foundations' in m:
            if not isinstance(m['foundations'],dict) or set(m['foundations'])!={'clubs','diamonds','hearts','spades'}:raise InvalidSave('Invalid foundations')
            for pile in m['foundations'].values():cardlist(pile)
            if not isinstance(m['cells'],list) or len(m['cells'])!=4:raise InvalidSave('Invalid free cells')
            cardlist(m['cells'],True)
        if 'scores' in m and (not isinstance(m['scores'],list) or not m['scores'] or any(type(n)!=int for n in m['scores'])):raise InvalidSave('Invalid match score')
        if 'bids' in m and (len(m['bids'])!=len(m['hands']) or any(n is not None and type(n)!=int for n in m['bids'])):raise InvalidSave('Invalid bids')
        view.model.__dict__.update(m)
        view.__dict__.update(data['ui']);view.last_ai=app.pg.time.get_ticks()
        if family=='collection':view.cache=None
    else:
        state=data['app']
        if 'board' in state:
            cardlist(state['board'],True)
            if len(state['board'])!={'Eleven Out':9,'Pyramid 13':28,'Poker Squares':25,'Memory':24}[name]:raise InvalidSave('Invalid board')
            if any(type(i)!=int or not 0<=i<(29 if name=='Pyramid 13' else len(state['board'])) for i in state['selected']):raise InvalidSave('Invalid selection')
        for key in ('waste','player','dealer'):
            if key in state:cardlist(state[key])
        for key in ('current','previous'):
            if key in state and state[key] is not None and not isinstance(state[key],Card):raise InvalidSave('Invalid current card')
        if name=='Memory':
            if not isinstance(state['matched'],set) or not isinstance(state['revealed'],list) or len(state['revealed'])>2 or any(type(i)!=int or not 0<=i<24 for i in list(state['matched'])+state['revealed']):raise InvalidSave('Invalid memory cards')
            if type(data['memory_remaining'])!=int or not 0<=data['memory_remaining']<=1000:raise InvalidSave('Invalid memory timer')
    return name,data,view,max(codec.decoded,default=-1)


class GameSaves:
    def __init__(self,app,path=None):
        self.a=app;self.path=Path(path) if path else app.settings.path.with_name('saved_games.json')
        self.backup=self.path.with_name(self.path.stem+'.backup.json')
        self.games={};self.last_game=None;self.notice='';self.last_good=None;self.last_poll=0;self.last_error=0;self.written_game=None;self.failed_game=None
        self.read()
    def read(self):
        from card_games import RULES
        exists=False
        for path in (self.path,self.backup):
            try:
                if not path.exists():continue
                exists=True
                if path.stat().st_size>MAX_BYTES:raise InvalidSave('Save too large')
                raw=path.read_text(encoding='utf-8');data=json.loads(raw)
                if not isinstance(data,dict) or data.get('version')!=VERSION or not isinstance(data.get('games'),dict):raise InvalidSave('Unsupported save format')
                games=data['games']
                if len(games)>len(RULES) or any(name not in RULES or not isinstance(slot,dict) or slot.get('game')!=name for name,slot in games.items()):raise InvalidSave('Invalid saved games')
                self.games=games;self.last_game=data.get('last_game')
                if self.last_game not in games:self.last_game=next(reversed(games),None)
                self.last_good=raw;self.written_game=self.last_game
                if path==self.backup:self.notice='Recovered your previous automatic save.'
                return
            except (OSError,ValueError,TypeError,RecursionError):continue
        if exists:self.notice='Saved games could not be read. You can still start a new game.'
    def _write(self,path,text):
        temp=None
        try:
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,prefix=path.name+'.',suffix='.tmp',delete=False) as stream:
                temp=Path(stream.name);stream.write(text);stream.flush();os.fsync(stream.fileno())
            os.replace(temp,path)
        finally:
            if temp is not None and temp.exists():temp.unlink()
    def checkpoint(self,force=False):
        a=self.a;now=a.pg.time.get_ticks()
        if not a.game:return True
        if not force and now-self.last_poll<250:return True
        self.last_poll=now
        if self.notice.startswith('Could not save') and not force and now-self.last_error<5000:return False
        try:
            entry=snapshot(a)
            if self.games.get(a.game)==entry and self.written_game==a.game:return True
            games=dict(self.games);games[a.game]=entry
            document={'version':VERSION,'last_game':a.game,'saved_at':datetime.now(timezone.utc).isoformat(),'games':games}
            text=json.dumps(document,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n'
            if len(text.encode('utf-8'))>MAX_BYTES:raise InvalidSave('Save too large')
            self.path.parent.mkdir(parents=True,exist_ok=True)
            if self.last_good is not None:self._write(self.backup,self.last_good)
            self._write(self.path,text)
            self.games=games;self.last_game=a.game;self.last_good=text;self.written_game=a.game;self.notice=''
            return True
        except (OSError,ValueError,TypeError,RecursionError):
            self.notice='Could not save progress. Check that your configuration folder is writable.';self.last_error=now;return False
    def resume(self,name=None):
        from card_games import Deck,reserve_card_ids
        name=name or self.last_game
        if name not in self.games:return False
        a=self.a;previous_rng=random.getstate()
        try:
            loaded_name,data,view,max_uid=prepare(a,self.games[name])
        except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError):
            random.setstate(previous_rng);self.failed_game=name;self.notice='Could not restore this save. Use Start new above to begin a fresh game.';return False
        random.setstate(previous_rng)
        if a.game and not self.checkpoint(force=True):return False
        a.drag.reset();a.effects.reset();a.feedback.reset();a.layout.reset()
        a.game=loaded_name;a.help=False;a.settings_open=False;a.settings_started=None
        for key,value in data['app'].items():setattr(a,key,value)
        a.deck=Deck();a.deck.cards=data['deck']
        a.extra=view if data['family']=='extra' else None;a.collection=view if data['family']=='collection' else None
        a.layout.offset=data['offset'];a.settings_panel.active=None
        if loaded_name=='Memory':a.hide_at=a.pg.time.get_ticks()+data['memory_remaining']
        reserve_card_ids(max_uid);random.setstate(data['random'])
        a.effects.initial=False;a.effects.quiet_once=True;a.feedback.quiet_once=True
        # A saved result stays readable without replaying its celebration on every launch.
        a.feedback.celebrated=bool(a.feedback.victory())
        self.last_game=loaded_name;self.failed_game=None;self.notice='';self.last_poll=0
        return True
