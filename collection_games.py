"""Ordinary-deck practice games. Rules and computer decisions share legal actions."""
from dataclasses import dataclass
from itertools import combinations
from collections import Counter
import random

SUITS=('clubs','diamonds','hearts','spades')
BIG_SUITS=('diamonds','clubs','hearts','spades')
NAMES=('You','West','North','East')
def high(c):return 14 if c.rank==1 else c.rank
def points(c):return min(c.rank,10)
def order(hand):hand.sort(key=lambda c:(SUITS.index(c.suit),high(c)))
def ids(cards):return tuple(sorted(c.uid for c in cards))
def subset(hand,keys):return [c for c in hand if c.uid in keys]

@dataclass(frozen=True)
class Action:
    label:str
    kind:str
    value:object=None
    cards:tuple=()

def move(label,kind,cards=(),value=None):return Action(label,kind,value,ids(cards))

class Game:
    players=2
    target=100
    sort_hands=True
    def __init__(self,deck):
        self.deck_factory=deck;self.scores=[0]*self.players;self.hand_number=0;self.dealer=-1
        self.hands=[[] for _ in range(self.players)];self.stock=[];self.discard=[];self.table=[]
        self.phase='play';self.turn=0;self.message='';self.human_won=False;self.new_hand()
    def pack(self,minimum=1):return [c for c in self.deck_factory() if c.rank==1 or c.rank>=minimum]
    def deal(self,n,minimum=1):
        self.hand_number+=1;self.dealer=(self.dealer+1)%self.players;self.stock=self.pack(minimum)
        self.hands=[[] for _ in range(self.players)];self.discard=[];self.table=[]
        self.last_dealt=[None]*self.players
        for _ in range(n):
            for offset in range(1,self.players+1):
                p=(self.dealer+offset)%self.players;c=self.stock.pop()
                self.hands[p].append(c);self.last_dealt[p]=c
        for hand in self.hands:order(hand)
        self.phase='play';self.turn=(self.dealer+1)%self.players;self.message=''
    def controlled(self,p):return p==0
    def actions(self,p):
        if p!=self.turn or self.phase=='match_end':return []
        if self.phase=='hand_end':return [Action('Next hand','next')]
        return self.legal(p)
    def apply(self,action):
        if action not in self.actions(self.turn):return False
        if action.kind=='next':self.new_hand()
        else:
            self.last_actor=self.turn;self.do(action)
        if self.sort_hands:
            for hand in self.hands:order(hand)
        return True
    def choose(self,actions):return random.choice(actions)
    def ai_step(self):
        if not self.controlled(self.turn) and self.phase not in ('hand_end','match_end'):
            choices=self.actions(self.turn)
            if choices:self.apply(self.choose(choices))
    def end_hand(self,message,match=False,winners=()):
        self.message=message;self.phase='match_end' if match else 'hand_end';self.turn=0
        self.human_won=match and 0 in winners
    def score_win(self,p,score,message=''):
        self.scores[p]+=score;done=max(self.scores)>=self.target
        winners=[i for i,s in enumerate(self.scores) if s==max(self.scores)]
        self.end_hand(f'{NAMES[p]} scores {score}. '+message,done,winners)
    def status(self):return f'Hand {self.hand_number}   '+ '  |  '.join(f'{NAMES[p]}: {s}' for p,s in enumerate(self.scores))
    def piles(self):return [('Discard',self.discard[-1:]),('Table',self.table)]
    def live_cards(self):return [c for h in self.hands for c in h]+self.stock+self.discard+self.table
    def take(self,keys):
        cards=subset(self.hands[self.turn],keys)
        for c in cards:self.hands[self.turn].remove(c)
        return cards
    def replenish(self):
        if not self.stock and len(self.discard)>1:
            self.stock=self.discard[:-1];random.shuffle(self.stock);self.discard=self.discard[-1:]
        return bool(self.stock)


class Eights(Game):
    """Crazy Eights or the 32-card Mau Mau variant described in Rules."""
    def __init__(self,deck,mau=False):self.mau=mau;self.target=150 if mau else 200;super().__init__(deck)
    def new_hand(self):
        self.deal(5 if self.mau else 7,7 if self.mau else 1)
        wild=11 if self.mau else 8
        while self.stock[-1].rank==wild:random.shuffle(self.stock)
        self.discard=[self.stock.pop()];self.suit=self.discard[-1].suit;self.pending=0;self.passed=0;self.drawn=False
        self.message='Select a matching card or a wild card; then choose an action.'
    def legal(self,p):
        top=self.discard[-1];out=[]
        for c in self.hands[p]:
            if self.pending:
                valid=c.rank==7
            else:
                valid=c.suit==self.suit or c.rank==top.rank or (c.rank==(11 if self.mau else 8) and (not self.mau or top.rank!=11))
                if self.mau and c.rank==11 and top.rank==11:valid=False
            if not valid:continue
            if c.rank==(11 if self.mau else 8):
                out.extend(move('Play / '+s,'play',[c],s) for s in SUITS)
            else:out.append(move('Play card','play',[c],c.suit))
        if self.pending:out.append(Action(f'Take {self.pending}','penalty'))
        elif self.stock or len(self.discard)>1:
            # Mau Mau draws once, then can play that card or pass; Eights draws until playable.
            if not out and (not self.mau or not self.drawn):out.append(Action('Draw card','draw'))
        if (not self.stock and len(self.discard)<=1 and not out) or (self.mau and self.drawn):out.append(Action('Pass','pass'))
        return out
    def do(self,a):
        p=self.turn
        if a.kind=='draw':
            if self.replenish():self.hands[p].append(self.stock.pop())
            self.drawn=True;return
        if a.kind=='penalty':
            for _ in range(self.pending):
                if self.replenish():self.hands[p].append(self.stock.pop())
            self.pending=0
        elif a.kind=='play':
            c=self.take(a.cards)[0];self.discard.append(c);self.suit=a.value;self.passed=0
            if not self.hands[p]:
                score=sum((20 if x.rank==11 else 11 if x.rank==1 else min(x.rank,10)) if self.mau else (50 if x.rank==8 else points(x)) for x in self.hands[1-p])
                if self.mau and c.rank==11:score*=2
                self.score_win(p,score,'Mau!' if self.mau else 'Hand cleared.');return
            if self.mau and c.rank==7:self.pending+=2
            if self.mau and c.rank==8:
                self.drawn=False;self.message='Eight skips the opponent.';return
        elif a.kind=='pass':
            self.passed+=1
            if self.passed>=2:self.end_hand('Both players blocked. No score.');return
        self.turn=1-p;self.drawn=False
        self.message=f'{NAMES[self.turn]} to play. Active suit: {self.suit}.'
    def choose(self,actions):
        if actions and actions[0].kind=="next":return actions[0]
        plays=[a for a in actions if a.kind=='play']
        return random.choice(plays or actions)
    def status(self):return super().status()+f'   Suit: {self.suit}'+(f' / draw {self.pending}' if self.pending else '')


class GoFish(Game):
    target=1
    def new_hand(self):
        self.deal(7);self.books=[[],[]];self.ask=None
        for p in range(2):self.book(p);self.refill(p)
    def book(self,p):
        for rank in range(1,14):
            cards=[c for c in self.hands[p] if c.rank==rank]
            if len(cards)==4:
                self.books[p].extend(cards)
                for c in cards:self.hands[p].remove(c)
        self.scores=[len(b)//4 for b in self.books]
    def refill(self,p):
        if not self.hands[p]:
            for _ in range(min(7,len(self.stock))):self.hands[p].append(self.stock.pop())
            self.book(p)
    def legal(self,p):
        return [Action('Ask for '+({1:'Aces',11:'Jacks',12:'Queens',13:'Kings'}.get(r,str(r)+'s')),'ask',r) for r in sorted({c.rank for c in self.hands[p]})] or [Action('Continue','empty')]
    def do(self,a):
        p=self.turn;q=1-p;rank=a.value
        self.refill(p)
        if a.kind=='ask':
            found=[c for c in self.hands[q] if c.rank==rank]
            if found:
                for c in found:self.hands[q].remove(c)
                self.hands[p].extend(found);self.message=f'{NAMES[p]} receives {len(found)} card(s) and asks again.'
            else:
                fish=self.stock.pop() if self.stock else None
                if fish:self.hands[p].append(fish)
                again=fish is not None and fish.rank==rank
                self.message=f'{NAMES[p]}: Go fish.'+(' Drew the requested rank: ask again.' if again else '')
                if not again:self.turn=q
        else:self.turn=q
        self.book(p);self.refill(p);self.refill(q)
        if sum(self.scores)==13 or (not self.stock and (not self.hands[0] or not self.hands[1])):
            winners=[i for i,s in enumerate(self.scores) if s==max(self.scores)]
            self.end_hand('Books complete. '+', '.join(NAMES[i] for i in winners)+' wins.',True,winners)
    def status(self):return 'Books: '+ '  |  '.join(f'{NAMES[p]} {s}' for p,s in enumerate(self.scores))+'  (most books wins)'
    def piles(self):return [(f'{NAMES[p]} book {i//4+1}',cards[i:i+4]) for p,cards in enumerate(self.books) for i in range(0,len(cards),4)]
    def live_cards(self):return super().live_cards()+sum(self.books,[])


class OldMaid(Game):
    players=4
    sort_hands=False
    def new_hand(self):
        self.hand_number+=1;pack=[c for c in self.pack() if not(c.rank==12 and c.suit=='clubs')]
        self.stock=[];self.discard=[];self.table=[];self.hands=[[] for _ in range(4)]
        for i,c in enumerate(pack):self.hands[i%4].append(c)
        for p in range(4):self.pair(p)
        self.turn=next(p for p,h in enumerate(self.hands) if h);self.phase='play'
        self.message='Choose a numbered face-down card from the next player.'
    def pair(self,p):
        for rank in range(1,14):
            same=[c for c in self.hands[p] if c.rank==rank]
            for c in same[:len(same)//2*2]:self.hands[p].remove(c);self.discard.append(c)
        random.shuffle(self.hands[p])
    def other(self):return next((self.turn+i)%4 for i in range(1,5) if self.hands[(self.turn+i)%4])
    def legal(self,p):return [Action(f'Draw card {i+1} from {NAMES[self.other()]}','draw',i) for i in range(len(self.hands[self.other()]))]
    def do(self,a):
        p=self.turn;q=self.other();c=self.hands[q].pop(a.value);self.hands[p].append(c);self.pair(p)
        active=[i for i,h in enumerate(self.hands) if h]
        if len(active)==1:
            loser=active[0];self.scores=[int(i!=loser) for i in range(4)]
            self.end_hand(f'{NAMES[loser]} holds the Old Maid. All other players are safe.',True,[i for i in range(4) if i!=loser]);return
        self.turn=next((p+i)%4 for i in range(1,5) if self.hands[(p+i)%4])
    def piles(self):return [('Paired cards',self.discard[-8:])]


class NinetyNine(Game):
    players=3
    def __init__(self,deck):self.lives=[3]*3;self.direction=1;super().__init__(deck)
    def new_hand(self):
        self.deal(3);self.total=0;self.direction=1;self.scores=self.lives[:]
        # Eliminated players receive no cards.
        for p in range(3):
            if not self.lives[p]:self.stock.extend(self.hands[p]);self.hands[p]=[]
        while not self.lives[self.turn]:self.turn=(self.turn+1)%3
    def legal(self,p):
        out=[]
        for c in self.hands[p]:
            values=(self.total+1,self.total+11) if c.rank==1 else (self.total,) if c.rank in (4,9) else (self.total-10,) if c.rank==10 else (99,) if c.rank==13 else (self.total+min(c.rank,10),)
            for value in values:
                if value<=99:out.append(move(f'Play → {value}','play',[c],value))
        return out or [Action('Cannot play: lose a life','bust')]
    def next_player(self,p):
        q=(p+self.direction)%3
        while not self.lives[q]:q=(q+self.direction)%3
        return q
    def do(self,a):
        p=self.turn
        if a.kind=='bust':
            self.lives[p]-=1;self.scores=self.lives[:];active=[i for i,n in enumerate(self.lives) if n]
            if len(active)==1:self.end_hand(f'{NAMES[active[0]]} is the last player with a life.',True,active)
            else:self.end_hand(f'{NAMES[p]} loses a life. New round starts at zero.')
            return
        c=self.take(a.cards)[0];self.discard.append(c);self.total=a.value
        if c.rank==4:self.direction*=-1
        q=self.next_player(p)
        if c.rank==9:q=self.next_player(q)
        if self.replenish():self.hands[p].append(self.stock.pop())
        self.turn=q;self.message=f'Count {self.total}. {NAMES[q]} to play.'
    def status(self):return f'Count: {self.total}   Lives: '+ '  |  '.join(f'{NAMES[i]} {n}' for i,n in enumerate(self.lives))


def scat_score(hand):
    totals=[sum(11 if c.rank==1 else min(c.rank,10) for c in hand if c.suit==s) for s in SUITS]
    return max(totals)

class Scat(Game):
    players=3
    def __init__(self,deck):self.lives=[3]*3;super().__init__(deck)
    def new_hand(self):
        self.deal(3);self.scores=self.lives[:];self.discard=[self.stock.pop()];self.knocker=None;self.remaining=0;self.draw_phase=True
        for p in range(3):
            if self.lives[p]==0:self.stock.extend(self.hands[p]);self.hands[p]=[]
        while not self.lives[self.turn]:self.turn=(self.turn+1)%3
        self.message='Draw then discard. Knock to give every other player one final turn.'
        for offset in range(3):
            p=(self.turn+offset)%3
            if self.lives[p] and scat_score(self.hands[p])==31:self.finish(p);break
    def legal(self,p):
        if self.draw_phase:return [Action('Draw stock','stock'),Action('Take discard','up')]+([Action('Knock','knock')] if self.knocker is None else [])
        return [move('Discard','discard',[c]) for c in self.hands[p]]
    def finish(self,instant=None):
        active=[i for i,n in enumerate(self.lives) if n];scores={i:scat_score(self.hands[i]) for i in active}
        losers=[i for i in active if i!=instant] if instant is not None else [i for i in active if scores[i]==min(scores.values())]
        for i in losers:self.lives[i]=max(0,self.lives[i]-(2 if i==self.knocker and len(losers)==1 else 1))
        active=[i for i,n in enumerate(self.lives) if n]
        self.scores=self.lives[:]
        self.end_hand(' / '.join(f'{NAMES[i]}: {s}' for i,s in scores.items())+'. Lowest hand loses a life (sole losing knocker loses two).',len(active)<=1,active)
    def advance(self):
        if scat_score(self.hands[self.turn])==31:self.finish(self.turn);return
        if self.knocker is not None:
            self.remaining-=1
            if self.remaining==0:self.finish();return
        q=(self.turn+1)%3
        while not self.lives[q]:q=(q+1)%3
        self.turn=q;self.draw_phase=True
    def do(self,a):
        p=self.turn
        if a.kind=='knock':
            self.knocker=p;self.remaining=sum(n>0 for n in self.lives);self.advance();return
        if a.kind in ('stock','up'):
            if a.kind=='stock':
                if self.replenish():self.hands[p].append(self.stock.pop())
            else:self.hands[p].append(self.discard.pop())
            self.draw_phase=False;return
        self.discard.extend(self.take(a.cards));self.advance()
    def choose(self,actions):
        if actions and actions[0].kind=="next":return actions[0]
        if self.draw_phase:
            if self.knocker is None and scat_score(self.hands[self.turn])>=27:return next(a for a in actions if a.kind=='knock')
            h=self.hands[self.turn];c=self.discard[-1]
            if max(scat_score([x for x in h+[c] if x.uid!=d.uid]) for d in h+[c])>scat_score(h):return next(a for a in actions if a.kind=='up')
            return next(a for a in actions if a.kind=='stock')
        return max(actions,key=lambda a:scat_score([c for c in self.hands[self.turn] if c.uid not in a.cards]))
    def status(self):return super().status()+f'   Your same-suit total: {scat_score(self.hands[0])}'


def climb_rank(c):return 15 if c.rank==2 else high(c)
def big_key(cards):
    n=len(cards);ranks=Counter(climb_rank(c) for c in cards)
    if n in (1,2,3):
        if len(ranks)!=1:return None
        return (n,0,max(ranks),max(BIG_SUITS.index(c.suit) for c in cards))
    if n!=5:return None
    rr=sorted(ranks);flush=len({c.suit for c in cards})==1
    straight=len(rr)==5 and rr[-1]-rr[0]==4 and 15 not in rr
    suit=max(BIG_SUITS.index(c.suit) for c in cards if climb_rank(c)==rr[-1])
    if straight and flush:return (5,5,rr[-1],suit)
    if 4 in ranks.values():return (5,4,next(r for r,n in ranks.items() if n==4))
    if sorted(ranks.values())==[2,3]:return (5,3,next(r for r,n in ranks.items() if n==3))
    if flush:return (5,2,*sorted((climb_rank(c) for c in cards),reverse=True),suit)
    if straight:return (5,1,rr[-1],suit)
    return None

class Climbing(Game):
    players=4
    def __init__(self,deck,big=False):self.big=big;self.finishers=[];self.previous=[];super().__init__(deck)
    def new_hand(self):
        self.deal(13);self.pile=[];self.owner=None;self.passes=0;self.finishers=[];self.first=self.big or self.hand_number==1
        first_suit='diamonds' if self.big else 'clubs'
        self.turn=next(p for p,h in enumerate(self.hands) if any(c.rank==3 and c.suit==first_suit for c in h))
        if not self.big and self.previous:
            # Low ranks give their best cards; high ranks choose returns after receiving.
            self.exchanges=[(self.previous[0],self.previous[3],2),(self.previous[1],self.previous[2],1)]
            for winner,loser,n in self.exchanges:
                cards=sorted(self.hands[loser],key=climb_rank,reverse=True)[:n]
                for c in cards:self.hands[loser].remove(c);self.hands[winner].append(c)
            self.exchange_index=0;self.phase='exchange';self.turn=self.exchanges[0][0]
        self.message='Select cards and Play, or Pass. A clear table lets the leader choose the next group.'
    def legal(self,p):
        if self.phase=='exchange':
            winner,loser,n=self.exchanges[self.exchange_index]
            return [move(f'Return {n} card(s)','return',cs) for cs in combinations(self.hands[p],n)]
        out=[];h=self.hands[p];sizes=(1,2,3,5) if self.big else (1,2,3,4)
        for size in sizes:
            if self.pile and len(self.pile)!=size:continue
            for cs in combinations(h,size):
                if self.big:
                    key=big_key(cs)
                    if key is None or (self.pile and key<=big_key(self.pile)):continue
                else:
                    if len({c.rank for c in cs})!=1 or (self.pile and climb_rank(cs[0])<=climb_rank(self.pile[0])):continue
                if self.first and not any(c.rank==3 and c.suit==('diamonds' if self.big else 'clubs') for c in cs):continue
                out.append(move('Play group','play',cs))
        if self.pile:out.append(Action('Pass','pass'))
        return out
    def next_active(self,p):return next((p+i)%4 for i in range(1,5) if self.hands[(p+i)%4])
    def do(self,a):
        p=self.turn
        if a.kind=='return':
            winner,loser,n=self.exchanges[self.exchange_index];self.hands[loser].extend(self.take(a.cards));self.exchange_index+=1
            if self.exchange_index<len(self.exchanges):self.turn=self.exchanges[self.exchange_index][0]
            else:self.phase='play';self.turn=self.previous[0];self.first=False
            return
        if a.kind=='play':
            self.discard.extend(self.pile);self.pile=self.take(a.cards);self.owner=p;self.passes=0;self.first=False
            if not self.hands[p]:
                self.finishers.append(p)
                if self.big:self.score_win(p,1,'First hand empty wins.');self.phase='match_end';self.human_won=p==0;return
                if len(self.finishers)==3:
                    self.finishers.extend(i for i in range(4) if i not in self.finishers);self.previous=self.finishers[:]
                    for rank,i in enumerate(self.finishers):self.scores[i]+=3-rank
                    winners=[i for i,s in enumerate(self.scores) if s==max(self.scores)]
                    self.end_hand('Order: '+' → '.join(NAMES[i] for i in self.finishers),self.hand_number>=5,winners);return
        else:self.passes+=1
        active=sum(bool(h) for h in self.hands)
        needed=active-(1 if self.hands[self.owner] else 0)
        if self.passes>=needed:
            leader=self.owner if self.hands[self.owner] else self.next_active(self.owner)
            self.discard.extend(self.pile);self.pile=[];self.owner=None;self.passes=0;self.turn=leader
        else:self.turn=self.next_active(p)
    def choose(self,actions):
        if actions and actions[0].kind=="next":return actions[0]
        plays=[a for a in actions if a.kind in ('play','return')]
        return min(plays,key=lambda a:(-len(a.cards) if a.kind=='play' and not self.pile else len(a.cards),sum(climb_rank(c) for c in subset(self.hands[self.turn],a.cards)))) if plays else actions[0]
    def piles(self):return [('Group to beat',self.pile)]
    def live_cards(self):return super().live_cards()+self.pile
