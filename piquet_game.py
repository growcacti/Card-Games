"""Six-deal Piquet with automatic declarations and pique/repique scoring."""
from itertools import combinations
from collections import Counter
from collection_games import Game,Action,move,high,NAMES,SUITS


def declarations(hand):
    point=max((sum(c.suit==s for c in hand),sum(11 if c.rank==1 else min(c.rank,10) for c in hand if c.suit==s)) for s in SUITS)
    runs=[]
    for suit in SUITS:
        rr=sorted(high(c) for c in hand if c.suit==suit);group=[]
        for r in rr+[100]:
            if group and r!=group[-1]+1:
                if len(group)>=3:runs.append((len(group),group[-1]))
                group=[]
            group.append(r)
    counts=Counter(high(c) for c in hand if c.rank==1 or c.rank>=10)
    sets=[(n,r) for r,n in counts.items() if n>=3]
    return [(point,point[0]),(max(runs,default=(0,0)),sum(n if n<5 else n+10 for n,_ in runs)),(max(sets,default=(0,0)),sum(14 if n==4 else 3 for n,_ in sets))]


def proof(hand,category,only_best=False):
    if category==0:
        suit=max(SUITS,key=lambda s:(sum(c.suit==s for c in hand),sum(11 if c.rank==1 else min(c.rank,10) for c in hand if c.suit==s)))
        return [c for c in hand if c.suit==suit]
    if category==2:
        counts=Counter(c.rank for c in hand)
        groups=[[c for c in hand if c.rank==r] for r,n in counts.items() if n>=3 and (r==1 or r>=10)]
        if only_best and groups:groups=[max(groups,key=lambda g:(len(g),high(g[0])))]
        return sum(groups,[])
    groups=[]
    for suit in SUITS:
        group=[]
        for c in sorted([c for c in hand if c.suit==suit],key=high)+[None]:
            if group and (c is None or high(c)!=high(group[-1])+1):
                if len(group)>=3:groups.append(group)
                group=[]
            if c is not None:group.append(c)
    if only_best and groups:groups=[max(groups,key=lambda g:(len(g),high(g[-1])))]
    return sum(groups,[])


class Piquet(Game):
    def new_hand(self):
        self.deal(12,7);self.elder=1-self.dealer;self.turn=self.elder;self.phase='exchange';self.exchanged=set();self.trick=[];self.tricks=[0,0];self.hand_points=[0,0]
        self.cb=[not any(c.rank in (11,12,13) for c in h) for h in self.hands]
        self.decl=[10 if c else 0 for c in self.cb];self.repique=None;self.piqued=False;self.pending=None;self.declared=[[],[]];self.trick_number=0;self.proofs=[[],[]];self.proof_open=False
        self.message='Exchange 1–5 cards as elder; younger may exchange 1 to all remaining talon cards.'
        for p,cb in enumerate(self.cb):
            if cb:self.add(p,10,False);self.message+=f' {NAMES[p]} has carte blanche (+10).' 
    def add(self,p,n,bonus=True):
        self.hand_points[p]+=n;self.scores[p]+=n
        if bonus and not self.piqued and self.repique is None and self.hand_points[p]>=30 and self.hand_points[1-p]==0:
            self.hand_points[p]+=30;self.scores[p]+=30;self.piqued=True;self.message=f'{NAMES[p]} scores pique (+30).'
    def legal(self,p):
        if self.phase=='exchange':
            limit=5 if p==self.elder else len(self.stock)
            return [move(f'Exchange {n}','exchange',cs) for n in range(1,min(limit,len(self.hands[p]))+1) for cs in combinations(self.hands[p],n)]
        if self.phase=='trick_end':return [Action('Collect trick','collect')]
        h=self.hands[p];following=[c for c in h if c.suit==self.trick[0][1].suit] if self.trick else []
        return [move('Play card','play',[c]) for c in (following or h)]
    def declare(self):
        ds=[declarations(h) for h in self.hands];raw=[10 if cb else 0 for cb in self.cb];totals=raw[:]
        if max(raw)>=30:self.repique=raw.index(max(raw))
        labels=('point','sequence','set');summary=[]
        for k,label in enumerate(labels):
            a,b=ds[0][k],ds[1][k]
            if a[0]==b[0]:
                summary.append(label+': tied')
                if a[0]!=(0,0):
                    for p in range(2):self.proofs[p].extend(proof(self.hands[p],k,True))
                continue
            p=0 if a[0]>b[0] else 1;score=ds[p][k][1];raw[p]+=score;totals[p]+=score
            if self.repique is None and raw[p]>=30 and raw[1-p]==0:self.repique=p;totals[p]+=60
            self.proofs[p].extend(proof(self.hands[p],k))
            summary.append(f'{NAMES[p]} {label} {ds[p][k][0]}: {score}')
        self.decl=totals;self.declared=[h[:] for h in self.hands]
        self.add(self.elder,self.decl[self.elder]-(10 if self.cb[self.elder] else 0),False);self.pending=(self.dealer,self.decl[self.dealer]-(10 if self.cb[self.dealer] else 0))
        self.message=' / '.join(summary)+('. Repique +60.' if self.repique is not None else '')
        self.phase='play';self.turn=self.elder
    def do(self,a):
        p=self.turn
        if a.kind=='exchange':
            self.discard.extend(self.take(a.cards))
            for _ in a.cards:self.hands[p].append(self.stock.pop())
            self.exchanged.add(p)
            if len(self.exchanged)==1:self.turn=1-p
            else:self.declare()
            return
        if a.kind=='collect':
            lead=self.trick[0][1].suit;winner=max(self.trick,key=lambda pc:(pc[1].suit==lead,high(pc[1])))[0]
            # A follower who takes the trick scores one; the leader scored on leading.
            if winner!=self.trick[0][0]:self.add(winner,1)
            self.tricks[winner]+=1;self.trick_number+=1;self.discard.extend(c for _,c in self.trick);self.trick=[]
            if self.trick_number==12:
                self.add(winner,1)
                major=0 if self.tricks[0]>6 else 1 if self.tricks[1]>6 else None
                if major is not None:self.add(major,40 if self.tricks[major]==12 else 10,False)
                done=self.hand_number==6 and self.scores[0]!=self.scores[1]
                if self.hand_number>=8:done=True
                winners=[i for i,s in enumerate(self.scores) if s==max(self.scores)] if self.scores[0]!=self.scores[1] else []
                self.end_hand(f'Deal points: You {self.hand_points[0]}, West {self.hand_points[1]}. Tricks {self.tricks[0]}–{self.tricks[1]}.',done,winners);return
            self.turn=winner;self.phase='play';return
        if not self.trick:
            self.proof_open=True
            self.add(p,1)
            if self.pending is not None:
                q,n=self.pending;self.add(q,n,False);self.pending=None
        c=self.take(a.cards)[0];self.trick.append((p,c))
        if len(self.trick)==2:self.phase='trick_end';self.turn=0
        else:self.turn=1-p
    def choose(self,actions):
        if actions and actions[0].kind=="next":return actions[0]
        if self.phase=='exchange':
            hand=self.hands[self.turn];count=min(5 if self.turn==self.elder else len(self.stock),len(hand))
            # Keep long suits, high sequences and high-rank sets, using only own hand.
            ranks=Counter(c.rank for c in hand);suits=Counter(c.suit for c in hand)
            def keep(c):return high(c)+suits[c.suit]*2+(6 if ranks[c.rank]>=2 and (c.rank>=10 or c.rank==1) else 0)+sum(abs(high(x)-high(c))==1 and x.suit==c.suit for x in hand)*4
            selected=tuple(sorted(c.uid for c in sorted(hand,key=keep)[:count]))
            return next(a for a in actions if a.cards==selected)
        if self.phase=='trick_end':return actions[0]
        h=self.hands[self.turn];card=lambda a:next(c for c in h if c.uid in a.cards)
        if self.trick:
            winning=[a for a in actions if card(a).suit==self.trick[0][1].suit and high(card(a))>high(self.trick[0][1])]
            if winning:return min(winning,key=lambda a:high(card(a)))
        return min(actions,key=lambda a:high(card(a)))
    def status(self):return super().status()+f'   Elder: {NAMES[self.elder]}   Tricks {self.tricks[0]}–{self.tricks[1]}   Talon {len(self.stock)}'
    def piles(self):
        result=[(NAMES[p],[c]) for p,c in self.trick]
        shown={c.uid for _,c in self.trick}
        if self.proof_open:
            for p,cards in enumerate(self.proofs):
                unique={c.uid:c for c in cards if c.uid not in shown}
                if unique:result.append((NAMES[p]+' declaration proof',list(unique.values())))
        return result
    def live_cards(self):return super().live_cards()+[c for _,c in self.trick]
