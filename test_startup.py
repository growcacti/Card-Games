"""Launcher permissions, quoted paths, preserved errors and clean startup."""
import os
import contextlib
import io
import sys
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import start_game


class StartupTests(unittest.TestCase):
    def setUp(self):
        self.silence=contextlib.redirect_stderr(io.StringIO());self.silence.__enter__();self.addCleanup(self.silence.__exit__,None,None,None)
    def test_startup_error_produces_report_instead_of_disappearing(self):
        with tempfile.TemporaryDirectory() as d:
            reports=[]
            def broken(*args):raise RuntimeError('example display failure')
            self.assertEqual(start_game.main([],loader=broken,reporter=lambda details,path:reports.append((details,path)),log_folder=d),1)
            details,path=reports[0];self.assertIn('example display failure',details);self.assertIn('Traceback',details)
            self.assertEqual(path.read_text(),details)
    def test_runtime_errors_are_reported_and_success_does_not_make_log(self):
        with tempfile.TemporaryDirectory() as d:
            class Fine:
                def __init__(self,*args):pass
                def run(self):pass
            self.assertEqual(start_game.main([],loader=Fine,log_folder=d),0)
            self.assertFalse((Path(d)/'last_error.txt').exists())
            self.assertIn('Clean exit',(Path(d)/'native_startup.log').read_text())
            class Broken(Fine):
                game='Higher or Lower'
                def run(self):raise ValueError('example move error')
            reports=[]
            self.assertEqual(start_game.main([],loader=Broken,reporter=lambda details,path:reports.append(details),log_folder=d),1)
            self.assertIn('Higher or Lower',reports[0])
    def test_missing_dependency_has_setup_guidance(self):
        with tempfile.TemporaryDirectory() as d:
            def missing(*args):raise ModuleNotFoundError("No module named 'pygame'",name='pygame')
            reports=[]
            self.assertEqual(start_game.main([],loader=missing,reporter=lambda details,path:reports.append(details),log_folder=d),1)
            self.assertIn('Pygame is missing',reports[0])
    def test_direct_card_games_entry_reports_import_error(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)
            for name in ('card_games.py','start_game.py','native_diagnostics.py'):shutil.copy2(Path(__file__).parent/name,dest/name)
            # Missing the other modules reproduces a partly extracted/copied game.
            env=dict(os.environ,XDG_CONFIG_HOME=str(dest/'config'),DISPLAY='',WAYLAND_DISPLAY='')
            env['PATH']=str(dest/'empty-bin')
            result=subprocess.run([sys.executable,str(dest/'card_games.py')],env=env,capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,1)
            reports=list((dest/'config').rglob('last_error.txt'))
            self.assertEqual(len(reports),1)
            self.assertIn('ModuleNotFoundError',reports[0].read_text())
            self.assertIn('Extract the complete ZIP',reports[0].read_text())

    @unittest.skipUnless(os.name=='posix','Linux launcher')
    def test_alias_and_bash_fallback_with_spaces_and_no_execute_permission(self):
        root=Path(__file__).parent
        self.assertTrue(os.access(root/'Start_Linux.sh',os.X_OK));self.assertTrue(os.access(root/'start.sh',os.X_OK))
        with tempfile.TemporaryDirectory(prefix='cards with spaces ') as d:
            dest=Path(d)
            for name in ('start.sh','Start_Linux.sh'):shutil.copy2(root/name,dest/name)
            (dest/'Start_Linux.sh').chmod(0o644)
            runner=dest/'.venv/bin/python';runner.parent.mkdir(parents=True)
            runner.write_text('#!/usr/bin/env bash\nprintf "%s\\n" "$@"\n');runner.chmod(0o755)
            result=subprocess.run(['bash',str(dest/'start.sh'),'--assets','cards with spaces'],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stdout.splitlines(),['start_game.py','--assets','cards with spaces'])

if __name__=='__main__':unittest.main()
