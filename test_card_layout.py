"""Size/spacing sliders, clipping, scrolling and resized drag/drop regression tests."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from pathlib import Path
import tempfile
import unittest
from card_games import App,Card,RULES
from settings_menu import Preferences
from card_layout import CARD_DEFAULTS


class CardLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.path=Path(cls.temp.name)/'settings.json'
        cls.a=App(settings_path=cls.path)
    @classmethod
    def tearDownClass(cls):cls.a.pg.quit();cls.temp.cleanup()
    def setUp(self):
        a=self.a;a.settings.reset();a.appearance.apply();a.settings_panel.tab='audio';a.settings_open=False;a.effects.enabled=True
        a.open_menu();a.layout.reset();a.screen=a.pg.display.set_mode((1100,800))
    def draw(self):self.a.draw();self.a.draw(now=self.a.effects.now+2500)
    def event(self,t,pos=None,**kw):
        if pos is not None:kw['pos']=pos
        self.a.handle_event(self.a.pg.event.Event(t,kw))
    def drag(self,start,end):
        a=self.a;self.event(a.pg.MOUSEBUTTONDOWN,start,button=1)
        self.event(a.pg.MOUSEMOTION,end,rel=(0,0),buttons=(1,0,0));self.event(a.pg.MOUSEBUTTONUP,end,button=1)
    def large(self):
        for key,value in [('card_scale',1.5),('side_spacing',1.5),('stack_spacing',2)]:self.a.settings.set(key,value)
    def test_01_slider_mouse_and_persistence(self):
        a=self.a;a.open_settings();a.settings_panel.tab='cards';a.draw()
        for key,y in [('card_scale',265),('side_spacing',350),('stack_spacing',435)]:
            self.event(a.pg.MOUSEBUTTONDOWN,(400,y),button=1)
            self.event(a.pg.MOUSEMOTION,(850,y),rel=(450,0),buttons=(1,0,0))
            self.event(a.pg.MOUSEBUTTONUP,(850,y),button=1)
            self.assertEqual(Preferences(self.path)[key],a.settings_panel.card_menu.bounds[key][1])
    def test_02_clamped_preferences(self):
        p=Preferences(self.path)
        p.set('card_scale',999);self.assertEqual(p['card_scale'],1.5)
        p.set('side_spacing',-2);self.assertEqual(p['side_spacing'],.5)
        old=p['stack_spacing'];p.set('stack_spacing',True);self.assertEqual(p['stack_spacing'],old)
    def test_03_card_width_changes(self):
        a=self.a;a.start('Eleven Out');self.draw();normal=a.effects.scene[0]['rect'][2]
        a.settings.set('card_scale',1.5);a.effects.quiet_once=True;self.draw()
        self.assertGreater(a.effects.scene[0]['rect'][2],normal)
    def test_04_side_and_stack_spacing_are_independent(self):
        a=self.a;a.start('Klondike');m=a.extra.model
        before=a.layout.solitaire(m)
        a.settings.set('stack_spacing',2);after=a.layout.solitaire(m)
        self.assertEqual(before['step'],after['step']);self.assertGreater(after['stack'],before['stack'])
        a.settings.set('side_spacing',.5);narrow=a.layout.solitaire(m)
        self.assertLess(narrow['step'],after['step'])
    def test_05_large_drag_to_foundation(self):
        a=self.a;self.large();a.start('Klondike');m=a.extra.model
        m.cols=[[Card(1,'hearts')]]+[[] for _ in range(6)];m.hidden=[0]*7;self.draw()
        source=next(r for r,k in a.hits if k==('extra',('tableau',0,0)))
        target=next(r for d,r in a.extra.drop_zones if d==('foundation','hearts'))
        self.drag(source.center,target.center)
        self.assertEqual(len(m.foundations['hearts']),1)
    def test_06_long_column_scroll_keeps_short_columns_visible(self):
        a=self.a;self.large();a.start('FreeCell');m=a.extra.model
        m.cols[0]=[Card(r,'clubs' if r%2 else 'hearts') for r in range(13,0,-1)]
        self.draw();self.assertGreater(a.layout.maximum,0)
        a.layout.scroll_to(a.layout.maximum);a.draw()
        for i,col in enumerate(m.cols):
            self.assertTrue(any(k==('extra',('tableau',i,len(col)-1)) for r,k in a.hits))
        self.assertTrue(all(r.top>=a.layout.view.top and r.bottom<=a.layout.view.bottom for r,k in a.hits if isinstance(k,tuple) and k[0]=='extra' and k[1][0]=='tableau'))
    def test_07_scrollbar_drag_and_wheel_do_not_change_cards(self):
        a=self.a;self.large();a.start('FreeCell');m=a.extra.model;before=[c[:] for c in m.cols]
        self.draw();self.assertGreater(a.layout.maximum,0)
        self.event(a.pg.MOUSEWHEEL,y=-2,x=0)
        self.assertGreater(a.layout.offset,0);self.assertEqual(m.cols,before)
        self.drag(a.layout.thumb.center,(a.layout.track.centerx,a.layout.track.top))
        self.assertEqual(a.layout.offset,0);self.assertEqual(m.cols,before)
    def test_08_poker_bottom_row_is_reachable_and_drop_is_correct(self):
        a=self.a;self.large();a.start('Poker Squares');self.draw()
        a.layout.scroll_to(a.layout.maximum);a.draw()
        dest=a.layout.poker_rect(24).clip(a.layout.view)
        source=next(r for r,k in a.hits if k==('poker_next',));card=a.current
        self.drag(source.center,dest.center)
        self.assertEqual(a.board[24],card)
    def test_09_hand_cards_and_hit_areas_stay_inside_window(self):
        a=self.a;self.large()
        for game in ('Hearts','Spades'):
            a.start(game);self.draw()
            hits=[r for r,k in a.hits if isinstance(k,tuple) and k[0]=='extra' and k[1][0]=='hand']
            self.assertEqual(len(hits),13)
            self.assertTrue(all(r.left>=0 and r.right<=1100 and r.bottom<=720 for r in hits))
            self.assertTrue(all(hits[n].x<hits[n+1].x for n in range(12)))
    def test_10_memory_all_24_cards_visible_at_maximum(self):
        a=self.a;self.large();a.start('Memory');self.draw()
        self.assertEqual(len(a.hits),24)
        self.assertTrue(all(r.left>=0 and r.right<=1100 and 145<=r.top<r.bottom<=720 for r,_ in a.hits))
    def test_11_reset_card_preferences_preserves_other_settings(self):
        a=self.a;self.large();a.settings.set('volume',.2);a.settings.set('foreground','#123456')
        a.settings_panel.card_menu.defaults()
        for key,value in CARD_DEFAULTS.items():self.assertEqual(a.settings[key],value)
        self.assertEqual(a.settings['volume'],.2);self.assertEqual(a.settings['foreground'],'#123456')
    def test_12_all_games_render_extreme_settings_and_keep_buttons_visible(self):
        a=self.a
        for scale,side,stack in ((.75,.5,.65),(1.5,1.5,2)):
            for key,value in [('card_scale',scale),('side_spacing',side),('stack_spacing',stack)]:a.settings.set(key,value)
            for game in RULES:
                a.start(game);self.draw()
                self.assertTrue(all(0<=r.left and r.right<=1100 and r.bottom<=800 for r,_ in a.buttons),game)
                for spec in a.effects.scene:
                    x,y,w,h=spec['rect']
                    if spec.get('clip') is None:self.assertTrue(0<=x and x+w<=1100 and y+h<=720,(game,spec['rect']))


if __name__=='__main__':unittest.main()
