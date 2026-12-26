"""Preference validation, live sliders, modal input and timing tests."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from pathlib import Path
import tempfile
import json
import unittest
from unittest.mock import patch
from card_games import App,Card
from settings_menu import Preferences,DEFAULTS


class SettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.path=Path(cls.temp.name)/'settings.json'
        cls.a=App(settings_path=cls.path)

    @classmethod
    def tearDownClass(cls):cls.a.pg.quit();cls.temp.cleanup()

    def setUp(self):
        self.a.settings.reset();self.a.settings.save()
        self.a.effects.enabled=True
        self.a.sound.apply_volume()
        self.a.settings_open=False
        self.a.open_menu()
        self.a.screen=self.a.pg.display.set_mode((1100,800))

    def event(self,kind,pos=None,**kw):
        if pos is not None:kw['pos']=pos
        self.a.handle_event(self.a.pg.event.Event(kind,kw))

    def test_01_defaults_and_old_mute_file(self):
        self.path.write_text('{"sound_enabled":false}')
        p=Preferences(self.path)
        self.assertFalse(p['sound_enabled'])
        self.assertEqual(p['volume'],.6)
        self.assertEqual(p['deal_speed'],1.0)

    def test_02_bad_values_are_safe(self):
        self.path.write_text('{"volume":99,"deal_speed":0,"move_speed":NaN,"sound_enabled":"false","effects_enabled":null}')
        p=Preferences(self.path)
        self.assertEqual(p['volume'],1)
        self.assertEqual(p['deal_speed'],.25)
        self.assertEqual(p['move_speed'],1)
        self.assertTrue(p['sound_enabled']);self.assertTrue(p['effects_enabled'])
        self.path.write_text('broken json')
        self.assertEqual(Preferences(self.path).values,DEFAULTS)

    def test_03_settings_button_opens_during_deal(self):
        a=self.a;a.start('FreeCell');a.draw()
        self.assertTrue(a.effects.busy)
        self.event(a.pg.MOUSEBUTTONDOWN,(730,100),button=1)
        self.assertTrue(a.settings_open)
        self.assertFalse(a.effects.busy)
        self.assertEqual(a.hits,[])

    def test_04_volume_slider_changes_active_channels_and_saves(self):
        a=self.a;a.open_settings();a.draw()
        self.event(a.pg.MOUSEBUTTONDOWN,(400,265),button=1)
        self.assertEqual(a.settings['volume'],0)
        self.assertEqual(a.sound.channels[0].get_volume(),0)
        self.event(a.pg.MOUSEMOTION,(625,265),rel=(225,0),buttons=(1,0,0))
        self.assertAlmostEqual(a.settings['volume'],.5)
        self.assertAlmostEqual(a.sound.channels[0].get_volume(),.5,places=2)
        self.event(a.pg.MOUSEBUTTONUP,(850,265),button=1)
        self.assertEqual(a.settings['volume'],1)
        self.assertEqual(Preferences(self.path)['volume'],1)

    def test_05_speed_slider_clamps_and_persists(self):
        a=self.a;a.open_settings();a.draw()
        for key,y in [('deal_speed',350),('move_speed',435)]:
            self.event(a.pg.MOUSEBUTTONDOWN,(400,y),button=1)
            self.assertEqual(a.settings[key],.25)
            self.event(a.pg.MOUSEBUTTONUP,(1000,y),button=1)
            self.assertEqual(a.settings[key],3)
        loaded=Preferences(self.path)
        self.assertEqual(loaded['deal_speed'],3);self.assertEqual(loaded['move_speed'],3)

    def test_06_settings_is_modal_and_escape_returns_to_same_deal(self):
        a=self.a;a.start('Hearts');m=a.extra.model
        before=[hand[:] for hand in m.hands]
        a.open_settings();a.draw()
        self.event(a.pg.KEYDOWN,key=a.pg.K_n)
        self.assertTrue(a.settings_open)
        self.assertEqual(m.hands,before)
        self.event(a.pg.KEYDOWN,key=a.pg.K_ESCAPE)
        self.assertFalse(a.settings_open);self.assertEqual(a.game,'Hearts')
        self.assertIs(a.extra.model,m);self.assertEqual(m.hands,before)

    def test_07_restore_defaults_preserves_unknown_preferences(self):
        self.path.write_text('{"unrelated":"keep"}')
        a=self.a;a.open_settings();a.settings.set('volume',0);a.settings.set('move_speed',3)
        a.settings_panel.defaults()
        self.assertEqual(a.settings.values,DEFAULTS)
        self.assertEqual(json.loads(self.path.read_text())['unrelated'],'keep')

    def test_08_mute_preserves_volume_and_speed(self):
        a=self.a;a.settings.set('volume',.3);a.settings.set('deal_speed',2.5)
        a.sound.toggle()
        p=Preferences(self.path)
        self.assertFalse(p['sound_enabled']);self.assertEqual(p['volume'],.3);self.assertEqual(p['deal_speed'],2.5)
        a.sound.toggle();self.assertAlmostEqual(a.sound.channels[0].get_volume(),.3,places=2)

    def test_09_fast_and_slow_deal_flights(self):
        a=self.a
        for speed,expected in ((.25,1200),(3,100)):
            a.settings.set('deal_speed',speed);a.start('FreeCell');a.draw()
            self.assertTrue(a.effects.flights)
            self.assertTrue(all(f.duration==expected for f in a.effects.flights.values()))

    def test_10_movement_timing_is_separate(self):
        a=self.a;a.settings.set('deal_speed',3);a.settings.set('move_speed',.25)
        a.start('Klondike');m=a.extra.model
        m.cols=[[Card(1,'hearts')]]+[[] for _ in range(6)];m.hidden=[0]*7
        a.draw();a.draw(now=a.effects.now+2000)
        m.move(('col',0,0),('foundation','hearts'));a.draw()
        card=m.foundations['hearts'][0]
        self.assertEqual(a.effects.flights[card.uid].duration,1200)

    def test_11_deal_sound_spacing_follows_speed(self):
        a=self.a
        for speed,spacing in ((.25,360),(3,30)):
            a.settings.set('deal_speed',speed);a.sound.deal(12,100)
            self.assertEqual(a.sound.queue[1][0]-a.sound.queue[0][0],spacing)

    def test_12_focus_loss_saves_and_scaled_mouse_works(self):
        a=self.a;a.open_settings();a.draw()
        a.screen=a.pg.display.set_mode((825,600))
        self.event(a.pg.MOUSEBUTTONDOWN,(300,199),button=1)
        self.event(a.pg.MOUSEMOTION,(638,199),rel=(338,0),buttons=(1,0,0))
        self.event(a.pg.WINDOWFOCUSLOST)
        self.assertIsNone(a.settings_panel.active)
        self.assertEqual(Preferences(self.path)['volume'],1)

    def test_13_keyboard_shortcut_and_preview_does_not_change_deck(self):
        a=self.a;a.start('Spider (1 suit)');m=a.extra.model
        original=m.stock[:]
        self.event(a.pg.KEYDOWN,key=a.pg.K_s)
        for _ in range(4):a.draw()
        self.assertEqual(m.stock,original)
        self.assertTrue(a.settings_open)

    def test_14_save_failure_is_nonfatal(self):
        a=self.a;a.open_settings()
        with patch.object(Path,'replace',side_effect=OSError('read only')):
            a.settings_panel.adjust('volume',625);a.settings_panel.save()
        self.assertEqual(a.settings['volume'],.5)
        self.assertIn('could not be saved',a.settings_panel.message)

    def test_15_stock_draw_uses_dealing_speed(self):
        a=self.a;a.settings.set('deal_speed',3);a.settings.set('move_speed',.25)
        a.start('Klondike');a.draw();a.draw(now=a.effects.now+2000)
        a.extra.draw_stock();card=a.extra.model.waste[-1];a.draw()
        self.assertEqual(a.effects.flights[card.uid].duration,100)
        self.assertEqual(a.effects.flips[card.uid][2],100)

    def test_16_computer_play_uses_movement_speed(self):
        a=self.a;a.settings.set('deal_speed',3);a.settings.set('move_speed',.25)
        a.start('Spades');m=a.extra.model
        while m.phase=='bid':m.bid(3)
        a.draw();a.draw(now=a.effects.now+2000)
        p=m.turn;i=m.legal_indices(p)[-1];card=m.hands[p][i]
        m.play(i);a.draw()
        self.assertEqual(a.effects.flights[card.uid].duration,1200)


if __name__=='__main__':unittest.main()
