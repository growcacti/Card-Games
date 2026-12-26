"""Headless input/animation regression checks: python -m unittest -v test_motion."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import unittest
import copy
from card_games import App, Card, RULES


class MotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.app=App()

    @classmethod
    def tearDownClass(cls): cls.app.pg.quit()

    def setUp(self):
        self.a=self.app
        self.a.effects.enabled=True
        self.a.screen=self.a.pg.display.set_mode((1100,800))

    def settle(self):
        a=self.a
        a.draw()
        a.draw(now=a.effects.now+2000)
        self.assertFalse(a.effects.busy)

    def event(self, kind, pos=None, **kwargs):
        if pos is not None: kwargs['pos']=pos
        self.a.handle_event(self.a.pg.event.Event(kind,kwargs))

    def down(self,pos): self.event(self.a.pg.MOUSEBUTTONDOWN,pos,button=1)
    def move(self,pos): self.event(self.a.pg.MOUSEMOTION,pos,rel=(0,0),buttons=(1,0,0))
    def up(self,pos): self.event(self.a.pg.MOUSEBUTTONUP,pos,button=1)
    def drag(self,start,end): self.down(start);self.move(end);self.up(end)

    def setup_klondike(self):
        a=self.a;a.start('Klondike');m=a.extra.model
        m.cols=[[Card(1,'hearts')],[Card(6,'clubs')],[Card(5,'hearts'),Card(4,'clubs')],[],[],[],[]]
        m.hidden=[0]*7
        self.settle()
        return m

    def test_01_drag_stack_and_undo(self):
        m=self.setup_klondike()
        original=copy.deepcopy(m.cols)
        self.drag((390,355),(250,405))
        self.assertEqual([c.rank for c in m.cols[1]],[6,5,4])
        self.assertEqual(m.cols[2],[])
        self.assertTrue(self.a.effects.busy)
        self.settle();self.a.extra.undo();self.settle()
        self.assertEqual(m.cols,original)

    def test_02_invalid_drop_preserves_every_card(self):
        m=self.setup_klondike();before=copy.deepcopy(m.cols)
        self.drag((100,400),(500,100))
        self.assertEqual(m.cols,before)
        self.assertEqual(len(m.history),0)
        self.assertTrue(self.a.effects.busy)
        self.assertIn('returned',m.message)
        self.settle()
        self.assertIsNone(self.a.effects.drag)

    def test_03_foundation_snap(self):
        m=self.setup_klondike()
        self.drag((100,400),(865,230))
        self.assertEqual(m.foundations['hearts'],[Card(1,'hearts')])
        self.assertFalse(m.cols[0])
        self.settle()
        # Foundation cards can return to a legal tableau target (not an empty column).
        m.cols[0]=[Card(2,'clubs')]
        self.settle()
        self.drag((865,230),(100,400))
        self.assertEqual(m.cols[0],[Card(2,'clubs'),Card(1,'hearts')])

    def test_04_click_to_move_retained(self):
        m=self.setup_klondike()
        self.down((100,400));self.up((100,400))
        self.assertEqual(self.a.extra.selected,('col',0,0))
        self.down((865,230));self.up((865,230))
        self.assertEqual(len(m.foundations['hearts']),1)

    def test_05_drag_free_cell(self):
        a=self.a;a.start('FreeCell');m=a.extra.model
        self.settle()
        rect,index=next((r,i) for r,i in a.hits if i==('extra',('tableau',0,6)))
        card=m.cols[0][-1]
        self.drag((rect.centerx,rect.bottom-5),(65,230))
        self.assertEqual(m.cells[0],card)
        self.assertEqual(len(m.cols[0]),6)

    def test_06_poker_snap_to_empty_square(self):
        a=self.a;a.start('Poker Squares');card=a.current;self.settle()
        self.drag((850,310),(145,190))
        self.assertEqual(a.board[0],card)
        self.assertNotEqual(a.current,card)
        self.settle()
        second=a.current
        self.drag((850,310),(145,190))
        self.assertEqual(a.current,second)
        self.assertEqual(sum(c is not None for c in a.board),1)

    def test_07_trick_card_drag_and_illegal_return(self):
        for name in ('Hearts','Spades'):
            a=self.a;a.start(name);m=a.extra.model
            if m.phase=='pass':m.selected=[0,1,2];m.pass_cards()
            while m.phase=='bid':m.bid(3)
            while m.turn!=0:m.ai_step()
            self.settle()
            i=m.legal_indices(0)[0];card=m.hands[0][i]
            self.drag((65+i*78,650),(530,420))
            self.assertIn((0,card),m.trick)
            self.assertEqual(len(m.hands[0]),12)
            self.settle()

    def test_08_pair_drag(self):
        a=self.a;a.start('Eleven Out')
        a.board[0]=Card(5,'clubs');a.board[1]=Card(6,'hearts');a.done=False
        self.settle();self.drag((340,200),(485,200))
        self.assertEqual(a.score,2)
        a.start('Pyramid 13')
        a.board[21]=Card(5,'clubs');a.board[22]=Card(8,'hearts')
        self.settle();self.drag((110,570),(205,570))
        self.assertIsNone(a.board[21]);self.assertIsNone(a.board[22])

    def test_09_cancel_and_focus_loss(self):
        m=self.setup_klondike();before=copy.deepcopy(m.cols)
        self.down((100,400));self.move((600,400))
        self.assertTrue(self.a.drag.active)
        self.event(self.a.pg.WINDOWFOCUSLOST)
        self.assertFalse(self.a.drag.engaged)
        self.assertIsNone(self.a.effects.drag)
        self.up((600,400));self.settle()
        self.assertEqual(m.cols,before)

    def test_10_scaled_coordinates(self):
        m=self.setup_klondike()
        self.a.screen=self.a.pg.display.set_mode((825,600))
        self.drag((75,300),(649,173))
        self.assertEqual(len(m.foundations['hearts']),1)

    def test_11_rules_menu_and_fx(self):
        self.setup_klondike();a=self.a
        a.toggle_help();a.draw();self.assertFalse(a.effects.busy)
        a.toggle_help();a.draw();self.assertFalse(a.effects.busy)
        a.effects.toggle();self.assertFalse(a.effects.enabled)
        self.drag((100,400),(865,230))
        self.assertFalse(a.effects.busy)
        a.open_menu();a.draw()
        self.assertEqual(len(a.effects.scene),0)

    def test_12_all_screens_deal_and_flip(self):
        a=self.a
        for name in RULES:
            a.start(name);a.draw();self.assertTrue(a.effects.scene)
            self.settle();a.toggle_help();a.draw();a.toggle_help();self.settle()
        a.start('Memory');self.settle();a.select(0);a.draw()
        self.assertTrue(a.effects.flips)
        self.settle()

    def test_13_covered_waste_top_is_not_discarded(self):
        a=self.a;a.start('Klondike');self.settle()
        a.extra.draw_stock();self.settle()
        covered=a.extra.model.waste[-1]
        a.extra.draw_stock();a.draw()
        self.assertIn(covered,a.extra.model.waste)
        self.assertFalse(a.effects.departures)

    def test_14_busy_input_and_escape(self):
        a=self.a;a.start('Klondike');a.draw()
        self.assertTrue(a.effects.busy)
        self.down((100,400));self.assertFalse(a.drag.engaged)
        self.settle()
        m=self.setup_klondike();before=copy.deepcopy(m.cols)
        self.down((100,400));self.move((500,400))
        self.event(a.pg.KEYDOWN,key=a.pg.K_ESCAPE)
        self.assertFalse(a.drag.engaged)
        self.assertEqual(a.game,'Klondike')
        self.assertEqual(m.cols,before)


if __name__=='__main__':unittest.main()
