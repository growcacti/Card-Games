"""Rule engines for Klondike, FreeCell and one-suit Spider. No UI dependency."""
import copy


def red(card):
    return card.suit in ('hearts', 'diamonds')


def descending(cards, same_suit=False):
    return all(a.rank == b.rank + 1 and
               (a.suit == b.suit if same_suit else red(a) != red(b))
               for a, b in zip(cards, cards[1:]))


class Solitaire:
    def __init__(self, kind, cards):
        self.kind = kind
        self.stock = list(cards)
        self.waste = []
        self.cells = [None] * 4
        self.foundations = {s: [] for s in ('clubs', 'spades', 'hearts', 'diamonds')}
        self.completed = 0
        self.history = []
        self.message = 'Drag a card or sequence to a legal destination. Click-to-move also works.'
        self.passes = 0
        if kind == 'Klondike':
            self.cols = [[self.stock.pop() for _ in range(n+1)] for n in range(7)]
            self.hidden = list(range(7))
        elif kind == 'FreeCell':
            self.cols = [[] for _ in range(8)]
            while self.stock:
                for col in self.cols:
                    if self.stock: col.append(self.stock.pop())
            self.hidden = [0] * 8
        else:
            # Caller supplies 104 cards: eight copies of the spade ranks.
            self.cols = [[self.stock.pop() for _ in range(6 if n < 4 else 5)] for n in range(10)]
            self.hidden = [len(c)-1 for c in self.cols]

    @property
    def won(self):
        return self.completed == 8 if self.kind == 'Spider (1 suit)' else sum(map(len, self.foundations.values())) == 52

    def snapshot(self):
        self.history.append(copy.deepcopy((self.stock, self.waste, self.cells,
                             self.foundations, self.cols, self.hidden, self.completed, self.passes)))

    def undo(self):
        if not self.history:
            self.message = 'No move to undo.'
            return
        (self.stock, self.waste, self.cells, self.foundations, self.cols,
         self.hidden, self.completed, self.passes) = self.history.pop()
        self.message = 'Move undone.'

    def source_cards(self, source):
        zone, i, j = source
        if zone == 'col':
            if not 0 <= i < len(self.cols) or not self.hidden[i] <= j < len(self.cols[i]): return []
            run = self.cols[i][j:]
            return run if descending(run, self.kind == 'Spider (1 suit)') else []
        if zone == 'cell': return [self.cells[i]] if self.cells[i] else []
        if zone == 'waste': return self.waste[-1:] if self.kind == 'Klondike' else []
        if zone == 'foundation': return self.foundations[i][-1:]
        return []

    def capacity(self, dest):
        empty_cols = sum(not col for n, col in enumerate(self.cols) if n != dest)
        return (1 + self.cells.count(None)) * 2 ** empty_cols

    def can_move(self, source, dest):
        run = self.source_cards(source)
        if not run: return False
        zone, i = dest
        if source[0] == zone and source[1] == i: return False
        if zone == 'foundation':
            return (self.kind != 'Spider (1 suit)' and len(run) == 1 and
                    run[0].suit == i and run[0].rank == len(self.foundations[i]) + 1)
        if zone == 'cell':
            return self.kind == 'FreeCell' and len(run) == 1 and self.cells[i] is None
        if zone != 'col': return False
        target = self.cols[i]
        if self.kind == 'FreeCell' and len(run) > self.capacity(i): return False
        if not target:
            return self.kind != 'Klondike' or run[0].rank == 13
        return (target[-1].rank == run[0].rank + 1 and
                (self.kind == 'Spider (1 suit)' or red(target[-1]) != red(run[0])))

    def move(self, source, dest):
        if self.won: return False
        if not self.can_move(source, dest):
            self.message = 'That move is not allowed. Try another destination or clear selection.'
            return False
        self.snapshot()
        run = self.source_cards(source)
        zone, i, j = source
        if zone == 'col': del self.cols[i][j:]
        elif zone == 'cell': self.cells[i] = None
        elif zone == 'waste': self.waste.pop()
        else: self.foundations[i].pop()
        zone, i = dest
        if zone == 'col': self.cols[i].extend(run)
        elif zone == 'cell': self.cells[i] = run[0]
        else: self.foundations[i].extend(run)
        self.cleanup()
        self.message = 'You won! Start a new deal to play again.' if self.won else 'Move made.'
        return True

    def cleanup(self):
        for i, col in enumerate(self.cols):
            self.hidden[i] = min(self.hidden[i], max(0, len(col)-1))
            if self.kind == 'Spider (1 suit)':
                while len(col) - self.hidden[i] >= 13:
                    run = col[-13:]
                    if [c.rank for c in run] != list(range(13, 0, -1)) or len({c.suit for c in run}) != 1: break
                    del col[-13:]
                    self.completed += 1
                    self.hidden[i] = min(self.hidden[i], max(0, len(col)-1))

    def draw(self):
        if self.won: return
        if self.kind == 'Klondike':
            if self.stock:
                self.snapshot()
                self.waste.append(self.stock.pop())
                self.message = 'Drew one card.'
            elif self.waste:
                self.snapshot()
                self.stock = list(reversed(self.waste))
                self.waste = []
                self.passes += 1
                self.message = 'Waste recycled. Unlimited passes in this variant.'
            else: self.message = 'No stock or waste cards remain.'
        elif self.kind == 'Spider (1 suit)':
            if not self.stock: self.message = 'No stock deals remain.'
            elif any(not col for col in self.cols): self.message = 'Fill every empty column before dealing a new row.'
            else:
                self.snapshot()
                for col in self.cols: col.append(self.stock.pop())
                self.cleanup()
                self.message = 'Dealt a row of ten cards.'

    def sources(self):
        for i, col in enumerate(self.cols):
            for j in range(self.hidden[i], len(col)):
                if self.source_cards(('col', i, j)): yield ('col', i, j)
        if self.waste: yield ('waste', 0, 0)
        for i, c in enumerate(self.cells):
            if c: yield ('cell', i, 0)

    def destinations(self):
        if self.kind != 'Spider (1 suit)':
            for suit in self.foundations: yield ('foundation', suit)
        for i in range(len(self.cols)): yield ('col', i)
        if self.kind == 'FreeCell':
            for i in range(4): yield ('cell', i)

    def hint(self):
        for source in self.sources():
            for dest in self.destinations():
                if self.can_move(source, dest): return source, dest
        return None

    def auto_one(self):
        for source in self.sources():
            run = self.source_cards(source)
            if len(run) == 1 and self.can_move(source, ('foundation', run[0].suit)):
                return self.move(source, ('foundation', run[0].suit))
        self.message = 'No card can move to a foundation now.'
        return False
