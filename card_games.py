"""Twenty-eight offline card games sharing a reusable card model and artwork cache."""
# Route direct launches through the error-reporting entry point before importing game modules.
if __name__ == '__main__':
    from start_game import main
    raise SystemExit(main())

from dataclasses import dataclass, field
from pathlib import Path
from itertools import combinations, count
import random
import textwrap
from native_diagnostics import mark as startup_mark
from game_saves import GameSaves
from window_settings import WindowSettings
from collection_view import COLLECTION_RULES, DESCRIPTIONS, CollectionView
from extra_games import EXTRA_RULES, ExtraView
from card_effects import CardEffects, DragController
from game_feedback import CardSounds, GameFeedback
from settings_menu import Preferences, SettingsMenu
from appearance import Appearance, mix
from card_layout import CardLayout
from collections import Counter

SUITS = ('clubs', 'spades', 'hearts', 'diamonds')
NAMES = {1: 'ace', 11: 'jack', 12: 'queen', 13: 'king'}

_card_ids = count()

def reserve_card_ids(highest):
    global _card_ids
    unused=next(_card_ids)
    _card_ids=count(max(unused,highest+1))


@dataclass(frozen=True)
class Card:
    rank: int
    suit: str
    uid: int = field(default_factory=lambda: next(_card_ids), compare=False, repr=False)

    def __str__(self):
        return f'{NAMES.get(self.rank, str(self.rank))}_of_{self.suit}'

class Hand:
    def __init__(self, label=''):
        self.label, self.cards = label, []

    def __len__(self):
        return len(self.cards)

    def __getitem__(self, index):
        return self.cards[index]

    def add_card(self, card):
        self.cards.append(card)

class Deck(Hand):
    def __init__(self):
        super().__init__('Deck')
        self.cards = [Card(r, s) for s in SUITS for r in range(1, 14)]
        random.shuffle(self.cards)

    def pop_card(self):
        return self.cards.pop() if self.cards else None

    def deal_cards(self, hand, count):
        for _ in range(min(count, len(self))):
            hand.add_card(self.pop_card())

def eleven_valid(cards):
    return (len(cards) == 2 and all(c.rank <= 10 for c in cards)
            and sum(c.rank for c in cards) == 11) or (
            len(cards) == 3 and sorted(c.rank for c in cards) == [11, 12, 13])

def eleven_moves(board):
    available = [i for i, c in enumerate(board) if c]
    return [group for n in (2, 3) for group in combinations(available, n)
            if eleven_valid([board[i] for i in group])]

def blackjack_total(cards):
    total = sum(11 if c.rank == 1 else min(c.rank, 10) for c in cards)
    aces = sum(c.rank == 1 for c in cards)
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total

def poker_score(cards):
    if len(cards) != 5 or any(c is None for c in cards): return ('Incomplete', 0)
    ranks = sorted(14 if c.rank == 1 else c.rank for c in cards)
    groups = sorted(Counter(ranks).values(), reverse=True)
    flush = len({c.suit for c in cards}) == 1
    straight = len(set(ranks)) == 5 and (ranks[-1]-ranks[0] == 4 or ranks == [2,3,4,5,14])
    if straight and flush: return ('Royal flush', 100) if ranks == [10,11,12,13,14] else ('Straight flush', 75)
    if groups == [4,1]: return ('Four of a kind', 50)
    if groups == [3,2]: return ('Full house', 25)
    if flush: return ('Flush', 20)
    if straight: return ('Straight', 15)
    if groups == [3,1,1]: return ('Three of a kind', 10)
    if groups == [2,2,1]: return ('Two pairs', 5)
    if groups == [2,1,1,1]: return ('One pair', 2)
    return ('High card', 0)


RULES = {
    'Eleven Out': ['Remove all 52 cards to win. Select cards, then click Remove.',
                   'Select two number cards totaling 11. Ace = 1.',
                   'Or select one Jack, one Queen and one King (any suits).',
                   'Empty spaces refill automatically. No available move ends the deal.',
                   'Hint highlights a move. Undo reverses your last removal.'],
    'Blackjack': ['Get closer to 21 than the dealer without going over.',
                  'Ace = 1 or 11; picture cards = 10. Hit draws; Stand ends your turn.',
                  'Dealer stands on all 17s. A two-card 21 beats other 21s.',
                  'Ties push. Practice only: no money, splits, doubling or insurance.'],
    'Memory': ['Find 12 pairs among 24 face-down cards.',
               'A pair has the same rank, regardless of suit.',
               'Click two cards. Mismatches turn back after a short pause.',
               'Matched pairs remain visible. Fewer attempts is better.'],
    'Higher or Lower': ['Guess whether the next card has a higher or lower rank.',
                        'Ace is low (1); Jack = 11, Queen = 12, King = 13.',
                        'Equal ranks are a push: keep your streak.',
                        'A wrong guess resets the streak. Play through all 52 cards.']}

RULES['Pyramid 13'] = [
    'Clear the 28-card pyramid. Only uncovered pyramid cards are playable.',
    'Select a pair totaling 13, then Remove. A King (13) goes alone.',
    'Ace=1, Jack=11, Queen=12. Use the waste top with pyramid cards.',
    'Draw flips one stock card. One pass only; no redeals.',
    'Undo reverses a removal or draw. New deal restarts when blocked.']
RULES['Poker Squares'] = [
    'Place 25 cards into a 5 x 5 grid. Click an empty space for the next card.',
    'Cards cannot move after placement, except through Undo.',
    'All five rows and five columns score; diagonals do not.',
    'American scoring: royal flush 100; straight flush 75; four of a kind 50;',
    'full house 25; flush 20; straight 15; three of a kind 10;',
    'two pairs 5; pair 2; high card 0. Ace can be high or low in straights.']

RULES.update(EXTRA_RULES)
RULES.update(COLLECTION_RULES)

class App:
    def __init__(self, assets=None, settings_path=None, save_path=None):
        import pygame
        self.pg = pygame
        startup_mark("Initialising Pygame")
        pygame.init()
        startup_mark("Pygame "+pygame.version.ver+" / SDL "+str(pygame.get_sdl_version()))
        self.settings = Preferences(settings_path)
        startup_mark("Creating display and restoring window bounds")
        self.window = WindowSettings(self)
        startup_mark("Display ready: "+pygame.display.get_driver())
        pygame.display.set_caption('JH Card Collection')
        self.canvas = pygame.Surface((1100, 800))
        self.font = pygame.font.Font(None, 26)
        self.big = pygame.font.Font(None, 42)
        self.small = pygame.font.Font(None, 22)
        self.clock = pygame.time.Clock()
        self.assets = Path(assets) if assets else Path(__file__).resolve().parent / 'cards'
        self.images = {}
        self.game = None
        self.extra = None
        self.collection = None
        self.menu_page = 0
        self.help = False
        self.buttons, self.hits = [], []
        self.running = True
        self.settings_open = False
        self.settings_started = None
        startup_mark("Loading fonts and appearance")
        self.appearance = Appearance(self)
        self.effects = CardEffects(self)
        self.effects.enabled = self.settings['effects_enabled']
        self.drag = DragController(self)
        startup_mark("Initialising card audio")
        self.sound = CardSounds(self, settings_path=settings_path)
        self.feedback = GameFeedback(self)
        self.layout = CardLayout(self)
        self.settings_panel = SettingsMenu(self)
        startup_mark("Reading saved games")
        self.saves = GameSaves(self,save_path)
        startup_mark("Application ready")

    def color(self,role):return self.appearance.color(role)

    def text(self, message, x, y, big=False, color=None, small=False, max_width=None):
        if color is None or color==(240,243,232):color=self.color('foreground')
        if color in ((255,217,108),(255,220,110),(255,220,120)):color=self.color('accent')
        width=max_width if max_width is not None else max(30,1075-x)
        if 80<=y<=120 and x<680:width=min(width,665-x)
        height=36 if big and 80<=y<=120 else 48 if big else 26 if small else 34
        font=self.appearance.fit(str(message),width,height,big,small)
        self.canvas.blit(font.render(str(message),True,color),(x,y))

    def button(self, label, x, y, action, width=145, safe=False):
        rect=self.pg.Rect(x,y,width,40)
        fill=(39,54,67) if safe else self.color('button')
        ink=(250,250,250) if safe else self.color('button_text')
        hover=rect.collidepoint(self.canvas_pos(self.pg.mouse.get_pos()))
        if hover:fill=mix(fill,ink,.10)
        self.pg.draw.rect(self.canvas,(8,18,22),rect.move(0,3),border_radius=9)
        self.pg.draw.rect(self.canvas,fill,rect,border_radius=9)
        self.pg.draw.rect(self.canvas,mix(fill,ink,.22),rect,1,border_radius=9)
        font=self.pg.font.Font(None,26) if safe else self.appearance.fit(str(label),width-24,30)
        text=font.render(str(label),True,ink)
        self.canvas.blit(text,(x+12,y+(40-text.get_height())//2))
        self.buttons.append((rect,action))

    def card(self, card, x, y, index=None, hidden=False, selected=False, height=120, width=84, clip=None):
        key = self.settings['card_back'] if hidden else str(card)
        if key not in self.images:
            try:
                img = self.pg.image.load(str(self.assets / (key+'.png'))).convert_alpha()
                self.images[key] = self.pg.transform.smoothscale(img, (84, 120))
            except (OSError, self.pg.error):
                img = self.pg.Surface((84, 120))
                img.fill((50, 77, 130) if hidden else (250, 246, 233))
                if not hidden:
                    ink = (170, 32, 44) if card.suit in ('hearts', 'diamonds') else (25, 30, 40)
                    img.blit(self.pg.font.Font(None,26).render(NAMES.get(card.rank, str(card.rank)).upper(), True, ink), (5, 12))
                    img.blit(self.pg.font.Font(None,22).render(card.suit, True, ink), (5, 62))
                self.images[key] = img
        rect = self.pg.Rect(x, y, width, height)
        self.effects.record(card, rect, key, index, selected, hidden, clip)
        if index is not None:
            hit=rect.clip(clip) if clip is not None else rect
            if hit.width and hit.height:self.hits.append((hit, index))

    def choose_game(self,name):
        if name in self.saves.games:
            self.saves.resume(name)
        else:self.start(name)

    def start(self,name):
        self.saves.checkpoint(force=True)
        self._new_game(name)
        self.saves.failed_game=None
        self.saves.checkpoint(force=True)

    def _new_game(self, name):
        self.layout.reset()
        self.settings_open = False
        self.settings_panel.active = None
        self.drag.reset()
        self.effects.reset()
        self.feedback.reset()
        self.round_won = False
        self.game, self.help, self.done = name, False, False
        self.deck = Deck()
        self.selected, self.history = [], []
        self.message = ''
        self.score = self.streak = self.best = self.attempts = 0
        self.collection = CollectionView(self,name,lambda:Deck().cards) if name in COLLECTION_RULES else None
        self.extra = ExtraView(self, name, Card, Deck) if name in EXTRA_RULES else None
        if self.extra or self.collection: return
        if name == 'Eleven Out':
            self.board = [self.deck.pop_card() for _ in range(9)]
            self.check_eleven()
        elif name == 'Pyramid 13':
            self.board = [self.deck.pop_card() for _ in range(28)]
            self.waste = []
        elif name == 'Poker Squares':
            self.board = [None]*25
            self.current = self.deck.pop_card()
        elif name == 'Memory':
            self.board = [Card(r, s) for r in range(1, 13) for s in SUITS[:2]]
            random.shuffle(self.board)
            self.matched, self.revealed, self.hide_at = set(), [], 0
        elif name == 'Blackjack':
            self.player = [self.deck.pop_card(), self.deck.pop_card()]
            self.dealer = [self.deck.pop_card(), self.deck.pop_card()]
            if blackjack_total(self.player) == 21 or blackjack_total(self.dealer) == 21:
                self.settle()
        else:
            self.current = self.deck.pop_card()
            self.previous = None

    def check_eleven(self):
        self.done = not eleven_moves(self.board)
        self.message = ('You cleared the deck!' if all(c is None for c in self.board)
                        else 'No moves remain. Try a new deal or Undo.') if self.done else 'Select a pair totaling 11, or a Jack, Queen and King.'

    def exposed(self, i):
        if i == 28: return bool(self.waste)
        if not self.board[i]: return False
        row = next(r for r in range(7) if i < (r+1)*(r+2)//2)
        if row == 6: return True
        col = i - row*(row+1)//2
        child = (row+1)*(row+2)//2 + col
        return self.board[child] is None and self.board[child+1] is None

    def pyramid_card(self, i):
        return self.waste[-1] if i == 28 else self.board[i]

    def snapshot_pyramid(self):
        self.history.append((self.board[:], self.deck.cards[:], self.waste[:]))

    def draw_stock(self):
        if not self.done and len(self.deck):
            self.snapshot_pyramid()
            self.waste.append(self.deck.pop_card())
            self.selected = []

    def pyramid_remove(self):
        cards = [self.pyramid_card(i) for i in self.selected]
        if not (len(cards) == 1 and cards[0].rank == 13 or
                len(cards) == 2 and sum(c.rank for c in cards) == 13):
            self.message = 'Select an exposed King, or two exposed cards totaling 13.'
            return
        self.snapshot_pyramid()
        for i in self.selected:
            if i == 28: self.waste.pop()
            else: self.board[i] = None
        self.selected = []
        if not any(self.board): self.done, self.message = True, 'Pyramid cleared! You win.'
        else: self.message = 'Select uncovered cards. Draw from stock when needed.'

    def extra_undo(self):
        if not self.history: return
        if self.game == 'Pyramid 13':
            self.board, self.deck.cards, self.waste = self.history.pop()
            self.selected = []
        else:
            self.board, self.deck.cards, self.current = self.history.pop()
        self.done, self.message = False, ''

    def poker_lines(self):
        return ([self.board[r*5:r*5+5] for r in range(5)] +
                [[self.board[r*5+c] for r in range(5)] for c in range(5)])

    def remove(self):
        if not eleven_valid([self.board[i] for i in self.selected]):
            self.message = 'That selection is not a pair totaling 11 or a J/Q/K trio.'
            return
        self.history.append((self.board[:], self.deck.cards[:], self.score))
        for i in self.selected:
            self.board[i] = self.deck.pop_card()
            self.score += 1
        self.selected = []
        self.check_eleven()

    def undo(self):
        if self.history:
            self.board, self.deck.cards, self.score = self.history.pop()
            self.selected = []
            self.check_eleven()

    def hint(self):
        moves = eleven_moves(self.board)
        if moves:
            self.selected = list(moves[0])

    def settle(self):
        p, d = blackjack_total(self.player), blackjack_total(self.dealer)
        pn, dn = p == 21 and len(self.player) == 2, d == 21 and len(self.dealer) == 2
        if p > 21: result = 'Bust! Dealer wins.'
        elif d > 21: result = 'Dealer busts! You win.'
        elif pn != dn: result = 'Blackjack! You win.' if pn else 'Dealer blackjack.'
        elif p == d: result = 'Push: a tie.'
        else: result = 'You win!' if p > d else 'Dealer wins.'
        self.message, self.done = result, True
        self.round_won = p <= 21 and (d > 21 or (pn and not dn) or (pn == dn and p > d))

    def hit(self):
        if not self.done:
            self.player.append(self.deck.pop_card())
            if blackjack_total(self.player) >= 21:
                self.stand()

    def stand(self):
        if self.done: return
        if blackjack_total(self.player) <= 21:
            while blackjack_total(self.dealer) < 17:
                self.dealer.append(self.deck.pop_card())
        self.settle()

    def guess(self, higher):
        if self.done: return
        next_card = self.deck.pop_card()
        self.previous, self.current = self.current, next_card
        delta = next_card.rank - self.previous.rank
        if delta == 0: self.message = 'Same rank: push.'
        elif (delta > 0) == higher:
            self.streak += 1
            self.score += 1
            self.message = 'Correct!'
        else:
            self.streak = 0
            self.message = 'Wrong guess. Start a new streak!'
        self.best = max(self.best, self.streak)
        if not len(self.deck):
            self.done = True
            self.message += ' Deck complete!'

    def select(self, i):
        if isinstance(i,tuple) and i[0]=='collection':
            if self.collection:self.collection.click(i[1])
            return
        if i == ('poker_next',):
            self.message = 'Drag this card to an empty square, or click an empty square.'
            return
        if isinstance(i, tuple) and i[0] == 'extra':
            if self.extra: self.extra.click(i[1])
            return
        if self.done: return
        if self.game == 'Pyramid 13':
            if not self.exposed(i): return
            if i in self.selected: self.selected.remove(i)
            elif len(self.selected) < 2: self.selected.append(i)
        elif self.game == 'Poker Squares':
            if self.board[i] is not None: return
            self.history.append((self.board[:], self.deck.cards[:], self.current))
            self.board[i] = self.current
            if all(self.board):
                self.current = None
                self.done = True
                total = sum(poker_score(line)[1] for line in self.poker_lines())
                self.message = f'Grid complete! Total score: {total}. Click Rules for the scoring table.'
            else: self.current = self.deck.pop_card()
        elif self.game == 'Eleven Out':
            if i in self.selected: self.selected.remove(i)
            elif len(self.selected) < 3: self.selected.append(i)
        elif self.game == 'Memory':
            if i in self.matched or i in self.revealed or len(self.revealed) == 2: return
            self.revealed.append(i)
            if len(self.revealed) == 2:
                self.attempts += 1
                a, b = self.revealed
                if self.board[a].rank == self.board[b].rank:
                    self.matched.update(self.revealed)
                    self.revealed = []
                    if len(self.matched) == 24:
                        self.done, self.message = True, f'All pairs found in {self.attempts} attempts!'
                else: self.hide_at = self.pg.time.get_ticks() + 1000

    def open_menu(self):
        if not self.saves.checkpoint(force=True):return
        self.drag.reset()
        self.effects.reset()
        self.game = None
        self.extra = None
        self.collection = None
        self.feedback.reset()

    def toggle_effects(self):
        self.effects.toggle()
        self.settings.set('effects_enabled',self.effects.enabled)
        self.settings.save()

    def open_settings(self):
        self.drag.cancel()
        self.settings_open=True
        self.settings_started=self.pg.time.get_ticks()
        self.settings_panel.active=None
        self.settings_panel.message=''
        self.sound.stop()
        self.effects.quiet_once=True

    def close_settings(self):
        now=self.pg.time.get_ticks()
        if self.settings_started is not None and self.game=='Memory' and len(self.revealed)==2:
            self.hide_at+=now-self.settings_started
        self.settings_open=False
        self.settings_started=None
        self.settings_panel.active=None
        self.settings_panel.save()
        self.sound.apply_volume()
        self.effects.quiet_once=True
        self.feedback.quiet_once=True
        if self.extra:self.extra.last_ai=now
        if self.collection:self.collection.last_ai=now

    def toggle_help(self):
        self.drag.cancel()
        self.help = not self.help
        self.effects.flights.clear()
        self.effects.departures.clear()
        self.effects.quiet_once = True

    def draw(self, now=None):
        self.effects.begin()
        if self.settings_open:self.settings_panel.draw()
        else:self.draw_board()
        self.effects.render(now)
        self.feedback.render(self.effects.scene, self.effects.now)
        if self.saves.notice:
            self.pg.draw.rect(self.canvas,self.color('panel'),(23,769,1030,28),border_radius=5)
            self.text(self.saves.notice,30,771,small=True,max_width=1010)

    def draw_board(self):
        self.appearance.background()
        self.pg.draw.rect(self.canvas,self.color('panel'),(22,15,1038,55),border_radius=15)
        self.buttons, self.hits = [], []
        self.text('JH  /  CARD COLLECTION', 35, 25, True,max_width=390)
        self.button('FX: On' if self.effects.enabled else 'FX: Off', 480, 25, self.toggle_effects, 105)
        self.button(self.sound.label, 865, 80, self.sound.toggle, 170)
        self.button('Settings', 680, 80, self.open_settings, 165)
        if not self.game:
            self.text('Choose a game', 70, 115, True)
            if self.saves.failed_game:
                self.button('Start new: '+self.saves.failed_game,600,25,lambda:self.start(self.saves.failed_game),435)
            elif self.saves.last_game in self.saves.games:
                self.button('Continue: '+self.saves.last_game,600,25,self.saves.resume,435)
            descriptions = {
                'Eleven Out': 'Pairs to eleven / J-Q-K trios',
                'Pyramid 13': 'Uncover cards and pair to thirteen',
                'Poker Squares': 'Build ten poker hands in a 5 x 5 grid',
                'Blackjack': 'Practice against the dealer',
                'Memory': 'Find twelve matching pairs',
                'Higher or Lower': 'Predict the next card rank',
                'Klondike': 'Classic draw-one solitaire',
                'FreeCell': 'Four free cells / all cards face up',
                'Spider (1 suit)': 'Beginner Spider / eight complete runs',
                'Hearts': 'Passing / moon shots / three opponents',
                'Spades': 'Partnership bids / nil / bags'}
            names=list(RULES);pages=(len(names)+11)//12
            self.menu_page%=pages
            for n, name in enumerate(names[self.menu_page*12:self.menu_page*12+12]):
                x, y = 55+(n%2)*525, 170+(n//2)*86
                self.button(name, x, y, lambda name=name: self.choose_game(name), 465)
                self.pg.draw.line(self.canvas,self.color('accent'),(x+8,y+10),(x+8,y+30),3)
                self.text(('Resume saved game / ' if name in self.saves.games else '')+descriptions.get(name,DESCRIPTIONS.get(name,'')), x+8, y+46, small=True,max_width=455)
            self.button('< Previous',55,680,lambda:setattr(self,'menu_page',(self.menu_page-1)%pages),180)
            self.text(f'Page {self.menu_page+1}/{pages} / {len(names)} games',400,690)
            self.button('Next >',835,680,lambda:setattr(self,'menu_page',(self.menu_page+1)%pages),180)
            self.text('Autosave: each game | Select a saved game to resume | F11 fullscreen | S settings',70,748,small=True)
            return
        self.text(self.game, 35, 85, True)
        self.button('Menu', 600, 25, self.open_menu, 110)
        self.button('New match' if self.game in ('Hearts','Spades') or self.collection else 'New deal', 725, 25, lambda: self.start(self.game))
        self.button('Rules', 885, 25, self.toggle_help)
        if self.help:
            y = 160
            for rule in RULES[self.game]:
                for line in textwrap.wrap(rule, width=100):
                    self.text(line, 40, y, small=True)
                    y += 27
                y += 12
            self.text('Click Rules to return. Esc: menu. N: new deal/match. Drag to move. Right-click: cancel. FX toggles effects.', 40, 740, small=True)
            return
        if self.collection:
            self.collection.draw()
            return
        if self.extra:
            self.extra.draw()
            return
        if self.game == 'Pyramid 13':
            d=self.layout.pyramid()
            for row in range(7):
                for col in range(row+1):
                    i=row*(row+1)//2+col;c=self.board[i]
                    if c:self.card(c,427-row*d['step']/2-d['w']/2+col*d['step'],155+row*d['row_step'],i,
                                   selected=i in self.selected,width=d['w'],height=d['h'])
            self.text(f'Stock: {len(self.deck)}',840,160)
            if self.waste:self.card(self.waste[-1],850,210,28,selected=28 in self.selected,width=d['w'],height=d['h'])
            self.button('Draw stock',820,365,self.draw_stock)
            self.button('Remove',820,425,self.pyramid_remove)
            self.button('Undo',820,485,self.extra_undo)
            self.text('One pass / no redeal',790,560)
        elif self.game == 'Poker Squares':
            lines=self.poker_lines();d=self.layout.poker();view=self.layout.view
            self.text('Score: '+str(sum(poker_score(line)[1] for line in lines)),810,165)
            previous_clip=self.canvas.get_clip();self.canvas.set_clip(view)
            for i,c in enumerate(self.board):
                rect=self.layout.poker_rect(i)
                if c:self.card(c,rect.x,rect.y,width=rect.w,height=rect.h,clip=view)
                else:
                    self.pg.draw.rect(self.canvas,self.color('slot'),rect,2,border_radius=6)
                    hit=rect.clip(view)
                    if hit.width and hit.height:self.hits.append((hit,i))
            for row in range(5):
                self.text(str(poker_score(lines[row])[1]),d['left']+4*d['step']+d['w']+16,
                          150+row*d['row_step']-self.layout.offset+d['h']/3,max_width=42)
            self.canvas.set_clip(previous_clip)
            self.layout.draw_scrollbar()
            for col in range(5):self.text(str(poker_score(lines[5+col])[1]),d['left']+col*d['step']+d['w']/3,695)
            if self.current:
                w,h=self.layout.size()
                self.text('Next card',810,225)
                self.card(self.current,825,270,('poker_next',),width=w,height=h)
            self.button('Undo',800,470,self.extra_undo)
            self.text('Rows + columns',810,530)
        elif self.game == 'Eleven Out':
            self.text(f'Removed: {self.score}/52     Stock: {len(self.deck)}',340,95)
            d=self.layout.eleven()
            for i,c in enumerate(self.board):
                if c:self.card(c,d['left']+(i%3)*d['step'],160+(i//3)*d['row_step'],i,
                               selected=i in self.selected,width=d['w'],height=d['h'])
            self.button('Remove',820,200,self.remove)
            self.button('Hint',820,260,self.hint)
            self.button('Undo',820,320,self.undo)
            self.button('Clear selection',795,380,lambda:self.selected.clear(),200)
        elif self.game == 'Memory':
            self.text(f'Pairs: {len(self.matched)//2}/12      Attempts: {self.attempts}',340,95)
            d=self.layout.memory()
            for i,c in enumerate(self.board):
                self.card(c,d['left']+(i%d['n'])*d['step'],160+(i//d['n'])*d['row_step'],i,
                          hidden=i not in self.matched and i not in self.revealed,selected=i in self.matched,
                          width=d['w'],height=d['h'])
        elif self.game == 'Blackjack':
            w,h=self.layout.size();player_label=max(370,185+h+30);player_y=player_label+40
            self.text('Dealer: '+(str(blackjack_total(self.dealer)) if self.done else '?'),50,145)
            for i,c in enumerate(self.dealer):
                step=min(w+5*self.layout.side,(1000-w)/max(1,len(self.dealer)-1))
                self.card(c,50+i*step,185,hidden=i==1 and not self.done,width=w,height=h)
            self.text(f'You: {blackjack_total(self.player)}',50,player_label)
            for i,c in enumerate(self.player):
                step=min(w+5*self.layout.side,(1000-w)/max(1,len(self.player)-1))
                self.card(c,50+i*step,player_y,width=w,height=h)
            if not self.done:
                button_y=max(585,player_y+h+45)
                self.button('Hit',80,button_y,self.hit)
                self.button('Stand',250,button_y,self.stand)
        else:
            self.text(f'Correct: {self.score}    Streak: {self.streak}    Best: {self.best}    Left: {len(self.deck)}',70,160)
            w,h=self.layout.size();step=w+116*self.layout.side
            left=472-step/2-w/2;right=left+step
            if self.previous:
                self.text('Previous',left,230);self.card(self.previous,left,275,width=w,height=h)
            self.text('Current',right,230);self.card(self.current,right,275,width=w,height=h)
            if not self.done:
                self.button('Higher',330,465,lambda:self.guess(True))
                self.button('Lower',510,465,lambda:self.guess(False))
        self.text(self.message, 35, 735)

    def run(self):
        while self.running:
            self.window.tick()
            if self.collection and not self.help and not self.settings_open and not self.effects.busy and not self.drag.engaged:self.collection.tick()
            if self.extra and self.game in EXTRA_RULES and not self.help and not self.settings_open:
                if not self.effects.busy and not self.drag.engaged:
                    self.extra.tick()
            if not self.settings_open and self.game == 'Memory' and len(self.revealed) == 2 and self.pg.time.get_ticks() >= self.hide_at:
                self.revealed = []
            self.saves.checkpoint()
            self.draw()
            size = self.screen.get_size()
            scale = min(size[0]/1100, size[1]/800)
            w, h = int(1100*scale), int(800*scale)
            ox, oy = (size[0]-w)//2, (size[1]-h)//2
            self.screen.fill((10, 25, 27))
            self.screen.blit(self.pg.transform.smoothscale(self.canvas, (w, h)), (ox, oy))
            self.pg.display.flip()
            for event in self.pg.event.get():
                self.handle_event(event)
            self.clock.tick(60)
        self.saves.checkpoint(force=True)
        self.pg.quit()

    def canvas_pos(self, pos):
        size=self.screen.get_size()
        scale=min(size[0]/1100,size[1]/800)
        ox,oy=(size[0]-int(1100*scale))//2,(size[1]-int(800*scale))//2
        return ((pos[0]-ox)/scale,(pos[1]-oy)/scale)

    def handle_event(self,event):
        try:self._handle_event(event)
        finally:
            if event.type in (self.pg.KEYDOWN,self.pg.MOUSEBUTTONDOWN,self.pg.MOUSEBUTTONUP,self.pg.QUIT,getattr(self.pg,'WINDOWFOCUSLOST',-1)):
                self.saves.checkpoint(force=True)

    def _handle_event(self,event):
        pg=self.pg
        if self.window.handle(event):return
        if event.type==getattr(pg,'DROPFILE',-1):
            if not self.settings_open:self.open_settings()
            self.settings_panel.tab='appearance'
            self.settings_panel.appearance_menu.load_file(event.file)
            self.draw();return
        if self.settings_open and event.type!=pg.QUIT:
            self.settings_panel.handle(event)
            self.draw()
            return
        if not self.settings_open and self.game and not self.help and self.layout.handle_scroll(event):
            self.draw();return
        if event.type==pg.QUIT:
            self.window.save()
            if self.settings_open:self.settings_panel.save()
            self.running=False
        elif event.type==pg.KEYDOWN:
            if event.key==pg.K_ESCAPE:
                if self.drag.engaged: self.drag.cancel()
                else: self.open_menu()
            elif event.key==pg.K_s:self.open_settings()
            elif event.key==pg.K_n and self.game: self.start(self.game)
        elif event.type==getattr(pg,'WINDOWFOCUSLOST',-1):
            self.drag.cancel()
        elif event.type==pg.MOUSEBUTTONDOWN and event.button==3:
            self.drag.cancel()
            if self.extra: self.extra.clear()
            if self.collection:self.collection.clear()
        elif event.type==pg.MOUSEBUTTONDOWN and event.button==1:
            pos=self.canvas_pos(event.pos)
            # Menus, rules and the effects switch are always reachable.
            for rect,action in self.buttons:
                if rect.collidepoint(pos):
                    if self.drag.engaged: self.drag.cancel()
                    if not self.effects.busy or rect.top in (25,80): action()
                    self.draw()
                    break
            else:
                self.drag.down(pos)
        elif event.type==pg.MOUSEMOTION:
            self.drag.motion(self.canvas_pos(event.pos))
        elif event.type==pg.MOUSEBUTTONUP and event.button==1:
            self.drag.up(self.canvas_pos(event.pos))
            self.draw()

