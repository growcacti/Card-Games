"""Whist, Oh Hell, Euchre and a four-board duplicate Bridge practice session."""
from collection_games import Game,Action,move,high,NAMES,SUITS


def bridge_score(level,strain,doubled,tricks,vulnerable=False):
    """Duplicate contract score, positive when made, negative when defeated."""
    need=6+level;over=tricks-need
    if over<0:
        down=-over
        if not doubled:return -down*(100 if vulnerable else 50)
        penalty=(200+300*(down-1)) if vulnerable else 100+200*min(2,down-1)+300*max(0,down-3)
        return -penalty*(2 if doubled==2 else 1)
    base=20*level if strain in ('clubs','diamonds') else 30*level+(10 if strain=='NT' else 0)
    contract=base*(2**doubled)
    bonus=(500 if vulnerable else 300) if contract>=100 else 50
    if level==6:bonus+=750 if vulnerable else 500
    if level==7:bonus+=1500 if vulnerable else 1000
    bonus+=50 if doubled==1 else 100 if doubled==2 else 0
    extras=over*((200 if vulnerable else 100)*(2 if doubled==2 else 1) if doubled else 20 if strain in ('clubs','diamonds') else 30)
    return contract+bonus+extras


class ClassicTricks(Game):
    players=4
    def __init__(self,deck,name):
        self.name=name;self.tricks=[0]*4;self.bids=[None]*4;self.trick=[];self.trump=None
        super().__init__(deck)
    def new_hand(self):
        n=5 if self.name=='Euchre' else (list(range(1,11))+list(range(9,0,-1)))[self.hand_number%19] if self.name=='Oh Hell' else 13
        self.deal(n,9 if self.name=='Euchre' else 1);self.tricks=[0]*4;self.trick=[];self.bids=[None]*4;self.trick_no=0;self.hand_size=n;self.public=[]
        self.active=list(range(4));self.phase='play'
        if self.name=='Whist':self.trump=self.last_dealt[self.dealer].suit;self.public=[self.last_dealt[self.dealer]]
        elif self.name=='Oh Hell':self.trump=self.stock[-1].suit if self.stock else None;self.public=self.stock[-1:];self.phase='bid'
        elif self.name=='Euchre':
            self.up=self.stock[-1];self.public=[self.up];self.trump=None;self.phase='bid';self.bid_round=0;self.bid_calls=0;self.maker=None;self.loner=None
        else:
            self.phase='bid';self.contract=None;self.doubled=0;self.calls=[];self.first_bid={};self.passes=0;self.declarer=None;self.dummy=None;self.dummy_open=False;self.trump=None
        self.message='Follow suit when possible. Select a card, then Play.'
    def suit(self,c):
        if self.name=='Euchre' and self.trump and c.rank==11 and c.suit!=self.trump and ((c.suit in ('hearts','diamonds'))==(self.trump in ('hearts','diamonds'))):return self.trump
        return c.suit
    def strength(self,c):
        if self.name=='Euchre' and c.rank==11 and self.suit(c)==self.trump:return 16 if c.suit==self.trump else 15
        return high(c)
    def next_player(self,p):return next((p+i)%4 for i in range(1,5) if (p+i)%4 in self.active)
    def controlled(self,p):
        if self.name=='Bridge' and self.phase in ('play','trick_end') and self.declarer is not None and self.declarer%2==0:return p%2==0
        return p==0
    def legal(self,p):
        if self.phase=='trick_end':return [Action('Collect trick','collect')]
        if self.phase=='discard':return [move('Discard / bury card','discard',[c]) for c in self.hands[p]]
        if self.phase=='bid':
            if self.name=='Oh Hell':
                return [Action(f'Bid {n}','bid',n) for n in range(self.hand_size+1) if not(p==self.dealer and sum(x or 0 for x in self.bids)+n==self.hand_size)]
            if self.name=='Euchre':
                suits=[self.up.suit] if self.bid_round==0 else [s for s in SUITS if s!=self.up.suit]
                out=[Action(('Order ' if self.bid_round==0 else 'Call ')+s+(' alone' if alone else ''),'euchre_bid',(s,alone)) for s in suits for alone in (False,True)]
                if not(self.bid_round==1 and p==self.dealer):out.append(Action('Pass','pass'))
                return out
            out=[Action('Pass','pass')];strains=SUITS+('NT',)
            for level in range(1,8):
                for strain in strains:
                    bid=(level,strains.index(strain))
                    if self.contract is None or bid>self.contract[:2]:out.append(Action(f'Bid {level} {strain}','bridge_bid',(level,strains.index(strain))))
            if self.contract:
                enemy=p%2!=self.contract[2]%2
                if enemy and self.doubled==0:out.append(Action('Double','double'))
                if not enemy and self.doubled==1:out.append(Action('Redouble','redouble'))
            return out
        h=self.hands[p]
        following=[c for c in h if self.suit(c)==self.suit(self.trick[0][1])] if self.trick else []
        return [move('Play card','play',[c]) for c in (following or h)]
    def do(self,a):
        p=self.turn
        if a.kind=='collect':self.collect();return
        if self.phase=='bid':self.call(a);return
        if a.kind=='discard':
            self.stock.extend(self.take(a.cards));self.phase='play';self.turn=self.next_player(self.dealer);return
        c=self.take(a.cards)[0];self.trick.append((p,c))
        if self.name=='Bridge':self.dummy_open=True
        if len(self.trick)==len(self.active):self.phase='trick_end';self.turn=0
        else:self.turn=self.next_player(p)
    def call(self,a):
        p=self.turn
        if self.name=='Oh Hell':
            self.bids[p]=a.value
            if all(x is not None for x in self.bids):self.phase='play';self.turn=(self.dealer+1)%4
            else:self.turn=(p+1)%4
            return
        if self.name=='Euchre':
            if a.kind=='pass':
                self.bid_calls+=1
                if self.bid_calls==4:self.bid_round=1;self.bid_calls=0
                self.turn=(p+1)%4;return
            self.trump,alone=a.value;self.maker=p;self.loner=p if alone else None
            if alone:self.active.remove((p+2)%4)
            if self.bid_round==0:
                self.hands[self.dealer].append(self.stock.pop());self.public=[]
                # Sitting-out dealer still buries the upcard before play starts.
                self.phase='discard';self.turn=self.dealer
            else:self.phase='play';self.turn=self.next_player(self.dealer)
            self.message=f'{NAMES[p]} calls {self.trump}'+(' alone.' if alone else '.');return
        # Bridge auction is ordered by level, then clubs/diamonds/hearts/spades/NT.
        if a.kind=='bridge_bid':
            level,strain=a.value;self.contract=(level,strain,p);self.first_bid.setdefault((p%2,strain),p);self.doubled=0;self.passes=0
        elif a.kind=='double':self.doubled=1;self.passes=0
        elif a.kind=='redouble':self.doubled=2;self.passes=0
        else:self.passes+=1
        self.calls.append(f'{NAMES[p]}: {a.label}')
        self.message=' / '.join(self.calls[-4:])
        if self.contract is None and self.passes==4:
            winners=[0,2] if self.scores[0]>0 else [1,3] if self.scores[0]<0 else []
            self.end_hand('All four pass. No score.',self.hand_number>=4,winners);return
        if self.contract and self.passes==3:
            level,strain,bidder=self.contract;self.declarer=self.first_bid[(bidder%2,strain)];self.dummy=(self.declarer+2)%4
            self.trump=(SUITS+('NT',))[strain];self.phase='play';self.turn=(self.declarer+1)%4
            self.message=f'{NAMES[self.declarer]} declares {level} {self.trump}. '+('You control both partnership hands.' if self.declarer%2==0 else 'Your partnership defends.')
        else:self.turn=(p+1)%4
    def collect(self):
        lead=self.suit(self.trick[0][1])
        p,c=max(self.trick,key=lambda pc:(2 if self.suit(pc[1])==self.trump else 1 if self.suit(pc[1])==lead else 0,self.strength(pc[1])))
        self.tricks[p]+=1;self.discard.extend(c for _,c in self.trick);self.trick=[];self.trick_no+=1
        if self.trick_no==self.hand_size:self.finish();return
        self.phase='play';self.turn=p
    def finish(self):
        if self.name=='Oh Hell':
            gains=[10+t if t==b else 0 for t,b in zip(self.tricks,self.bids)]
            self.scores=[s+g for s,g in zip(self.scores,gains)];done=self.hand_number>=19
            winners=[i for i,s in enumerate(self.scores) if s==max(self.scores)]
            self.end_hand('  /  '.join(f'{NAMES[i]} bid {self.bids[i]}, took {self.tricks[i]}: +{gains[i]}' for i in range(4)),done,winners);return
        team=[self.tricks[0]+self.tricks[2],self.tricks[1]+self.tricks[3]]
        if self.name=='Whist':
            winner=0 if team[0]>6 else 1;gain=team[winner]-6;self.scores[winner]+=gain;done=max(self.scores[:2])>=7
            self.end_hand(f'NS {team[0]} tricks / EW {team[1]}. '+('NS' if winner==0 else 'EW')+f' gains {gain}.',done,[0,2] if winner==0 else [1,3]);return
        if self.name=='Euchre':
            maker=self.maker%2;won=team[maker]
            winner=maker if won>=3 else 1-maker;gain=(4 if self.loner is not None else 2) if won==5 else 1 if won>=3 else 2
            self.scores[winner]+=gain;done=max(self.scores[:2])>=10
            self.end_hand(f'Makers took {won}/5. '+('NS' if winner==0 else 'EW')+f' gains {gain}.',done,[0,2] if winner==0 else [1,3]);return
        level,strain,bidder=self.contract;declteam=self.declarer%2
        vul=(False,declteam==0,declteam==1,True)[(self.hand_number-1)%4]
        score=bridge_score(level,self.trump,self.doubled,team[declteam],vul)
        self.scores[0]+=score if declteam==0 else -score;self.scores[1]=-self.scores[0]
        winners=[0,2] if self.scores[0]>0 else [1,3] if self.scores[0]<0 else []
        self.end_hand(f'{NAMES[self.declarer]}: {level} {self.trump}, {team[declteam]} tricks, contract score {score:+}.',self.hand_number>=4,winners)
    def choose(self,actions):
        if actions and actions[0].kind=="next":return actions[0]
        p=self.turn;h=self.hands[p]
        if self.phase=='bid':
            if self.name=='Oh Hell':
                guess=min(self.hand_size,round(sum(1 if high(c)>=13 else .5 if c.suit==self.trump else 0 for c in h)))
                return min(actions,key=lambda a:abs(a.value-guess))
            if self.name=='Euchre':
                bids=[a for a in actions if a.kind=='euchre_bid'];scored=[]
                for a in bids:
                    s,alone=a.value;old=self.trump;self.trump=s
                    strength=sum(2 if self.strength(c)>=15 else 1 for c in h if self.suit(c)==s)+sum(.4 for c in h if c.rank==1 and self.suit(c)!=s)
                    self.trump=old;scored.append((strength-(1 if alone else 0),a))
                best=max(scored,key=lambda x:x[0]);passes=[a for a in actions if a.kind=='pass']
                return passes[0] if best[0]<3.5 and passes else best[1]
            # Simple natural point-count bidding. No hidden cards or convention claims.
            hcp=sum({1:4,13:3,12:2,11:1}.get(c.rank,0) for c in h)
            longest=max(SUITS,key=lambda s:sum(c.suit==s for c in h));length=sum(c.suit==longest for c in h)
            strain='NT' if length<=4 else longest;maxlevel=1 if hcp>=12 else 0
            partner=(p+2)%4
            if self.contract and self.contract[2]==partner and hcp>=10:maxlevel=min(4,2+(hcp>=13))
            candidates=[a for a in actions if a.kind=='bridge_bid' and a.value[0]<=maxlevel and (SUITS+('NT',))[a.value[1]]==strain]
            already=any(call.startswith(NAMES[p]+': Bid') for call in self.calls)
            return min(candidates,key=lambda a:a.value) if candidates and not already else actions[0]
        if self.phase=='trick_end':return actions[0]
        def card(a):return next(c for c in h if c.uid in a.cards)
        if self.phase=='discard':return min(actions,key=lambda a:(self.suit(card(a))==self.trump,self.strength(card(a))))
        if self.trick:
            lead=self.suit(self.trick[0][1]);key=lambda pc:(2 if self.suit(pc[1])==self.trump else 1 if self.suit(pc[1])==lead else 0,self.strength(pc[1]))
            winner=max(self.trick,key=key)
            teamgame=self.name!='Oh Hell'
            if teamgame and winner[0]%2==p%2:return min(actions,key=lambda a:self.strength(card(a)))
            wins=[a for a in actions if key((p,card(a)))>key(winner)]
            if wins:return min(wins,key=lambda a:(self.suit(card(a))==self.trump,self.strength(card(a))))
        return min(actions,key=lambda a:(self.suit(card(a))==self.trump,self.strength(card(a))))
    def status(self):
        if self.name=='Oh Hell':score='  '.join(f'{NAMES[i]} {self.scores[i]} / bid {self.bids[i] if self.bids[i] is not None else "?"} / took {self.tricks[i]}' for i in range(4))
        else:score=f'NS (you + North): {self.scores[0]}   EW: {self.scores[1]}   Tricks NS {self.tricks[0]+self.tricks[2]} / EW {self.tricks[1]+self.tricks[3]}'
        contract=''
        if self.name=='Bridge' and self.contract:contract=f'   Contract: {self.contract[0]} {(SUITS+("NT",))[self.contract[1]]}'+(' X'*self.doubled)
        return f'Hand {self.hand_number}   Trump: {self.trump or "none yet"}   '+score+contract
    def piles(self):
        piles=[(NAMES[p], [c]) for p,c in self.trick]
        if self.public and not any(c.uid==self.public[0].uid for _,c in self.trick):piles.append(('Trump indicator',self.public))
        return piles
    def live_cards(self):return super().live_cards()+[c for _,c in self.trick]
