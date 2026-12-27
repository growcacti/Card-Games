"""Two-player Cribbage, automatic scoring, first to 121."""
from itertools import combinations
from collection_games import Game,Action,move,points,high,NAMES


def hand_score(hand,starter,crib=False):
    cards=hand+[starter];score=0
    for n in range(2,6):
        for group in combinations(cards,n):
            if sum(points(c) for c in group)==15:score+=2
    score+=sum(2 for a,b in combinations(cards,2) if a.rank==b.rank)
    for n in range(5,2,-1):
        runs=sum(1 for g in combinations(cards,n) if len({c.rank for c in g})==n and max(c.rank for c in g)-min(c.rank for c in g)==n-1)
        if runs:score+=n*runs;break
    if len({c.suit for c in hand})==1:
        if starter.suit==hand[0].suit:score+=5
        elif not crib:score+=4
    score+=sum(c.rank==11 and c.suit==starter.suit for c in hand)
    return score


def peg_score(sequence):
    total=sum(points(c) for c in sequence);score=2 if total in (15,31) else 0
    same=1
    for c in reversed(sequence[:-1]):
        if c.rank!=sequence[-1].rank:break
        same+=1
    score+={2:2,3:6,4:12}.get(same,0)
    for n in range(len(sequence),2,-1):
        rr=[c.rank for c in sequence[-n:]]
        if len(set(rr))==n and max(rr)-min(rr)==n-1:score+=n;break
    return score


class Cribbage(Game):
    target=121
    def new_hand(self):
        self.deal(6);self.phase='discard';self.turn=(self.dealer+1)%2;self.crib=[];self.discarded=set();self.starter=None
        self.kept=[[],[]];self.sequence=[];self.go=set();self.last=None;self.count=0
        self.message=f'Select two cards for {NAMES[self.dealer]}’s crib.'
    def add(self,p,score):
        self.scores[p]+=score
        if self.scores[p]>=121:
            self.end_hand(f'{NAMES[p]} reaches {self.scores[p]} and wins.',True,[p]);return True
        return False
    def legal(self,p):
        if self.phase=='discard':return [move('Put two in crib','crib',cs) for cs in combinations(self.hands[p],2)]
        out=[move(f'Peg → {self.count+points(c)}','peg',[c]) for c in self.hands[p] if self.count+points(c)<=31]
        return out or [Action('Go','go')]
    def do(self,a):
        p=self.turn
        if a.kind=='crib':
            self.crib.extend(self.take(a.cards));self.discarded.add(p)
            if len(self.discarded)<2:self.turn=1-p;return
            self.kept=[h[:] for h in self.hands];self.starter=self.stock.pop();self.turn=1-self.dealer;self.phase='peg'
            if self.starter.rank==11 and self.add(self.dealer,2):return
            self.message='Peg cards without exceeding 31. Scores count automatically.';return
        if a.kind=='peg':
            c=self.take(a.cards)[0];self.sequence.append(c);self.count+=points(c);self.last=p
            earned=peg_score(self.sequence)
            self.message=f'{NAMES[p]} plays to {self.count}'+(f' and scores {earned}.' if earned else '.')
            if earned and self.add(p,earned):return
            if self.count==31:
                self.discard.extend(self.sequence);self.sequence=[];self.count=0;self.go=set();self.last=None
                if not any(self.hands):self.count_hands();return
                self.turn=1-p if self.hands[1-p] else p;return
        else:self.go.add(p)
        if not any(self.hands):
            if self.last is not None and self.add(self.last,1):return
            self.count_hands();return
        other=1-p
        can=lambda q:bool(self.hands[q]) and q not in self.go and any(points(c)+self.count<=31 for c in self.hands[q])
        if can(other):self.turn=other;return
        if can(p):self.turn=p;return
        # Neither hand can continue: one for the last card, then reset the count.
        last=self.last
        if last is not None and self.add(last,1):return
        self.discard.extend(self.sequence);self.sequence=[];self.count=0;self.go=set();self.last=None
        self.turn=1-last if last is not None and self.hands[1-last] else next(q for q,h in enumerate(self.hands) if h)
    def count_hands(self):
        self.discard.extend(self.sequence);self.sequence=[];self.count=0
        lines=[]
        for p,h,crib in ((1-self.dealer,self.kept[1-self.dealer],False),(self.dealer,self.kept[self.dealer],False),(self.dealer,self.crib,True)):
            score=hand_score(h,self.starter,crib);lines.append(f'{NAMES[p]} '+('crib' if crib else 'hand')+f': {score}')
            if self.add(p,score):self.message+=' '+ ' / '.join(lines);return
        self.end_hand(' / '.join(lines)+'. Dealer alternates next hand.')
    def choose(self,actions):
        if actions and actions[0].kind=="next":return actions[0]
        if self.phase=='discard':
            # Own hand only; expected starter value, without seeing the opponent or stock order.
            allcards=self.deck_factory();ownids={c.uid for c in self.hands[self.turn]}
            def value(a):
                kept=[c for c in self.hands[self.turn] if c.uid not in a.cards]
                candidates=[c for c in allcards if not any(c.rank==x.rank and c.suit==x.suit for x in self.hands[self.turn])]
                return sum(hand_score(kept,c) for c in candidates)/len(candidates)
            return max(actions,key=value)
        plays=[a for a in actions if a.kind=='peg']
        if plays:return max(plays,key=lambda a:peg_score(self.sequence+[next(c for c in self.hands[self.turn] if c.uid in a.cards)]))
        return actions[0]
    def status(self):return super().status()+f'   Dealer: {NAMES[self.dealer]}   Pegging count: {self.count}/31'
    def piles(self):
        result=[('Starter',[self.starter] if self.starter else []),('Pegging',self.sequence)]
        if self.phase in ('hand_end','match_end'):result += [('Your hand',self.kept[0]),('Opponent hand',self.kept[1]),('Crib',self.crib)]
        return result
    def live_cards(self):return super().live_cards()+self.crib+self.sequence+sum(self.kept,[])+([self.starter] if self.starter else [])
