"""Four-player Hearts and partnership Spades with visible-state computer play."""
import random


def high(card):
    return 14 if card.rank == 1 else card.rank


def points(card):
    return 1 if card.suit == 'hearts' else 13 if card.suit == 'spades' and card.rank == 12 else 0


def hand_key(card):
    return ('clubs', 'diamonds', 'spades', 'hearts').index(card.suit), high(card)


class TrickGame:
    names = ('You', 'West', 'North (partner)', 'East')

    def __init__(self, kind, deck_factory):
        self.kind = kind
        self.names = ('You', 'West', 'North', 'East') if kind == 'Hearts' else type(self).names
        self.deck_factory = deck_factory
        self.scores = [0] * (4 if kind == 'Hearts' else 2)
        self.bags = [0, 0]
        self.hand_number = 0
        self.dealer = 3
        self.log = []
        self.message = ''
        self.new_hand()

    def new_hand(self):
        self.hand_number += 1
        self.dealer = (self.dealer + 1) % 4
        cards = self.deck_factory()
        self.hands = [sorted(cards[i::4], key=hand_key) for i in range(4)]
        self.trick = []
        self.last_trick = []
        self.tricks = [0] * 4
        self.taken_points = [0] * 4
        self.trick_number = 0
        self.broken = False
        self.selected = []
        self.bids = [None] * 4
        self.round_summary = []
        self.received = []
        self.phase = 'pass' if self.kind == 'Hearts' else 'bid'
        self.pass_offset = (1, 3, 2, 0)[(self.hand_number - 1) % 4]
        self.turn = (self.dealer + 1) % 4
        if self.kind == 'Hearts':
            if self.pass_offset == 0: self.begin_play()
            else: self.message = 'Select three cards to pass ' + {1:'left (West).', 3:'right (East).', 2:'across (North).'}[self.pass_offset]
        else:
            self.message = 'Bidding goes clockwise. Choose 0 (nil) through 13 on your turn.'

    def begin_play(self):
        self.phase = 'play'
        if self.kind == 'Hearts':
            self.turn = next(p for p, hand in enumerate(self.hands)
                             if any(c.rank == 2 and c.suit == 'clubs' for c in hand))
        else: self.turn = (self.dealer + 1) % 4
        self.message = f'{self.names[self.turn]} leads.'

    def pass_cards(self):
        if self.phase != 'pass' or len(self.selected) != 3: return False
        outgoing = [list(self.selected)]
        for p in range(1, 4):
            # Only that player's own hand is used in deciding their pass.
            outgoing.append(sorted(range(13), key=lambda i: (
                points(self.hands[p][i]) * 2 + high(self.hands[p][i]),
                self.hands[p][i].suit == 'spades'), reverse=True)[:3])
        bundles = [[self.hands[p][i] for i in outgoing[p]] for p in range(4)]
        for p in range(4):
            self.hands[p] = [c for i, c in enumerate(self.hands[p]) if i not in outgoing[p]]
        for p in range(4): self.hands[(p+self.pass_offset)%4].extend(bundles[p])
        self.received = bundles[(-self.pass_offset)%4][:]
        for hand in self.hands: hand.sort(key=hand_key)
        self.selected = []
        self.begin_play()
        self.message = 'Received: '+', '.join(str(c).replace('_of_', ' ') for c in self.received)
        return True

    def estimate_bid(self, p):
        hand = self.hands[p]
        trumps = sorted([high(c) for c in hand if c.suit == 'spades'], reverse=True)
        estimate = sum(c.suit != 'spades' and c.rank == 1 for c in hand)
        for suit in ('clubs','diamonds','hearts'):
            ranks = [high(c) for c in hand if c.suit == suit]
            if 13 in ranks and len(ranks) > 1: estimate += 0.65
        estimate += sum(1 if r >= 12 else 0.5 for r in trumps[:4])
        estimate += max(0, len(trumps)-4)*0.7
        return max(1, min(10, round(estimate)))

    def bid(self, number):
        if self.phase != 'bid' or not 0 <= number <= 13: return
        self.bids[self.turn] = number
        self.turn = (self.turn+1)%4
        if all(b is not None for b in self.bids): self.begin_play()

    def legal_indices(self, p):
        hand = self.hands[p]
        if self.phase != 'play' or self.turn != p: return []
        if self.trick:
            follow = [i for i,c in enumerate(hand) if c.suit == self.trick[0][1].suit]
            if follow: return follow
            available = list(range(len(hand)))
            if self.kind == 'Hearts' and self.trick_number == 0:
                safe = [i for i in available if not points(hand[i])]
                if safe: return safe
            return available
        if self.kind == 'Hearts' and self.trick_number == 0:
            return [i for i,c in enumerate(hand) if c.suit == 'clubs' and c.rank == 2]
        forbidden = 'hearts' if self.kind == 'Hearts' else 'spades'
        if not self.broken:
            safe = [i for i,c in enumerate(hand) if c.suit != forbidden]
            if safe: return safe
        return list(range(len(hand)))

    def winner(self, trick=None):
        trick = self.trick if trick is None else trick
        lead = trick[0][1].suit
        trumps = [(p,c) for p,c in trick if self.kind == 'Spades' and c.suit == 'spades']
        eligible = trumps or [(p,c) for p,c in trick if c.suit == lead]
        return max(eligible, key=lambda entry: high(entry[1]))[0]

    def play(self, index):
        if index not in self.legal_indices(self.turn):
            self.message = 'Follow the led suit. Only highlighted cards are legal.'
            return False
        p = self.turn
        card = self.hands[p].pop(index)
        self.trick.append((p,card))
        if card.suit == ('hearts' if self.kind == 'Hearts' else 'spades'): self.broken = True
        self.turn = (p+1)%4
        self.message = f'{self.names[p]} played {str(card).replace("_of_", " ")}.'
        if len(self.trick) == 4:
            self.trick_winner = self.winner()
            self.phase = 'trick_end'
            self.message = f'{self.names[self.trick_winner]} wins this trick. Click Collect trick.'
        return True

    def collect(self):
        if self.phase != 'trick_end': return
        p = self.trick_winner
        self.tricks[p] += 1
        self.taken_points[p] += sum(points(c) for _,c in self.trick)
        self.trick_number += 1
        self.last_trick = self.trick[:]
        self.trick = []
        self.turn = p
        if self.trick_number == 13: self.score_hand()
        else:
            self.phase = 'play'
            self.message = f'{self.names[p]} leads next. '+('Hearts' if self.kind == 'Hearts' else 'Spades')+(' are broken.' if self.broken else ' are not broken.')

    def score_hand(self):
        before = self.scores[:]
        if self.kind == 'Hearts':
            delta = self.taken_points[:]
            if 26 in delta:
                shooter = delta.index(26)
                delta = [0 if p == shooter else 26 for p in range(4)]
                self.round_summary.append(f'{self.names[shooter]} shot the moon! Others receive 26.')
            self.scores = [a+b for a,b in zip(self.scores,delta)]
            for p in range(4): self.round_summary.append(f'{self.names[p].replace(" (partner)", "")}: {before[p]} + {delta[p]} = {self.scores[p]}')
            self.phase = 'match_end' if max(self.scores) >= 100 and self.scores.count(min(self.scores)) == 1 else 'hand_end'
            if self.phase == 'match_end': self.message = self.names[self.scores.index(min(self.scores))].replace(' (partner)','')+' wins the match!'
        else:
            for team in range(2):
                players = (team, team+2)
                contract = sum(self.bids[p] for p in players)
                won = sum(self.tricks[p] for p in players if self.bids[p] != 0)
                nil_delta = sum(100 if self.tricks[p] == 0 else -100 for p in players if self.bids[p] == 0)
                bag_count = sum(self.tricks[p] for p in players if self.bids[p] == 0)
                contract_delta = 0
                if contract:
                    if won >= contract:
                        contract_delta = 10*contract
                        bag_count += won-contract
                    else: contract_delta = -10*contract
                self.bags[team] += bag_count
                penalties = (self.bags[team]//10)*100
                self.bags[team] %= 10
                delta = contract_delta+nil_delta+bag_count-penalties
                self.scores[team] += delta
                label = 'You + North' if team == 0 else 'West + East'
                self.round_summary.extend([
                    f'{label}: bid {contract}, contract tricks {won}, nil score {nil_delta:+d}',
                    f'  New bags {bag_count}, penalty {penalties}; hand {delta:+d}; total {self.scores[team]}'])
            reached = max(self.scores) >= 500 or min(self.scores) <= -500
            self.phase = 'match_end' if reached and self.scores[0] != self.scores[1] else 'hand_end'
            if self.phase == 'match_end': self.message = ('You and North win!' if self.scores[0] > self.scores[1] else 'West and East win.')
        if self.phase == 'hand_end': self.message = 'Hand complete. Click Next hand to continue the match.'
        self.log.append((self.hand_number, self.scores[:]))

    def choose_card(self, p):
        """Legal, modest AI using own cards, public trick and bids; never others' hands."""
        legal = self.legal_indices(p)
        hand = self.hands[p]
        if not self.trick: return min(legal, key=lambda i: (high(hand[i]), points(hand[i])))
        lead = self.trick[0][1].suit
        follows = any(hand[i].suit == lead for i in legal)
        if self.kind == 'Hearts':
            if not follows: return max(legal, key=lambda i: (points(hand[i]), high(hand[i])))
            current_high = max(high(c) for _,c in self.trick if c.suit == lead)
            safe = [i for i in legal if high(hand[i]) < current_high]
            if safe: return max(safe, key=lambda i: high(hand[i]))
            return min(legal, key=lambda i: high(hand[i]))
        current_winner = self.winner()
        if self.bids[p] == 0:
            losers = [i for i in legal if self.winner(self.trick+[(p,hand[i])]) != p]
            return max(losers, key=lambda i: high(hand[i])) if losers else min(legal, key=lambda i: high(hand[i]))
        if current_winner%2 == p%2:
            return min(legal, key=lambda i: (hand[i].suit == 'spades', high(hand[i])))
        winners = [i for i in legal if self.winner(self.trick+[(p,hand[i])]) == p]
        return min(winners or legal, key=lambda i: (hand[i].suit == 'spades', high(hand[i])))

    def ai_step(self):
        if self.turn == 0: return
        if self.phase == 'bid': self.bid(self.estimate_bid(self.turn))
        elif self.phase == 'play': self.play(self.choose_card(self.turn))
