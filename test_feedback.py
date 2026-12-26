"""Sound controls and celebration checks; SDL dummy drivers make these headless."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import wave
import array
from card_games import App, Card, SUITS
from game_feedback import CardSounds


class FeedbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.path=Path(cls.temp.name)/'settings.json'
        cls.a=App(settings_path=cls.path)
        cls.real_channels=cls.a.sound.channels[:]

    @classmethod
    def tearDownClass(cls):
        cls.a.pg.quit();cls.temp.cleanup()

    def setUp(self):
        self.a.sound.channels=self.real_channels[:]
        self.a.sound.enabled=True
        self.a.sound.last={}
        self.a.effects.enabled=True
        self.a.open_menu()

    def settle(self):
        self.a.draw();self.a.draw(now=self.a.effects.now+2000)

    def test_01_sound_files_are_decodable_and_not_silent(self):
        self.assertTrue(self.a.sound.available)
        root=Path(__file__).parent/'sounds'
        for name in ('deal','move'):
            with wave.open(str(root/(name+'.wav'))) as w:
                self.assertEqual(w.getsampwidth(),2)
                duration=w.getnframes()/w.getframerate()
                samples=array.array('h',w.readframes(w.getnframes()))
            self.assertGreater(duration,.1);self.assertLess(duration,.5)
            peak=max(abs(n) for n in samples)/32768
            self.assertGreater(peak,.02);self.assertLess(peak,.95)

    def test_02_mute_stops_channels_queue_and_future_playback(self):
        s=self.a.sound;s.channels=[MagicMock(),MagicMock()]
        s.deal(52,0);self.assertEqual(len(s.queue),6)
        s.toggle();self.assertFalse(s.enabled);self.assertEqual(s.queue,[])
        for ch in s.channels:ch.stop.assert_called_once()
        self.assertFalse(s.play('move',1000))
        for ch in s.channels:ch.play.assert_not_called()

    def test_03_preference_is_remembered(self):
        self.a.sound.toggle()
        loaded=CardSounds(self.a,settings_path=self.path)
        self.assertFalse(loaded.enabled)
        self.a.sound.toggle()
        loaded=CardSounds(self.a,settings_path=self.path)
        self.assertTrue(loaded.enabled)

    def test_04_deals_moves_and_no_sound_for_idle_frames(self):
        a=self.a;a.start('Klondike')
        with patch.object(a.sound,'play',return_value=True) as play:
            a.draw()
            self.assertEqual(play.call_args[0][0],'deal')
            a.draw(now=a.effects.now+2000)
            play.reset_mock()
            a.draw();a.draw();play.assert_not_called()
            a.effects.toggle()
            a.extra.draw_stock();a.draw()
            self.assertEqual(play.call_args[0][0],'move')

    def test_05_sound_button_is_reachable_during_a_deal(self):
        a=self.a;a.start('Klondike');a.draw();self.assertTrue(a.effects.busy)
        a.handle_event(a.pg.event.Event(a.pg.MOUSEBUTTONDOWN,button=1,pos=(900,100)))
        self.assertFalse(a.sound.enabled);self.assertEqual(a.sound.queue,[])
        self.assertTrue(a.effects.enabled)

    def test_06_missing_assets_and_audio_device_are_nonfatal(self):
        missing=CardSounds(self.a,settings_path=self.path,sound_dir=Path(self.temp.name)/'missing')
        self.assertFalse(missing.available);self.assertFalse(missing.play('deal'))
        with patch.object(self.a.pg.mixer,'get_init',return_value=None),patch.object(
                self.a.pg.mixer,'init',side_effect=self.a.pg.error('no device')):
            failed=CardSounds(self.a,settings_path=self.path)
        self.assertFalse(failed.available);self.assertEqual(failed.label,'Sound: N/A')

    def test_07_win_is_one_shot_and_undo_rearms_it(self):
        a=self.a;a.start('Eleven Out');self.settle()
        a.board=[None]*9;a.done=True;a.draw()
        f=a.feedback
        self.assertTrue(f.celebrated);self.assertEqual(len(f.particles),130)
        started=f.started
        a.draw(now=started+4000)
        self.assertEqual(f.started,started)
        a.board[0]=Card(2,'clubs');a.draw()
        self.assertFalse(f.celebrated);self.assertIsNone(f.started)
        a.board=[None]*9;a.draw()
        self.assertTrue(f.celebrated)

    def test_08_blocked_deal_does_not_celebrate(self):
        a=self.a;a.start('Eleven Out')
        a.board=[Card(2,'clubs')]*9;a.done=True;a.draw()
        self.assertIsNone(a.feedback.started)

    def test_09_blackjack_wins_and_losses(self):
        a=self.a;a.start('Blackjack')
        a.player=[Card(1,'clubs'),Card(13,'clubs')]
        a.dealer=[Card(10,'clubs'),Card(9,'clubs')]
        a.settle();a.draw();self.assertTrue(a.feedback.celebrated)
        a.player=[Card(13,'clubs'),Card(12,'clubs'),Card(5,'clubs')]
        a.settle();a.draw();self.assertFalse(a.feedback.celebrated)

    def test_10_hearts_and_spades_only_celebrate_human_match_wins(self):
        a=self.a
        for name,win,lose in [('Hearts',[10,105,40,50],[105,10,40,50]),('Spades',[502,300],[200,503])]:
            a.start(name);m=a.extra.model;m.phase='hand_end';m.scores=win
            a.draw();self.assertFalse(a.feedback.celebrated)
            m.phase='match_end';a.draw();self.assertTrue(a.feedback.celebrated)
            m.scores=lose;a.draw();self.assertFalse(a.feedback.celebrated)

    def test_11_solitaire_win_and_menu_reset(self):
        a=self.a;a.start('Klondike');m=a.extra.model
        m.stock=[];m.waste=[];m.cols=[[] for _ in range(7)];m.hidden=[0]*7
        m.foundations={s:[Card(r,s) for r in range(1,14)] for s in SUITS}
        a.draw();self.assertTrue(a.feedback.celebrated)
        a.open_menu();a.draw();self.assertIsNone(a.feedback.started)
        self.assertEqual(a.sound.queue,[])

    def test_12_rules_pause_celebration_and_visuals_are_independent(self):
        a=self.a;a.start('Memory');a.done=True;a.draw()
        start=a.feedback.started
        a.help=True;a.draw(now=start+100)
        a.help=False;a.draw(now=start+1100)
        self.assertEqual(a.feedback.started,start+1000)
        a.effects.toggle();a.draw();self.assertTrue(a.sound.enabled)
        self.assertTrue(a.feedback.celebrated)


if __name__=='__main__':unittest.main()
