"""Keep a fault-handler destination open for the lifetime of the game process."""
import faulthandler
import os
from pathlib import Path
import sys
import tempfile
from datetime import datetime

_stream=None
_restore_stderr=False


def mark(stage):
    if _stream is not None:
        try:_stream.write(stage+'\n');_stream.flush()
        except (OSError,ValueError):pass


def begin(folder):
    global _stream,_restore_stderr
    end()
    for directory in (Path(folder),Path(tempfile.gettempdir())/'jh_card_collection'):
        try:
            directory.mkdir(parents=True,exist_ok=True)
            path=directory/'native_startup.log'
            if path.exists():
                try:os.replace(path,directory/'native_startup.previous.log')
                except OSError:pass
            _stream=path.open('w',encoding='utf-8',buffering=1)
            try:path.chmod(0o600)
            except OSError:pass
            _restore_stderr=faulthandler.is_enabled()
            faulthandler.enable(file=_stream,all_threads=True)
            mark('JH Card Collection native diagnostics — '+datetime.now().isoformat(timespec='seconds'))
            mark('Python '+sys.version.replace('\n',' '));mark('Interpreter: '+sys.executable)
            return path
        except (OSError,ValueError,RuntimeError):
            if _stream is not None:_stream.close();_stream=None
    return None


def end():
    global _stream,_restore_stderr
    if _stream is not None:
        try:
            faulthandler.disable()
            if _restore_stderr:faulthandler.enable(file=sys.__stderr__)
        finally:_stream.close();_stream=None;_restore_stderr=False
