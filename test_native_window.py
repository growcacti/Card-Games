"""Regress the borrowed-window crash in an isolated process, plus move persistence."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from card_games import App
from settings_menu import Preferences


class NativeWindowTests(unittest.TestCase):
    def child(self,code,directory):
        env=dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy',XDG_CONFIG_HOME=str(Path(directory)/'config'))
        result=subprocess.run([sys.executable,'-X','faulthandler','-c',code,str(directory)],cwd=Path(__file__).parent,env=env,capture_output=True,text=True,timeout=40)
        self.assertEqual(result.returncode,0,result.stdout+'\n'+result.stderr)
    def test_gc_and_event_pumping_after_startup_and_fullscreen(self):
        with tempfile.TemporaryDirectory() as d:
            self.child('''
import gc,sys
from pathlib import Path
from card_games import App
app=App(settings_path=Path(sys.argv[1])/'settings.json')
app.effects.enabled=False
app.start('Klondike')
for n in range(35):
    gc.collect()
    junk=[bytearray(48) for _ in range(20000)]
    for event in app.pg.event.get():app.handle_event(event)
    app.draw();app.screen.fill((0,0,0));app.pg.display.flip()
    if n%7==0:
        size=app.screen.get_size()
        app.window.toggle();app.draw()
        app.window.toggle();app.draw()
        assert app.screen.get_size()==size
assert app.extra.model.kind=='Klondike'
app.handle_event(app.pg.event.Event(app.pg.QUIT));app.pg.quit()
''',d)
    def test_fault_handler_records_a_native_abort(self):
        if os.name!='posix':self.skipTest('POSIX signal test')
        with tempfile.TemporaryDirectory() as d:
            code='''
import os,resource,sys
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
import native_diagnostics
native_diagnostics.begin(sys.argv[1])
native_diagnostics.mark('before deliberately simulated native failure')
os.abort()
'''
            result=subprocess.run([sys.executable,'-c',code,d],cwd=Path(__file__).parent,capture_output=True,text=True,timeout=10)
            self.assertNotEqual(result.returncode,0)
            text=(Path(d)/'native_startup.log').read_text()
            self.assertIn('before deliberately simulated native failure',text)
            self.assertIn('Fatal Python error',text)
            self.assertIn('line',text)
    def test_window_movement_is_saved_and_fullscreen_moves_do_not_replace_it(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'settings.json';a=App(settings_path=path)
            try:
                a.handle_event(a.pg.event.Event(a.pg.WINDOWMOVED,x=40,y=55));a.window.save()
                self.assertEqual((Preferences(path)['window_x'],Preferences(path)['window_y']),(40,55))
                a.window.toggle();a.handle_event(a.pg.event.Event(a.pg.WINDOWMOVED,x=0,y=0));a.window.save()
                self.assertEqual(a.window.normal[2:],(40,55))
                a.window.toggle();self.assertEqual(a.window.normal[2:],(40,55))
            finally:a.pg.quit()

if __name__=='__main__':unittest.main()
