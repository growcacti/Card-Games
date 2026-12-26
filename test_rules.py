"""Run with python -m unittest -v test_rules (Pygame not needed for rule tests)."""
import random
import unittest
from collections import Counter
from card_games import Card, Deck, eleven_valid, blackjack_total, poker_score
from solitaire import Solitaire
from trick_games import TrickGame, points


def c(rank, suit='clubs'):
    return Card(rank, suit)


def fresh():
    return Deck().cards


def solitaire_cards(model):
    return (model.stock + model.waste + [c for c in model.cells if c] +
            [c for pile in model.cols for c in pile] +
            [c for pile in model.foundations.values() for c in pile])


class SolitaireRules(unittest.TestCase):
    def test_deals(self):
        for kind in ('Klondike','FreeCell'):
            m=Solitaire(kind,fresh())
            self.assertEqual(len(solitaire_cards(m)),52)
            self.assertEqual(len(set(solitaire_cards(m))),52)
        m=Solitaire('Klondike',fresh())
        self.assertEqual([len(x) for x in m.cols],list(range(1,8)))
        self.assertEqual(len(m.stock),24)
        m=Solitaire('FreeCell',fresh())
        self.assertEqual([len(x) for x in m.cols],[7]*4+[6]*4)

    def test_klondike_sequence_and_flip_and_undo(self):
        m=Solitaire('Klondike',fresh())
        m.cols=[[c(5),c(9,'hearts'),c(8)],[c(10)],[]]+[[] for _ in range(4)]
        m.hidden=[1,0,0,0,0,0,0]
        self.assertTrue(m.move(('col',0,1),('col',1)))
        self.assertEqual(m.hidden[0],0)
        self.assertEqual(len(m.cols[1]),3)
        m.undo()
        self.assertEqual(m.hidden[0],1)
        self.assertEqual(len(m.cols[0]),3)
        self.assertFalse(m.can_move(('col',0,1),('col',2)))
        self.assertFalse(m.can_move(('col',0,0),('col',1)))

    def test_foundations_and_free_cells(self):
        m=Solitaire('FreeCell',fresh())
        m.cols=[[c(1)], [c(2)], [c(13,'hearts')]]+[[] for _ in range(5)]
        self.assertFalse(m.can_move(('col',1,0),('foundation','clubs')))
        self.assertTrue(m.move(('col',0,0),('foundation','clubs')))
        self.assertTrue(m.move(('col',1,0),('foundation','clubs')))
        self.assertTrue(m.move(('col',2,0),('cell',0)))
        self.assertFalse(m.can_move(('foundation','clubs',0),('cell',0)))
        self.assertTrue(m.move(('cell',0,0),('col',2)))

    def test_freecell_capacity(self):
        m=Solitaire('FreeCell',fresh())
        m.cols=[[c(8),c(7,'hearts'),c(6)],[c(9,'hearts')]]+[[c(11)] for _ in range(6)]
        m.cells=[c(1)]*4
        self.assertEqual(m.capacity(1),1)
        self.assertFalse(m.can_move(('col',0,0),('col',1)))
        m.cells[0]=None
        self.assertEqual(m.capacity(1),2)
        self.assertFalse(m.can_move(('col',0,0),('col',1)))
        m.cols[2]=[]
        self.assertEqual(m.capacity(1),4)
        self.assertTrue(m.can_move(('col',0,0),('col',1)))
        self.assertEqual(m.capacity(2),2)  # The empty destination itself is excluded.
        self.assertFalse(m.can_move(('col',0,0),('col',2)))

    def test_stock_order_and_undo(self):
        m=Solitaire('Klondike',fresh())
        original=m.stock[:]
        for _ in range(24): m.draw()
        self.assertEqual(m.waste,list(reversed(original)))
        m.draw()
        self.assertEqual(m.stock,original)
        m.undo()
        self.assertEqual(m.waste,list(reversed(original)))

    def test_spider_deal_completion_and_undo(self):
        cards=[c(r,'spades') for _ in range(8) for r in range(1,14)]
        random.shuffle(cards)
        m=Solitaire('Spider (1 suit)',cards)
        self.assertEqual(len(m.stock),50)
        self.assertEqual([len(x) for x in m.cols],[6]*4+[5]*6)
        m.draw()
        self.assertEqual(len(m.stock),40)
        m.undo()
        self.assertEqual(len(m.stock),50)
        m.cols[0]=[]
        m.draw()
        self.assertEqual(len(m.stock),50)
        m.cols[0]=[c(r,'spades') for r in range(13,1,-1)]
        m.cols[1]=[c(1,'spades')]
        m.hidden=[0]*10
        self.assertTrue(m.move(('col',1,0),('col',0)))
        self.assertEqual(m.completed,1)
        self.assertEqual(m.cols[0],[])
        m.undo()
        self.assertEqual(m.completed,0)
        self.assertEqual(len(m.cols[0]),12)

    def test_random_moves_preserve_cards(self):
        for kind in ('Klondike','FreeCell','Spider (1 suit)'):
            random.seed(37)
            cards=fresh() if kind!='Spider (1 suit)' else [c(r,'spades') for _ in range(8) for r in range(1,14)]
            random.shuffle(cards)
            m=Solitaire(kind,cards)
            expected=Counter(cards)
            for _ in range(180):
                moves=[(s,d) for s in m.sources() for d in m.destinations() if m.can_move(s,d)]
                if moves and random.random()<0.8: m.move(*random.choice(moves))
                else: m.draw()
                actual=Counter(solitaire_cards(m))
                if kind=='Spider (1 suit)': actual.update({c(r,'spades'):m.completed for r in range(1,14)})
                self.assertEqual(expected,actual)
                self.assertTrue(all(0<=h<=max(0,len(col)-1) for h,col in zip(m.hidden,m.cols)))


class TrickRules(unittest.TestCase):
    def hearts(self):
        m=TrickGame('Hearts',fresh)
        m.phase='play'
        m.turn=0
        return m

    def test_pass_simultaneous_and_cycle(self):
        m=TrickGame('Hearts',fresh)
        self.assertEqual(m.pass_offset,1)
        original=[hand[:] for hand in m.hands]
        m.selected=[0,1,2]
        m.pass_cards()
        self.assertTrue(set(original[0][:3]).issubset(set(m.hands[1])))
        self.assertEqual(len(set(x for hand in m.hands for x in hand)),52)
        self.assertTrue(all(len(h)==13 for h in m.hands))
        for expected in (3,2,0,1):
            m.new_hand()
            self.assertEqual(m.pass_offset,expected)
        self.assertTrue(all(len(h)==13 for h in m.hands))

    def test_hearts_opening_follow_and_breaking(self):
        m=self.hearts()
        m.hands[0]=[c(2),c(3),c(1,'hearts')]
        self.assertEqual(m.legal_indices(0),[0])
        m.trick=[(1,c(2))]
        m.hands[0]=[c(3),c(12,'spades')]
        self.assertEqual(m.legal_indices(0),[0])
        m.hands[0]=[c(1,'hearts'),c(12,'spades'),c(3,'diamonds')]
        self.assertEqual(m.legal_indices(0),[2])
        m.hands[0]=[c(1,'hearts'),c(12,'spades')]
        self.assertEqual(m.legal_indices(0),[0,1])
        m.trick=[]; m.trick_number=1
        m.hands[0]=[c(1,'hearts'),c(3,'spades')]
        self.assertEqual(m.legal_indices(0),[1])
        m.broken=True
        self.assertEqual(m.legal_indices(0),[0,1])

    def test_spades_trump_and_follow(self):
        m=TrickGame('Spades',fresh)
        m.phase='play'; m.turn=0
        m.hands[0]=[c(2,'spades'),c(1)]
        self.assertEqual(m.legal_indices(0),[1])
        m.trick=[(1,c(13))]
        self.assertEqual(m.legal_indices(0),[1])
        self.assertEqual(m.winner([(0,c(1)),(1,c(2,'spades')),(2,c(13)),(3,c(3,'spades'))]),3)
        self.assertEqual(m.winner([(0,c(1)),(1,c(13)),(2,c(1,'hearts')),(3,c(2))]),0)

    def test_shoot_moon(self):
        m=TrickGame('Hearts',fresh)
        m.taken_points=[0,26,0,0]
        m.score_hand()
        self.assertEqual(m.scores,[26,0,26,26])

    def test_bags_nil_and_contracts(self):
        m=TrickGame('Spades',fresh)
        m.bids=[0,4,4,3]
        m.tricks=[2,4,4,3]
        m.bags=[9,0]
        m.score_hand()
        # Our failed nil: -100; contract made +40; 2 nil bags +2; ten-bag penalty -100.
        self.assertEqual(m.scores,[-158,70])
        self.assertEqual(m.bags,[1,0])
        m=TrickGame('Spades',fresh)
        m.bids=[0,4,4,3]; m.tricks=[0,4,6,3]
        m.score_hand()
        self.assertEqual(m.scores,[142,70])
        m=TrickGame('Spades',fresh)
        m.bids=[4,4,4,3]; m.tricks=[3,4,3,3]
        m.score_hand()
        self.assertEqual(m.scores,[-80,70])

    def test_ai_does_not_inspect_hidden_hands(self):
        m=TrickGame('Spades',fresh)
        m.phase='play'; m.turn=1; m.trick=[(0,c(2))]
        expected=m.choose_card(1)
        m.hands[0]=m.hands[2]=m.hands[3]=None
        self.assertEqual(m.choose_card(1),expected)
        self.assertGreaterEqual(m.estimate_bid(1),1)

    def test_full_hands_and_scoring(self):
        for kind in ('Hearts','Spades'):
            for seed in range(60):
                random.seed(seed)
                m=TrickGame(kind,fresh)
                for hand_number in range(4):
                    played=[]
                    if m.phase=='pass':
                        m.selected=random.sample(range(13),3)
                        m.pass_cards()
                    if m.phase=='bid':
                        while m.phase=='bid': m.bid(random.randrange(0,8) if m.turn==0 else m.estimate_bid(m.turn))
                    while m.phase not in ('hand_end','match_end'):
                        if m.phase=='trick_end':
                            played.extend(c for p,c in m.trick)
                            m.collect()
                        else:
                            legal=m.legal_indices(m.turn)
                            self.assertTrue(legal)
                            self.assertTrue(m.play(m.choose_card(m.turn)))
                    self.assertEqual(len(set(played)),52)
                    self.assertEqual(sum(m.tricks),13)
                    self.assertEqual(sum(m.taken_points),26)
                    if kind=='Hearts': self.assertTrue(sum(m.scores)%26==0)
                    if m.phase=='match_end': break
                    m.new_hand()


class ExistingGames(unittest.TestCase):
    def test_core_rules(self):
        self.assertTrue(eleven_valid([c(1),c(10)]))
        self.assertTrue(eleven_valid([c(11),c(12),c(13)]))
        self.assertFalse(eleven_valid([c(1),c(11)]))
        self.assertEqual(blackjack_total([c(1),c(1),c(9)]),21)
        self.assertEqual(poker_score([c(r) for r in (1,10,11,12,13)])[1],100)
        self.assertEqual(poker_score([c(r) for r in (1,2,3,4,5)])[1],75)


if __name__=='__main__': unittest.main()
