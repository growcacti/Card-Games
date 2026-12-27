"""Two-player, non-transfer Durak with a 36-card ordinary-deck subset."""
from collection_games import Game,Action,move,high,NAMES

class Durak(Game):
    def new_hand(self):
        self.deal(6,6);self.trump_card=self.stock[0];self.trump=self.trump_card.suit
        candidates=[(high(c),p) for p,h in enumerate(self.hands) for c in h if c.suit==self.trump]
        self.attacker=min(candidates)[1] if candidates else (self.dealer+1)%2
        self.defender=1-self.attacker;self.turn=self.attacker;self.phase='attack';self.pairs=[];self.limit=min(6,len(self.hands[self.defender]));self.taking=False
        self.message='Attack with a card. Defender must beat it or take the table.'
    def beats(self,a,b):return (a.suit==b.suit and high(a)>high(b)) or (a.suit==self.trump and b.suit!=self.trump)
    def legal(self,p):
        if self.phase=='defend':
            attack=self.pairs[-1][0]
            return [move('Defend','defend',[c]) for c in self.hands[p] if self.beats(c,attack)]+[Action('Take cards','take')]
        ranks={c.rank for pair in self.pairs for c in pair if c is not None}
        out=[move('Attack / add card','attack',[c]) for c in self.hands[p] if (not self.pairs or c.rank in ranks) and len(self.pairs)<self.limit]
        if self.pairs:out.append(Action('Finish attack' if self.taking else 'End / discard table','end'))
        return out
    def do(self,a):
        if a.kind=='attack':
            self.pairs.append([self.take(a.cards)[0],None]);self.phase='attack' if self.taking else 'defend';self.turn=self.attacker if self.taking else self.defender
        elif a.kind=='defend':
            self.pairs[-1][1]=self.take(a.cards)[0];self.turn=self.attacker;self.phase='attack'
        elif a.kind=='take':self.taking=True;self.turn=self.attacker;self.phase='attack'
        else:
            table=[c for pair in self.pairs for c in pair if c is not None]
            if self.taking:self.hands[self.defender].extend(table)
            else:self.discard.extend(table)
            for p in (self.attacker,self.defender):
                while len(self.hands[p])<6 and self.stock:self.hands[p].append(self.stock.pop())
            if not self.stock:
                empty=[p for p,h in enumerate(self.hands) if not h]
                if empty:
                    self.scores=[int(p in empty) for p in range(2)];self.end_hand('Both clear: draw.' if len(empty)==2 else f'{NAMES[1-empty[0]]} is the Durak.',True,empty if len(empty)==1 else []);return
            if not self.taking:self.attacker,self.defender=self.defender,self.attacker
            self.turn=self.attacker;self.pairs=[];self.limit=min(6,len(self.hands[self.defender]));self.taking=False;self.phase='attack'
    def choose(self,actions):
        if actions and actions[0].kind=="next":return actions[0]
        plays=[a for a in actions if a.cards]
        if plays:
            return min(plays,key=lambda a:(next(c for c in self.hands[self.turn] if c.uid in a.cards).suit==self.trump,high(next(c for c in self.hands[self.turn] if c.uid in a.cards))))
        return actions[0]
    def status(self):return f'Trump: {self.trump}   Stock: {len(self.stock)}   Attacker: {NAMES[self.attacker]}   Attack limit: {self.limit}'
    def piles(self):return [('Trump indicator', [self.trump_card] if self.trump_card in self.stock else [])]+[(f'Attack {i+1}',[c for c in pair if c is not None]) for i,pair in enumerate(self.pairs)]
    def live_cards(self):return super().live_cards()+[c for pair in self.pairs for c in pair if c is not None]
