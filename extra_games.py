"""Mouse-driven views for the additional solitaire and trick-taking games."""
from solitaire import Solitaire
from trick_games import TrickGame
import random
import textwrap

EXTRA_RULES = {
 'Klondike': [
  'Draw-one solitaire with unlimited stock passes. Build all four foundations Ace to King by suit.',
  'Tableau columns build downward in alternating colors. Only Kings may enter empty columns.',
  'Drag a face-up card or sequence onto a column or foundation; click the stock to draw.',
  'An exposed face-down card flips automatically. Foundation cards can move back to the tableau.',
  'Auto to ace moves one eligible card to a foundation; Undo reverses moves, flips and draws.',
  'Hint shows a legal move, not a guaranteed solution. New deals are random, not guaranteed winnable.'],
 'FreeCell': [
  'All cards start face up in eight columns. Build four foundations Ace to King by suit.',
  'Columns build downward in alternating colors. Any card may fill an empty column.',
  'Four free cells each hold one card. Drag cards or sequences onto their destinations.',
  'Moving a sequence requires spare space: (empty free cells + 1) x 2^(other empty columns).',
  'The destination column is excluded from that count. Foundation cards may move back.',
  'Use Hint, Undo and Auto to ace. Random deals are not guaranteed winnable.'],
 'Spider (1 suit)': [
  'One-suit Spider uses 104 spade cards in ten columns, with five stock deals of ten cards.',
  'Build downward by rank. Drag a descending face-up sequence onto its destination.',
  'Any card or valid sequence may fill an empty column. Complete King-to-Ace runs are removed.',
  'Remove eight runs to win. Deal row adds one face-up card to every column.',
  'Every column must contain a card before dealing a row. Revealed hidden cards flip automatically.',
  'Undo and Hint are available. This beginner variant has one suit only.'],
 'Hearts': [
  'You play three computer opponents. Lowest score wins when someone reaches 100.',
  'Each heart is 1 penalty point; Queen of Spades is 13. Taking all 26 gives each opponent 26.',
  'Pass three cards left, right, across, then keep your hand; this cycle repeats.',
  'The Two of Clubs leads the first trick. Follow suit if possible; highest led-suit card wins.',
  'No penalty cards on the first trick unless your remaining hand contains only penalty cards.',
  'Hearts cannot be led until a heart has been discarded, unless you hold only hearts.',
  'Drag a highlighted card into the center, or click it. Collect trick advances play.',
  'A tie for lowest at the finish continues play. Opponents use simple, non-cheating strategies.'],
 'Spades': [
  'You and North partner against West and East. Spades always trump; Aces are high.',
  'Bid 0 (nil) to 13 on your turn. Your team must make its combined non-nil bid.',
  'Follow suit if possible. Otherwise any card may be played. Highest trump wins the trick;',
  'with no trump, highest card of the led suit wins. Spades cannot lead until broken or only suit left.',
  'Made bid: 10 points per bid trick; extra tricks: 1 point and 1 bag each. Missed bid: -10 per bid trick.',
  'Nil succeeds for +100 or fails for -100. Failed-nil tricks are bags, not partner contract tricks.',
  'Every 10 bags costs 100 points. Target 500; -500 loses; higher score wins if both finish.',
  'No blind nil, jokers or passing. Left of dealer leads. A tied finish continues another hand.',
  'Drag a legal card into the center, or click it. Collect trick continues; Next hand keeps scores.']}


class ExtraView:
    def __init__(self, app, name, card_type, deck_type):
        self.a, self.name = app, name
        self.selected = None
        self.hint_dest = None
        self.last_ai = 0
        self.bid_value = 3
        self.active_clip = None
        self.drop_zones = []
        self.is_trick = name in ('Hearts', 'Spades')
        if self.is_trick:
            self.model = TrickGame(name, lambda: deck_type().cards)
        else:
            cards = deck_type().cards
            if name == 'Spider (1 suit)':
                cards = [card_type(r, 'spades') for _ in range(8) for r in range(1,14)]
                random.shuffle(cards)
            self.model = Solitaire(name, cards)

    def tick(self):
        if not self.is_trick: return
        now = self.a.pg.time.get_ticks()
        if now-self.last_ai >= 650:
            self.model.ai_step()
            self.last_ai = now

    def clear(self):
        self.selected = self.hint_dest = None

    def undo(self):
        self.model.undo()
        self.clear()

    def draw_stock(self):
        self.model.draw()
        self.clear()

    def hint(self):
        move = self.model.hint()
        if move:
            self.selected, self.hint_dest = move
            src, dst = move
            card = self.model.source_cards(src)[0]
            target = f'column {dst[1]+1}' if dst[0]=='col' else f'{dst[1]} foundation' if dst[0]=='foundation' else f'free cell {dst[1]+1}'
            self.model.message = f'Move {str(card).replace("_of_", " ")} to {target}.'
        else:
            self.model.message = 'No tableau/cell/foundation move found. Try the stock if available, or Undo.'

    def slot(self, x, y, key, label='', width=84, height=112):
        a = self.a
        rect = a.pg.Rect(x,y,width,height)
        a.pg.draw.rect(a.canvas, a.color('slot'), rect, 2, border_radius=7)
        if label:
            font = a.appearance.fit(label,width-12,30,small=True)
            a.canvas.blit(font.render(label, True, a.color('muted')), (x+7,y+height//2-7))
        hit=rect.clip(self.active_clip) if self.active_clip is not None else rect
        if hit.width and hit.height:a.hits.append((hit, ('extra', key)))
        if key[0]=='dest' and key[1] in ('cell','foundation'):self.drop_zones.append((key[1:],rect))
        if self.hint_dest and key[0] == 'dest' and key[1:] == self.hint_dest:
            a.pg.draw.rect(a.canvas,a.color('accent'),rect.inflate(4,4),3)

    def card(self, card, x, y, key=None, hidden=False, selected=False, width=84, height=112):
        self.a.card(card,x,y,('extra',key) if key else None,hidden,selected,height,width,clip=self.active_clip)

    def draw(self):
        if self.is_trick: self.draw_tricks()
        else: self.draw_solitaire()
        # Wrap status so it never spills beyond the window.
        lines = textwrap.wrap(self.model.message, width=108)
        for i, line in enumerate(lines[:2]): self.a.text(line, 28, 742+i*24, small=True)

    def draw_solitaire(self):
        a, m = self.a, self.model
        a.button('Undo', 25, 125, self.undo, 105)
        a.button('Hint', 140, 125, self.hint, 105)
        a.button('Clear', 255, 125, self.clear, 105)
        if self.name != 'Spider (1 suit)':
            a.button('Auto to ace', 370, 125, lambda: (m.auto_one(), self.clear()), 155)
            a.text(f'Foundation cards: {sum(map(len,m.foundations.values()))}/52', 565, 134)
        else:
            a.button('Deal row', 370, 125, self.draw_stock, 145)
            a.text(f'Completed runs: {m.completed}/8     Stock rows: {len(m.stock)//10}', 555, 134)
        d=a.layout.solitaire(m);w,h=d['w'],d['h']
        self.drop_zones=[];self.active_clip=None
        if self.name == 'Klondike':
            waste_x=35+w+36*a.layout.side
            self.slot(35,185,('stock',),'Draw',w,h)
            if m.stock:self.card(m.stock[-1],35,185,('stock',),hidden=True,width=w,height=h)
            a.text(f'{len(m.stock)} stock',35,185+h+8,small=True)
            self.slot(waste_x,185,('dest','waste',0),'Waste',w,h)
            if m.waste:self.card(m.waste[-1],waste_x,185,('source','waste',0,0),selected=self.selected==('waste',0,0),width=w,height=h)
        elif self.name == 'FreeCell':
            gap=min(28*a.layout.side,max(6,(520-4*w)/3))
            for i,c in enumerate(m.cells):
                x=25+i*(w+gap)
                self.slot(x,185,('dest','cell',i),'Free',w,h)
                if c:self.card(c,x,185,('source','cell',i,0),selected=self.selected==('cell',i,0),width=w,height=h)
        if self.name != 'Spider (1 suit)':
            gap=min(31*a.layout.side,max(6,(520-4*w)/3));left=min(600,1070-(4*w+3*gap))
            for n,(suit,pile) in enumerate(m.foundations.items()):
                x=left+n*(w+gap)
                self.slot(x,185,('dest','foundation',suit),suit,w,h)
                if pile:self.card(pile[-1],x,185,('foundation',suit),selected=self.selected==('foundation',suit,0),width=w,height=h)
        previous_clip=a.canvas.get_clip()
        for i,col in enumerate(m.cols):
            x=d['left']+i*d['step']
            a.text(str(i+1),x+w/2-8,d['top']-26,small=True)
            self.drop_zones.append((('col',i),a.pg.Rect(round(x),d['top'],w,a.layout.view.height)))
            self.active_clip=a.layout.view;a.canvas.set_clip(self.active_clip)
            column_height=max(h,(len(col)-1)*d['stack']+h)
            column_offset=min(a.layout.offset,max(0,column_height-a.layout.view.height))
            y=d['top']-column_offset
            self.slot(x,y,('dest','col',i),'Empty',w,h)
            for j,c in enumerate(col):
                selected=self.selected is not None and self.selected[0]=='col' and self.selected[1]==i and j>=self.selected[2]
                self.card(c,x,y+j*d['stack'],('tableau',i,j),hidden=j<m.hidden[i],selected=selected,width=w,height=h)
            if self.hint_dest==('col',i):a.pg.draw.rect(a.canvas,a.color('accent'),a.pg.Rect(x-4,d['top'],w+8,a.layout.view.height),3)
            a.canvas.set_clip(previous_clip);self.active_clip=None
        a.layout.draw_scrollbar()
        if m.won:
            a.text('SOLITAIRE COMPLETE!',350,680,True,color=(255,220,110))

    def reveal_destination(self,dest):
        if dest[0]!='col':return
        d=self.a.layout.solitaire(self.model)
        height=max(d['h'],(len(self.model.cols[dest[1]])-1)*d['stack']+d['h'])
        self.a.layout.offset=min(self.a.layout.maximum,max(self.a.layout.offset,height-self.a.layout.view.height))

    def click(self, key):
        if self.is_trick:
            self.click_trick(key)
            return
        m=self.model
        if key[0]=='stock': self.draw_stock(); return
        if key[0]=='dest':
            if self.selected and m.move(self.selected,key[1:]): self.reveal_destination(key[1:]);self.clear()
            return
        if key[0]=='foundation':
            suit=key[1]
            if self.selected:
                if m.move(self.selected,('foundation',suit)): self.clear()
            else: self.selected=('foundation',suit,0)
            return
        if key[0]=='tableau':
            _,i,j=key
            if self.selected and self.selected[0:2]!=('col',i):
                if m.move(self.selected,('col',i)): self.reveal_destination(('col',i));self.clear()
                return
            source=('col',i,j)
        else: source=key[1:]
        if source==self.selected: self.clear()
        elif m.source_cards(source):
            self.selected=source
            self.hint_dest=None
            m.message='Selected. Click a destination; click selected card again to clear.'
        else: m.message='Choose a face-up descending sequence, or a single exposed card.'

    def draw_tricks(self):
        a,m=self.a,self.model
        north='North' if self.name=='Hearts' else 'North / your partner'
        a.text(f'Hand {m.hand_number}   Trick {min(13,m.trick_number+1)}/13',30,128)
        if self.name=='Hearts':
            a.text('Scores (lower wins): '+'   '.join(f'{n}: {v}' for n,v in zip(('You','West','North','East'),m.scores)),30,165)
        else:
            a.text(f'You + North: {m.scores[0]} ({m.bags[0]} bags)     West + East: {m.scores[1]} ({m.bags[1]} bags)',30,165)
        if m.phase in ('hand_end','match_end'):
            a.pg.draw.rect(a.canvas,a.color('panel'),(180,230,740,350),border_radius=12)
            a.text('Match complete' if m.phase=='match_end' else 'Hand results',215,255,True)
            for n,line in enumerate(m.round_summary): a.text(line,215,320+n*40,small=True)
            if m.phase=='hand_end': a.button('Next hand',800,610,self.next_hand,190)
            else: a.text('Use New match above to play again.',255,635)
            return
        hand=a.layout.hand(len(m.hands[0]))
        table_w,table_h=a.layout.size(74,103,cap=120/103)
        self.table_positions=((490+(74-table_w)/2,min(430,hand['y']-table_h-12)),
                              (360+(74-table_w)/2,340),(490+(74-table_w)/2,275),(620+(74-table_w)/2,340))
        labels=('You','West',north,'East')
        positions=((480,565),(45,285),(430,210),(825,285))
        for p in (1,2,3):
            x,y=positions[p]
            bid = '' if self.name=='Hearts' else '   Bid: '+('?' if m.bids[p] is None else 'Nil' if m.bids[p]==0 else str(m.bids[p]))
            a.text(labels[p]+bid,x,y,small=True,color=(255,217,108) if m.turn==p and m.phase in ('play','bid') else (240,243,232))
            a.text(f'{len(m.hands[p])} cards / {m.tricks[p]} tricks'+(f' / {m.taken_points[p]} pts' if self.name=='Hearts' else ''),x,y+25,small=True)
            if m.hands[p]:
                bw,bh=a.layout.size(56,78,cap=1.15)
                self.card(m.hands[p][0],700 if p==2 else x+15,225 if p==2 else y+53,hidden=True,width=bw,height=bh)
        # Current trick stays visible until the human clicks Collect.
        for p,c in m.trick:
            x,y=self.table_positions[p]
            self.card(c,x,y,width=table_w,height=table_h)
        legal=m.legal_indices(0) if m.phase=='play' else []
        for i,c in enumerate(m.hands[0]):
            x=hand['left']+i*hand['step']
            selected=i in m.selected if m.phase=='pass' else i in legal
            self.card(c,x,hand['y'],('hand',i),selected=selected,width=hand['w'],height=hand['h'])
        bid_label='' if self.name=='Hearts' else f'   Bid: {"?" if m.bids[0] is None else m.bids[0]}'
        a.text(f'You: {m.tricks[0]} tricks'+(f' / {m.taken_points[0]} pts' if self.name=='Hearts' else '')+bid_label,30,hand['y']-35,small=True)
        if m.phase=='pass':
            a.button(f'Pass ({len(m.selected)}/3)',700,min(515,hand['y']-55),self.pass_cards,180)
            a.text('Select three cards below.',335,min(530,hand['y']-29),small=True)
        elif m.phase=='bid':
            if m.turn==0:
                a.text(f'Your bid: {self.bid_value}'+(' (Nil)' if self.bid_value==0 else ''),320,515)
                a.button('-',535,min(505,hand['y']-55),lambda: self.change_bid(-1),55)
                a.button('+',600,min(505,hand['y']-55),lambda: self.change_bid(1),55)
                a.button('Confirm bid',680,min(505,hand['y']-55),self.confirm_bid,170)
            else: a.text(f'{labels[m.turn]} is bidding...',310,520)
        elif m.phase=='trick_end': a.button('Collect trick',810,min(510,hand['y']-55),self.collect,180)
        elif m.turn==0: a.text('Your turn: click a highlighted card.',335,min(550,hand['y']-30),small=True)
        else: a.text(f'{labels[m.turn]} is thinking...',335,min(550,hand['y']-30),small=True)

    def change_bid(self, delta):
        self.bid_value=max(0,min(13,self.bid_value+delta))

    def confirm_bid(self):
        if self.model.turn==0 and self.model.phase=='bid':
            self.model.bid(self.bid_value)
            self.last_ai=self.a.pg.time.get_ticks()

    def pass_cards(self):
        if not self.model.pass_cards(): self.model.message='Select exactly three cards before clicking Pass.'
        self.last_ai=self.a.pg.time.get_ticks()

    def next_hand(self):
        self.model.new_hand()
        self.last_ai=self.a.pg.time.get_ticks()

    def collect(self):
        self.model.collect()
        self.last_ai=self.a.pg.time.get_ticks()

    def click_trick(self,key):
        if key[0]!='hand': return
        m=self.model
        i=key[1]
        if m.phase=='pass':
            if i in m.selected: m.selected.remove(i)
            elif len(m.selected)<3: m.selected.append(i)
        elif m.phase=='play' and m.turn==0:
            m.play(i)
            self.last_ai=self.a.pg.time.get_ticks()
