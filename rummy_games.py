"""Rummy meld validation and exact Gin deadwood evaluation."""
from itertools import combinations
from functools import lru_cache
from collection_games import Game,Action,move,subset,ids,points,NAMES


def meld(cards):
    if len(cards)<3:return False
    if len(cards)<=4 and len({c.rank for c in cards})==1:return True
    if len({c.suit for c in cards})!=1:return False
    ranks=sorted(c.rank for c in cards)
    return len(set(ranks))==len(cards) and ranks[-1]-ranks[0]+1==len(cards)


def partitions(hand):
    """All disjoint meld arrangements, with unused cards; at most 11 cards."""
    n=len(hand);choices=[]
    for size in range(3,n+1):
        for ii in combinations(range(n),size):
            if meld([hand[i] for i in ii]):choices.append(sum(1<<i for i in ii))
    # Canonical increasing meld index prevents permutation duplicates.
    def visit(start,used,groups):
        yield [hand[i] for i in range(n) if not (used>>i)&1],groups
        for j in range(start,len(choices)):
            mask=choices[j]
            if not mask&used:yield from visit(j+1,used|mask,groups+[[hand[i] for i in range(n) if (mask>>i)&1]])
    return visit(0,0,[])


def best_hand(hand):return min(partitions(hand),key=lambda result:sum(points(c) for c in result[0]))
def deadwood(hand):return sum(points(c) for c in best_hand(hand)[0])


def layoff_score(hand,target_groups):
    """Defender may meld first, then lay off repeatedly onto the knocker's melds."""
    best=sum(points(c) for c in hand)
    for unused,_ in partitions(hand):
        @lru_cache(None)
        def rec(remaining,groups):
            score=sum(points(hand_by_id[u]) for u in remaining)
            for u in remaining:
                c=hand_by_id[u]
                for j,g in enumerate(groups):
                    new=[all_by_id[x] for x in g]+[c]
                    if meld(new):
                        gg=list(groups);gg[j]=tuple(sorted(g+(u,)))
                        score=min(score,rec(tuple(x for x in remaining if x!=u),tuple(gg)))
            return score
        hand_by_id={c.uid:c for c in unused};all_by_id={c.uid:c for c in unused+sum(target_groups,[])}
        groups=tuple(tuple(sorted(c.uid for c in g)) for g in target_groups)
        best=min(best,rec(tuple(sorted(hand_by_id)),groups))
    return best


class Rummy(Game):
    def new_hand(self):
        self.deal(10);self.discard=[self.stock.pop()];self.melds=[];self.drawing=True;self.picked=None
        self.message='Draw stock or discard, form a meld or lay off, then discard.'
    def legal(self,p):
        if self.drawing:return [Action('Draw stock','stock')]+([Action('Take discard','up')] if self.discard else [])
        h=self.hands[p];out=[move('Discard / end turn','discard',[c]) for c in h if c.uid!=self.picked]
        for n in range(3,len(h)+1):
            for cs in combinations(h,n):
                if meld(cs):out.append(move('Lay meld','meld',cs))
        for c in h:
            for i,g in enumerate(self.melds):
                if meld(g+[c]):out.append(move(f'Lay off on meld {i+1}','lay',[c],i))
        return out
    def do(self,a):
        p=self.turn
        if a.kind in ('stock','up'):
            if a.kind=='stock':
                if not self.stock:self.end_hand('Stock exhausted. This hand is a draw.');return
                c=self.stock.pop();self.picked=None
            else:c=self.discard.pop();self.picked=c.uid
            self.hands[p].append(c);self.drawing=False;return
        if a.kind=='meld':self.melds.append(self.take(a.cards))
        elif a.kind=='lay':self.melds[a.value].extend(self.take(a.cards))
        else:self.discard.extend(self.take(a.cards))
        if not self.hands[p]:self.score_win(p,sum(points(c) for c in self.hands[1-p]));return
        if a.kind=='discard':self.turn=1-p;self.drawing=True;self.picked=None
    def choose(self,actions):
        if actions and actions[0].kind=="next":return actions[0]
        if self.drawing:
            if self.discard and deadwood(self.hands[self.turn]+[self.discard[-1]])<deadwood(self.hands[self.turn]):return next(a for a in actions if a.kind=='up')
            return next(a for a in actions if a.kind=='stock')
        melds=[a for a in actions if a.kind in ('meld','lay')]
        if melds:return max(melds,key=lambda a:len(a.cards))
        return min(actions,key=lambda a:deadwood([c for c in self.hands[self.turn] if c.uid not in a.cards]))
    def piles(self):return [('Discard',self.discard[-1:])]+[(f'Meld {i+1}',g) for i,g in enumerate(self.melds)]
    def live_cards(self):return super().live_cards()+sum(self.melds,[])


class Gin(Game):
    def new_hand(self):
        self.deal(10);self.discard=[self.stock.pop()];self.phase='offer';self.offer_count=0;self.picked=None;self.drawing=True;self.revealed=[]
        self.message='Opening offer: take the upcard or pass. Aces are low.'
    def legal(self,p):
        if self.phase=='offer':return [Action('Take opening card','up'),Action('Pass opening card','offer_pass')]
        if self.drawing:
            return [Action('Draw stock','stock')]+([Action('Take discard','up')] if self.discard else [])
        out=[]
        for c in self.hands[p]:
            if c.uid==self.picked:continue
            h=[x for x in self.hands[p] if x!=c];out.append(move('Discard','discard',[c]))
            dw=deadwood(h)
            if dw<=10:out.append(move('Gin!' if dw==0 else f'Knock ({dw} deadwood)','knock',[c]))
        return out
    def do(self,a):
        p=self.turn
        if a.kind=='offer_pass':
            self.offer_count+=1;self.turn=1-p
            if self.offer_count==2:
                self.phase='play';self.hands[self.turn].append(self.stock.pop());self.drawing=False;self.picked=None
            return
        if a.kind in ('stock','up'):
            self.phase='play';c=self.stock.pop() if a.kind=='stock' else self.discard.pop()
            self.hands[p].append(c);self.picked=c.uid if a.kind=='up' else None;self.drawing=False;return
        self.discard.extend(self.take(a.cards))
        if a.kind=='knock':
            dw,groups=best_hand(self.hands[p]);knock=sum(points(c) for c in dw)
            other=deadwood(self.hands[1-p]) if knock==0 else layoff_score(self.hands[1-p],groups)
            self.revealed=self.hands[1-p][:]
            if knock==0:winner,score=p,25+other
            elif other<=knock:winner,score=1-p,25+knock-other
            else:winner,score=p,other-knock
            self.score_win(winner,score,f'Knocker deadwood {knock}; defender after allowed layoffs {other}.');return
        if len(self.stock)<=2:self.end_hand('Only two stock cards remain. Hand is a draw.');return
        self.turn=1-p;self.drawing=True;self.picked=None
    def choose(self,actions):
        if actions and actions[0].kind=="next":return actions[0]
        knocks=[a for a in actions if a.kind=='knock']
        if knocks:return min(knocks,key=lambda a:deadwood([c for c in self.hands[self.turn] if c.uid not in a.cards]))
        if self.drawing or self.phase=='offer':
            h=self.hands[self.turn];up=self.discard[-1]
            useful=deadwood(h+[up])<=deadwood(h)-points(up)
            kind='up' if useful else 'offer_pass' if self.phase=='offer' else 'stock'
            return next(a for a in actions if a.kind==kind)
        return min(actions,key=lambda a:deadwood([c for c in self.hands[self.turn] if c.uid not in a.cards]))
    def status(self):return super().status()+f'   Your deadwood: {deadwood(self.hands[0])}'
    def piles(self):return [('Discard',self.discard[-1:]),('Defender at showdown',self.revealed)]
