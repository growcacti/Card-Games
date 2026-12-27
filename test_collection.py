"""Rules, scoring, complete-hand simulation and UI checks for the 17 new games."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import random
import tempfile
import unittest
from pathlib import Path
from card_games import Card,Deck,App
from collection_view import COLLECTION_RULES,make_game
from collection_games import Action,move,big_key,scat_score
from classic_tricks import bridge_score
from cribbage_game import hand_score,peg_score
from rummy_games import meld,deadwood,layoff_score
from piquet_game import declarations

def c(r,s='clubs'):return Card(r,s)
def fresh():return Deck().cards


class Scoring(unittest.TestCase):
    def test_bridge_duplicate_contracts(self):
        self.assertEqual(bridge_score(3,'NT',0,9),400)
        self.assertEqual(bridge_score(4,'spades',0,10,True),620)
        self.assertEqual(bridge_score(6,'hearts',0,12),980)
        self.assertEqual(bridge_score(7,'NT',0,13,True),2220)
        self.assertEqual(bridge_score(2,'hearts',1,9),570)
        self.assertEqual(bridge_score(4,'spades',0,8),-100)
        self.assertEqual(bridge_score(4,'spades',1,7),-500)
        self.assertEqual(bridge_score(4,'spades',1,6,True),-1100)
        self.assertEqual(bridge_score(4,'spades',2,6,True),-2200)
    def test_cribbage_29_flush_nobs_runs(self):
        self.assertEqual(hand_score([c(5,'clubs'),c(5,'diamonds'),c(5,'hearts'),c(11,'spades')],c(5,'spades')),29)
        self.assertEqual(hand_score([c(2),c(4),c(8),c(12)],c(1,'hearts')),8)
        self.assertEqual(hand_score([c(2),c(4),c(8),c(12)],c(1,'hearts'),True),4)
        # Double run of three = 6, pair = 2, and two fifteens = 4.
        self.assertEqual(hand_score([c(3),c(3,'hearts'),c(4),c(5)],c(10)),12)
        self.assertEqual(peg_score([c(4),c(3),c(2)]),3)
        self.assertEqual(peg_score([c(5),c(5,'hearts'),c(5,'diamonds')]),8)
        self.assertEqual(peg_score([c(10),c(10,'hearts'),c(10,'diamonds'),c(1)]),2)
    def test_rummy_ace_limits_and_exact_deadwood(self):
        self.assertTrue(meld([c(1),c(2),c(3)]))
        self.assertFalse(meld([c(12),c(13),c(1)]))
        self.assertFalse(meld([c(2),c(3,'hearts'),c(4)]))
        hand=[c(3),c(4),c(5),c(5,'hearts'),c(5,'diamonds'),c(6),c(7),c(9,'spades')]
        # Select the 3–7 run rather than the overlapping triple fives.
        self.assertEqual(deadwood(hand),19)
        self.assertEqual(layoff_score([c(2),c(1),c(8,'hearts')],[[c(3),c(4),c(5)]]),8)
    def test_big_two_combinations(self):
        self.assertIsNone(big_key([c(11),c(12,'hearts'),c(13,'diamonds'),c(1,'spades'),c(2)]))
        self.assertGreater(big_key([c(r) for r in (3,4,5,6,7)]),big_key([c(10),c(10,'hearts'),c(10,'spades'),c(12),c(12,'hearts')]))
        self.assertGreater(big_key([c(2,'spades')]),big_key([c(1,'spades')]))
        self.assertGreater(big_key([c(3,'spades')]),big_key([c(3,'hearts')]))
        self.assertGreater(big_key([c(3,'clubs')]),big_key([c(3,'diamonds')]))
    def test_scat_suits_and_piquet_declarations(self):
        self.assertEqual(scat_score([c(1),c(13),c(12)]),31)
        self.assertEqual(scat_score([c(1),c(13,'hearts'),c(12,'spades')]),11)
        d=declarations([c(r) for r in (10,11,12,13,1)]+[c(10,'hearts'),c(10,'diamonds')])
        self.assertEqual(d[0],((5,51),5));self.assertEqual(d[1],((5,14),15));self.assertEqual(d[2],((3,10),3))


class MoveRules(unittest.TestCase):
    def test_bridge_auction_and_dummy(self):
        m=make_game('Bridge',fresh);m.turn=0
        def call(kind,value=None):
            a=next(a for a in m.actions(m.turn) if a.kind==kind and (value is None or a.value==value));self.assertTrue(m.apply(a))
        call('bridge_bid',(1,2));call('double');call('redouble');call('pass');call('pass');call('pass')
        self.assertEqual(m.declarer,0);self.assertEqual(m.dummy,2);self.assertEqual(m.doubled,2);self.assertEqual(m.turn,1)
        m.apply(m.actions(1)[0]);self.assertTrue(m.dummy_open);self.assertTrue(m.controlled(2))
    def test_euchre_left_bower_follows_trump(self):
        m=make_game('Euchre',fresh);m.trump='hearts';m.phase='play';m.turn=0;m.trick=[(1,c(9,'hearts'))]
        left=c(11,'diamonds');m.hands[0]=[left,c(1,'diamonds')]
        self.assertEqual(m.suit(left),'hearts');self.assertEqual([a.cards for a in m.actions(0)],[(left.uid,)])
    def test_oh_hell_dealer_hook(self):
        m=make_game('Oh Hell',fresh);m.turn=m.dealer;m.bids=[0]*4;m.bids[m.dealer]=None
        self.assertNotIn(m.hand_size,[a.value for a in m.actions(m.turn)])
    def test_durak_defense_and_attack_limits(self):
        m=make_game('Durak',fresh);m.trump='spades';m.phase='defend';m.turn=0;m.attacker=1;m.defender=0;m.pairs=[[c(10,'hearts'),None]]
        m.hands[0]=[c(9,'hearts'),c(11,'hearts'),c(6,'spades'),c(1,'diamonds')]
        allowed=[a for a in m.actions(0) if a.cards]
        self.assertEqual({next(c.rank for c in m.hands[0] if c.uid in a.cards) for a in allowed},{11,6})
        m.phase='attack';m.turn=1;m.pairs=[[c(10,'hearts'),c(11,'hearts')]];m.limit=1
        self.assertEqual([a.kind for a in m.actions(1)],['end'])
    def test_ninety_nine_special_values(self):
        m=make_game('Ninety-Nine',fresh);m.turn=0;m.total=99;m.hands[0]=[c(1),c(4),c(9),c(10),c(13)]
        values=[a.value for a in m.actions(0)]
        self.assertEqual(sorted(values),[89,99,99,99])
    def test_gin_no_returning_the_picked_discard(self):
        m=make_game('Gin Rummy',fresh);m.turn=0
        m.apply(next(a for a in m.actions(0) if a.kind=='up'))
        self.assertTrue(m.picked is not None)
        self.assertTrue(all(m.picked not in a.cards for a in m.actions(0)))
    def test_piquet_repique_and_first_lead_timing(self):
        m=make_game('Piquet',fresh);m.elder=0;m.dealer=1;m.cb=[False,False];m.hand_points=[0,0];m.scores=[0,0]
        m.hands=[[c(r,s) for r in (10,11) for s in ('clubs','diamonds','hearts','spades')]+[c(12),c(13),c(1),c(9,'diamonds')],
                 [c(r,'hearts') for r in (7,8,9,12,13,1)]+[c(r,'diamonds') for r in (7,8,12,13,1)]+[c(7,'spades')]]
        m.repique=None;m.piqued=False;m.proofs=[[],[]];m.declare()
        # Opponent wins point, so a quint plus two quads cannot repique.
        self.assertIsNone(m.repique)
        self.assertFalse(m.piqued)
        self.assertFalse(m.proof_open)
        m.apply(m.actions(0)[0]);self.assertTrue(m.proof_open);self.assertTrue(m.piqued)
        self.assertTrue(any('proof' in label for label,cards in m.piles()))
    def test_piquet_requires_an_exchange(self):
        m=make_game('Piquet',fresh)
        self.assertTrue(all(1<=len(a.cards)<=5 for a in m.actions(m.turn)))
    def test_old_maid_ordinary_subset(self):
        m=make_game('Old Maid',fresh);cards=m.live_cards()
        self.assertEqual(len(cards),51);self.assertFalse(any(x.rank==12 and x.suit=='clubs' for x in cards))
        self.assertTrue(all(not a.cards for a in m.actions(m.turn)))


class CompleteHands(unittest.TestCase):
    def test_computer_hands_preserve_every_card_and_finish(self):
        for name in COLLECTION_RULES:
            for seed in range(3):
                random.seed(seed);m=make_game(name,fresh)
                for hand in range(2):
                    expected={c.uid for c in m.live_cards()};steps=0
                    while m.phase not in ('hand_end','match_end') and steps<1500:
                        actions=m.actions(m.turn);self.assertTrue(actions,(name,m.phase,m.turn))
                        self.assertTrue(m.apply(m.choose(actions)))
                        self.assertEqual({c.uid for c in m.live_cards()},expected,name);steps+=1
                    self.assertLess(steps,1500,(name,seed))
                    if m.phase=='match_end':break
                    self.assertTrue(m.apply(m.actions(0)[0]))


class CollectionUI(unittest.TestCase):
    def test_dragged_rummy_meld_and_rejected_drop(self):
        with tempfile.TemporaryDirectory() as directory:
            a=App(settings_path=Path(directory)/'settings.json');a.effects.enabled=False
            try:
                a.start('Rummy');m=a.collection.model;m.turn=0;m.drawing=False
                group=[c(3),c(4),c(5)];m.hands[0]=group+[c(9,'hearts')];a.collection.cache=None
                a.collection.selected={x.uid for x in group};a.draw()
                rect=next(rect for rect,index in a.hits if index==('collection',group[0].uid))
                a.drag.down((rect.left+5,rect.top+20));a.drag.motion((500,390));self.assertTrue(a.drag.active)
                a.drag.up((500,390));self.assertEqual(m.melds,[group]);self.assertEqual(len(m.hands[0]),1)
                a.draw();rect=next(rect for rect,index in a.hits if index==('collection',m.hands[0][0].uid))
                before=m.hands[0][:];a.drag.down((rect.left+5,rect.top+20));a.drag.motion((1085,710));a.drag.up((1085,710))
                self.assertEqual(m.hands[0],before)
                m.phase='match_end';m.human_won=True;self.assertEqual(a.feedback.victory(),'You won!')
            finally:a.pg.quit()

    def test_all_games_draw_at_extreme_sizes_and_play_with_actions(self):
        with tempfile.TemporaryDirectory() as directory:
            a=App(settings_path=Path(directory)/'settings.json');a.effects.enabled=False
            try:
                for name in COLLECTION_RULES:
                    a.start(name)
                    for scale in (.75,1.5):
                        a.settings.set('card_scale',scale);a.draw()
                        self.assertTrue(all(0<=s['rect'][0] and s['rect'][0]+s['rect'][2]<=1100 and s['rect'][1]+s['rect'][3]<=738 for s in a.effects.scene),name)
                    m=a.collection.model
                    while not m.controlled(m.turn):m.apply(m.choose(m.actions(m.turn)));a.collection.cache=None
                    action=m.choose(m.actions(m.turn));a.collection.selected=set(action.cards)
                    options=[v for v in a.collection.choices() if (not v.cards and not a.collection.selected) or (v.cards and set(v.cards)==a.collection.selected)]
                    a.collection.action_page=options.index(action)//6;a.draw()
                    rect,callback=next((rect,fn) for rect,fn in a.buttons if getattr(fn,"__defaults__",None)==(action,))
                    self.assertGreater(rect.width,0)
                    callback();a.draw();a.toggle_help();a.draw();a.toggle_help()
                a.open_menu()
                for page in range(3):a.menu_page=page;a.draw();self.assertTrue(a.buttons)
            finally:a.pg.quit()

if __name__=='__main__':unittest.main()
