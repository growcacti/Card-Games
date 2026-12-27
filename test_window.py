"""Window bounds, fullscreen restoration and persistence without game changes."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import json,tempfile,unittest
from pathlib import Path
from card_games import App
from settings_menu import Preferences
from window_settings import fit_bounds

class WindowTests(unittest.TestCase):
    def test_offscreen_and_small_display(self):
        self.assertEqual(fit_bounds(1100,800,9000,9000,(1024,768)),(1024,768,0,0))
        self.assertEqual(fit_bounds(900,600,20,30,(1920,1080)),(900,600,20,30))
        self.assertEqual(fit_bounds(1100,800,-1,-1,(1920,1080)),(1100,800,410,140))
    def test_saved_fullscreen_is_restored_on_start(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';path.write_text(json.dumps({'fullscreen':True,'window_width':900,'window_height':600,'window_x':25,'window_y':35}))
            a=App(settings_path=path)
            try:
                self.assertTrue(a.window.fullscreen);self.assertEqual(a.window.normal[:2],(900,600))
                a.window.toggle();self.assertEqual(a.screen.get_size(),(900,600))
                self.assertEqual(a.window.normal[2:],(25,35))
            finally:a.pg.quit()
    def test_malformed_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';path.write_text(json.dumps({'window_width':0,'window_height':999999,'window_x':'bad','fullscreen':'true'}))
            p=Preferences(path);self.assertEqual(p['window_width'],640);self.assertEqual(p['window_height'],16000);self.assertEqual(p['window_x'],-1);self.assertFalse(p['fullscreen'])
    def test_fullscreen_preserves_normal_bounds_and_deal_and_is_saved(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';path.write_text(json.dumps({'window_width':900,'window_height':600,'window_x':20,'window_y':30}))
            a=App(settings_path=path)
            try:
                self.assertEqual(a.screen.get_size(),(900,600));a.start('Rummy');model=a.collection.model;hands=[h[:] for h in model.hands]
                a.window.save();bounds=a.window.normal
                a.handle_event(a.pg.event.Event(a.pg.KEYDOWN,key=a.pg.K_F11));self.assertTrue(a.window.fullscreen)
                self.assertEqual(a.window.normal,bounds);self.assertTrue(Preferences(path)['fullscreen']);self.assertEqual(model.hands,hands)
                a.open_settings();a.handle_event(a.pg.event.Event(a.pg.KEYDOWN,key=a.pg.K_F11))
                self.assertFalse(a.window.fullscreen);self.assertTrue(a.settings_open);self.assertEqual(a.screen.get_size(),(900,600));self.assertEqual(model.hands,hands)
                a.window.save();p=Preferences(path);self.assertEqual(p['window_width'],900);self.assertFalse(p['fullscreen'])
                a.handle_event(a.pg.event.Event(a.pg.QUIT));self.assertFalse(a.running)
            finally:a.pg.quit()
if __name__=='__main__':unittest.main()
