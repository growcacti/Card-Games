"""Shared accessible table and action controls for the ordinary-deck additions."""
import textwrap
from collection_games import Eights,GoFish,OldMaid,NinetyNine,Scat,Climbing,NAMES
from rummy_games import Rummy,Gin
from durak_game import Durak
from classic_tricks import ClassicTricks
from cribbage_game import Cribbage
from piquet_game import Piquet

COLLECTION_RULES={
'Bridge':[
 'Four-board duplicate-score practice with three computer players; you and North are partners. A 52-card deck deals 13 each. Aces are high.',
 'Bid a level and strain, pass, double an opposing contract, or redouble. Each new bid must outrank the last. Three passes after a bid end the auction; four initial passes pass out.',
 'The first player of the winning partnership to bid the final strain declares. The opposite hand is dummy, exposed after the opening lead. You control both NS hands when your side declares.',
 'Follow suit if possible. Highest trump wins; otherwise highest led-suit card wins. Contract target is six plus the bid level.',
 'Automatic duplicate scoring includes vulnerability, game/slam bonuses, doubles, overtricks and undertricks. Four boards use none / NS / EW / both vulnerable. Highest signed NS/EW total wins.',
 'Computer bidding uses simple natural point-count decisions, without a partnership convention system. This is offline practice, with no claim of expert bidding.'],
'Rummy':[
 'Two players, 10 cards each, standard 52-card deck. Draw stock or take the top discard, optionally meld or lay off, then discard. No jokers.',
 'A meld is three or four equal ranks, or three or more consecutive cards of one suit. Aces are low only. Select all meld cards, then Lay meld.',
 'Lay off a single card onto any displayed meld, including an opponent’s. You cannot immediately discard the card just taken from the discard pile.',
 'Empty your hand, by melding, laying off or discarding, to score the opponent’s remaining cards: Ace 1, faces 10, others face value. First to 100 wins. Exhausting stock draws the hand.'],
'Gin Rummy':[
 'Two players, 10 cards each. Aces low; sets of three/four equal ranks and suited runs of at least three form melds. Cards stay concealed until a knock.',
 'The nondealer may take the opening upcard or pass; dealer gets the next offer. After two passes, nondealer draws stock. Then draw stock or discard and discard one card each turn.',
 'The just-picked discard cannot be discarded immediately. Knock is offered only when your post-discard deadwood is 10 or less. Automatic meld selection minimizes deadwood.',
 'Gin (zero deadwood) scores 25 plus defender deadwood; no layoffs allowed. Otherwise the defender may meld and lay off onto your melds. You score the deadwood difference.',
 'If defender deadwood is no greater, defender undercuts for 25 plus the difference. Two stock cards remaining ends a drawn hand. First to 100 wins; no additional match cash bonuses.'],
'Euchre':[
 'Four players in partnerships, using 9, 10, J, Q, K, A of each suit (24 cards). Five cards each, four-card kitty. First team to 10 wins.',
 'First bidding round may order the upcard suit as trump; dealer picks it up and discards. After four passes, choose another suit. Second-round dealer must call (stick the dealer).',
 'A caller may go alone, sitting their partner out. Left of dealer leads, skipping the inactive player.',
 'Right bower (trump Jack) is highest; same-color Jack is left bower, second highest and counts as trump. Then A, K, Q, 10, 9. Follow effective suit if possible.',
 'Makers taking 3–4 tricks score 1; all five score 2, or 4 when alone. If makers take fewer than three, defenders score 2.'],
'Cribbage':[
 'Two players, six cards each. Select two for the dealer’s crib. A starter is cut; a Jack starter scores dealer two. Dealer alternates. First to 121 wins immediately.',
 'Nondealer pegs first. Play cards without exceeding a running total of 31; Ace 1, faces 10. Go is available when no card fits. The last card scores one unless it made 31.',
 'During pegging: 15 or 31 scores 2; consecutive pairs / triples / quads score 2 / 6 / 12. A consecutive run at the end of the sequence scores its length. Order within the run may vary.',
 'Reset after 31 or when neither player can continue. Player after the last player leads the reset if able. Hand counting: nondealer, dealer, then dealer’s crib.',
 'Count every 15 for 2, every pair for 2 and all longest runs with multiplicity. Hand flush scores 4, or 5 with starter; crib flush needs all five. A hand Jack matching starter suit scores 1.',
 'Scoring and Go are automatic; no muggins. The progress scores replace a physical scoring board.'],
'Oh Hell':[
 'Four players, standard deck. Nineteen hands: 1 through 10 cards, then 9 down to 1. Next stock card sets trump. Aces high.',
 'Each player bids predicted tricks. Dealer bids last and may not make all bids total the number of tricks (the hook rule).',
 'Left of dealer leads. Follow suit if possible; highest trump, or highest led-suit card, wins and leads next.',
 'This collection’s scoring: exactly your bid scores 10 plus that bid; otherwise zero. Highest score after nineteen hands wins; ties share the result.'],
'Piquet':[
 'Two players, 32 cards (7 through Ace), twelve cards each. Nondealer is elder. Elder exchanges 1–5 cards; younger exchanges 1 to the remaining talon count.',
 'Declarations score automatically: point is the longest suit, ties by card total (Ace 11, faces 10). Winner scores suit length. Exact equality scores neither.',
 'Best sequence wins by length, then high card. Winner scores all runs: three = 3, four = 4, five or more = length + 10. Best set: four beats three; ties use rank. Only 10 through Ace count; triples score 3, quads 14.',
 'Initial no-face-card hand scores carte blanche 10. Reaching 30 in declarations before the other scores gives repique +60; otherwise reaching 30 in play before the other scores gives pique +30. They do not stack.',
 'No trump, Ace high, follow suit. Each lead scores 1; a follower winning scores 1. Last trick adds 1. Majority of tricks adds 10, or taking all twelve adds 40.',
 'Six deals, higher total wins; tied totals continue up to eight deals, then may draw. Automatic declarations replace verbal challenges; no monetary rubicon settlement.'],
'Scat (31)':[
 'This is the linked 31-point draw/discard game, not German Skat. Three players, standard deck, three cards and three lives each.',
 'Only cards of one suit combine: Ace 11, faces 10, others face value. Your best suit is your score. Draw stock or top discard, then discard one.',
 'Knock instead of drawing to give each other active player one final turn. Lowest totals lose one life; a sole losing knocker loses two. Tied lowest players all lose one.',
 'A completed 31 ends the round immediately: all other players lose one life. This variant has no extra life after zero and no three-of-a-kind bonus. Last player with a life wins.'],
'Whist':[
 'Four players in partnerships, standard deck, thirteen cards each. Dealer’s last card indicates trump and remains in their hand. Aces high.',
 'Left of dealer leads. Follow suit if possible; otherwise any card. Highest trump wins; without trump, highest led-suit card wins. Trick winner leads next.',
 'The partnership with more than six tricks scores one per trick over six. First team to seven points wins. No bidding or honors bonus.'],
'President':[
 'Four players, full ordinary deck. Rank order 3 low through Ace, then 2 high. No jokers, revolution or special-card powers.',
 'Lead a single card or two, three or four of one rank. Other players beat it with the same number at a higher rank, or pass. Passing does not bar later re-entry.',
 'When all other active players pass, the last player leads a new group. If they already emptied their hand, the next active player leads.',
 'Finish first to become President, second Vice, third and last lower ranks. This practice session scores 3 / 2 / 1 / 0 over five deals.',
 'Before later deals, last gives President two best cards, third gives Vice one best. President and Vice choose any equal-count returns after receiving. First deal starts with 3 of Clubs; later President leads.'],
'Big Two':[
 'Four players, thirteen cards each, full deck. Rank 3 low through Ace then 2; suits diamonds, clubs, hearts, spades from low to high. First play must include 3 of Diamonds.',
 'Play singles, pairs, triples or five-card poker combinations. Beat the same card count, or pass; you may re-enter later. Three consecutive passes clear the table.',
 'Five-card order: straight, flush, full house, four-of-a-kind with kicker, straight flush. Compare straight top rank/suit; flush ranks descending then suit; full house by triple; four-of-a-kind by quad.',
 'This variant’s straights run 3–7 up to 10–Ace only: no 2s or wrapping. First empty hand wins this deal.'],
'Durak':[
 'Two-player non-transfer Durak. Use 6 through Ace of each suit (36 cards); six each. Bottom stock card indicates trump. Lowest trump holder attacks first.',
 'Defend with a higher card of the same suit or a trump over a nontrump. Otherwise take the table. Select a card, then Attack or Defend.',
 'Extra attacks must match a rank already on the table. Maximum attacks is six or defender’s starting hand size, whichever is less. After Take, attacker may add matching cards before Finish attack.',
 'Successful defense discards the table and reverses roles. Taking keeps the same attacker. Refill attacker first, then defender, to six while stock lasts. No transfers.',
 'Once stock is empty, the first empty hand is safe; the remaining player is the Durak. Simultaneously empty hands draw.'],
'Ninety-Nine':[
 'This is the linked counting game, not the European trick-taking game. Three players, three cards and three lives each. Keep the count at or below 99.',
 'Play one card then draw one: ordinary cards add face value; J/Q add 10. Ace adds 1 or 11, chosen with the action button.',
 '4 reverses direction without adding; 9 skips the next player without adding; 10 subtracts 10; King sets the total to 99. Subtraction can take the count below zero.',
 'If no card can be played, lose one life and reset the deal/count. Zero lives eliminates you. Last remaining player wins.'],
'Crazy Eights':[
 'Two players, full ordinary deck, seven cards each. Match top discard rank or active suit. Any 8 is wild: select it, then choose the new suit.',
 'Draw one at a time until you can play, or play a legal card already in hand. Recycle covered discards when stock runs out. Both blocked ends a drawn hand.',
 'Empty hand scores opponent’s remaining cards: 8 = 50, faces = 10, Ace = 1, others face value. First to 200 wins. No extra attack-card rules.'],
'Mau Mau':[
 'Two players, 32 ordinary cards (7 through Ace), five cards each. Match rank or suit. Jack is wild and chooses a suit; no Jack may be played on a Jack.',
 '7 makes the next player draw two; another 7 stacks the penalty. Taking the penalty ends the turn. 8 skips the opponent. Otherwise draw once if needed, then play or pass.',
 'The game announces Mau automatically. First empty hand scores remaining opposing cards: Jack 20, Ace 11, other faces 10, others face value. Finishing on Jack doubles the score.',
 'This collection’s match target is 150. No spoken-call penalties.'],
'Go Fish':[
 'Two players, full deck, seven cards each. Ask for a rank you hold. Opponent must give all cards of that rank; if received, ask again.',
 'Otherwise Go Fish draws one. If it matches the requested rank, ask again; otherwise play passes. Books of all four cards of a rank are laid down automatically.',
 'An empty hand refills up to seven cards while stock lasts. Most books when all thirteen are complete wins. Ties share the result.'],
'Old Maid':[
 'Four players, ordinary deck with Queen of Clubs removed (51 cards). All rank pairs are discarded automatically, regardless of suit.',
 'Draw a numbered face-down card from the next active player clockwise. Any new pair is removed. Empty hands are safe and skipped.',
 'The last player holding the unmatched Queen is the Old Maid and loses. Every other player wins. Numbered choices reveal no card identities.']}

DESCRIPTIONS={
'Bridge':'Partnership auction / dummy / duplicate scoring', 'Rummy':'Draw, meld and lay off / first to 100',
'Gin Rummy':'Knock / gin / undercuts / exact deadwood', 'Euchre':'24-card subset / bowers / going alone',
'Cribbage':'Pegging / automatic counting / first to 121', 'Oh Hell':'Predict tricks / nineteen-hand session',
'Piquet':'32-card subset / exchanges / declarations', 'Scat (31)':'Three-card same-suit totals / three lives',
'Whist':'Partnership tricks / first team to seven','President':'Climb ranks / exchange cards / five deals',
'Big Two':'Singles, groups and five-card poker plays','Durak':'36-card subset / attack and defend',
'Ninety-Nine':'Keep the running count at or below 99','Crazy Eights':'Match rank or suit / wild eights',
'Mau Mau':'32-card subset / wild Jacks / draw and skip','Go Fish':'Ask for ranks / collect four-card books','Old Maid':'51 ordinary cards / avoid the last Queen'}


def make_game(name,deck):
    if name in ('Bridge','Whist','Euchre','Oh Hell'):return ClassicTricks(deck,name)
    factories={'Rummy':Rummy,'Gin Rummy':Gin,'Cribbage':Cribbage,'Piquet':Piquet,'Scat (31)':Scat,'Ninety-Nine':NinetyNine,'Go Fish':GoFish,'Old Maid':OldMaid,'Durak':Durak}
    if name in factories:return factories[name](deck)
    if name in ('President','Big Two'):return Climbing(deck,name=='Big Two')
    return Eights(deck,name=='Mau Mau')


class CollectionView:
    def __init__(self,app,name,deck):
        self.a=app;self.name=name;self.model=make_game(name,deck);self.selected=set();self.last_ai=0;self.action_page=0;self.pile_page=0;self.cache=None
    def choices(self):
        if self.cache is None:self.cache=self.model.actions(self.model.turn)
        return self.cache
    def clear(self):self.selected.clear();self.action_page=0
    def click(self,uid):
        if not self.model.controlled(self.model.turn) or not any(a.cards for a in self.choices()):return
        if uid in self.selected:self.selected.remove(uid)
        else:self.selected.add(uid)
        self.action_page=0
    def perform(self,action):
        if self.model.apply(action):self.clear();self.cache=None;self.last_ai=self.a.pg.time.get_ticks()
    def tick(self):
        now=self.a.pg.time.get_ticks()
        if now-self.last_ai>=650 and not self.model.controlled(self.model.turn):
            choices=self.choices()
            if choices:self.perform(self.model.choose(choices))
            self.last_ai=now
    def drop(self,cards):
        self.selected={c.uid for c in cards};actions=[a for a in self.choices() if a.cards and set(a.cards)==self.selected]
        if not actions:return False
        if len(actions)==1:self.perform(actions[0])
        else:self.model.message='Choose an action above for the selected card(s).'
        return True
    def browse(self,total):
        self.pile_page=(self.pile_page+1)%total
        self.a.effects.quiet_once=True;self.a.feedback.quiet_once=True
    def visible_hand(self):
        m=self.model
        return m.turn if m.controlled(m.turn) and m.phase not in ('hand_end','match_end','trick_end') else 0
    def draw(self):
        a,m=self.a,self.model
        a.text(m.status(),30,128,small=True,max_width=1035)
        phase=m.phase.replace('_',' ').title()
        label='Match complete' if m.phase=='match_end' else 'Hand complete' if m.phase=='hand_end' else f'{NAMES[m.turn]}: {phase}'
        a.text(label,30,161,color=a.color('accent'),max_width=650)
        a.button('Clear selection',790,158,self.clear,245)
        controlled=m.controlled(m.turn)
        options=[v for v in self.choices() if (not v.cards and not self.selected) or (v.cards and set(v.cards)==self.selected)] if controlled else []
        pages=max(1,(len(options)+5)//6);self.action_page=min(self.action_page,pages-1)
        for i,action in enumerate(options[self.action_page*6:self.action_page*6+6]):
            a.button(action.label,30+(i%3)*335,210+(i//3)*48,lambda action=action:self.perform(action),320)
        if pages>1:
            a.button('< Actions',30,307,lambda:setattr(self,'action_page',(self.action_page-1)%pages),145)
            a.text(f'Page {self.action_page+1}/{pages}',190,316,small=True)
            a.button('Actions >',330,307,lambda:setattr(self,'action_page',(self.action_page+1)%pages),145)
        elif not options and controlled and m.phase!='match_end':
            a.text('Select card(s) below to see matching actions; Clear shows other choices.',30,311,small=True,max_width=1000)
        elif not controlled:a.text(f'{NAMES[m.turn]} is thinking...',30,311,small=True)
        handplayer=self.visible_hand()
        # Opponent counts never reveal concealed identities.
        for i,p in enumerate(q for q in range(m.players) if q!=handplayer):
            a.text(f'{NAMES[p]}: {len(m.hands[p])} cards',30+i*335,360,small=True)
        piles=m.piles()
        if self.name=='Bridge' and m.dummy_open and m.dummy!=handplayer:piles.append(('Dummy / '+NAMES[m.dummy],m.hands[m.dummy]))
        if handplayer!=0:piles.append(('Your other hand',m.hands[0]))
        pilepages=max(1,(len(piles)+1)//2);self.pile_page%=pilepages
        if pilepages>1:
            a.button(f'Table {self.pile_page+1}/{pilepages} >',835,350,lambda:self.browse(pilepages),200)
        bottom_ids={c.uid for c in m.hands[handplayer]}
        for i,(title,cards) in enumerate(piles[self.pile_page*2:self.pile_page*2+2]):
            cards=[c for c in cards if c.uid not in bottom_ids]
            x=35+i*525;a.text(title,x,398,small=True)
            w,h=a.layout.size(70,98,cap=1.15)
            step=min(w+7*a.layout.side,(475-w)/max(1,len(cards)-1))
            for j,c in enumerate(cards):a.card(c,x+j*step,425,width=w,height=h)
        h=m.hands[handplayer];d=a.layout.hand(len(h))
        if m.phase in ('hand_end','match_end') and not h:a.text('Use Next hand or New match above.',35,605)
        else:
            a.text(f'{NAMES[handplayer]}'+(' / North is your partner' if m.players==4 and self.name in ('Bridge','Whist','Euchre') else '')+f' — {len(self.selected)} selected',30,d['y']-33,small=True)
            for i,c in enumerate(h):
                key=('collection',c.uid) if controlled and handplayer==m.turn else None
                a.card(c,d['left']+i*d['step'],d['y'],key,selected=c.uid in self.selected,width=d['w'],height=d['h'])
        message=m.message or 'Select cards to show their actions. Drag selected cards to the center to play.'
        for i,line in enumerate(textwrap.wrap(message,110)[:2]):a.text(line,28,742+i*24,small=True)
