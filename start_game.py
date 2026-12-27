"""Launch the collection and keep startup errors available for troubleshooting."""
import argparse
from datetime import datetime
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import traceback
import native_diagnostics


def error_folder():
    if os.name=='nt':root=Path(os.environ.get('APPDATA',Path.home()))
    else:root=Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config'))
    return root/'jh_card_collection'


def write_error(details,folder=None):
    preferred=Path(folder) if folder is not None else error_folder()
    for directory in (preferred,Path(tempfile.gettempdir())/'jh_card_collection'):
        try:
            directory.mkdir(parents=True,exist_ok=True)
            path=directory/'last_error.txt'
            path.write_text(details,encoding='utf-8')
            try:path.chmod(0o600)
            except OSError:pass
            return path
        except OSError:continue
    return None


def show_error(details,path):
    location=f'Error report: {path}' if path else 'The error report could not be written.'
    try:
        import tkinter as tk
        from tkinter.scrolledtext import ScrolledText
        root=tk.Tk();root.title('JH Card Collection — startup error');root.geometry('820x500')
        tk.Label(root,text='The collection could not continue. Copy these details if you need help.',wraplength=780,padx=15,pady=12).pack(anchor='w')
        box=ScrolledText(root,wrap='word',font=('monospace',10),height=18)
        box.pack(fill='both',expand=True,padx=15);box.insert('1.0',details);box.configure(state='disabled')
        tk.Label(root,text=location,wraplength=780,padx=15,pady=8).pack(anchor='w')
        row=tk.Frame(root);row.pack(fill='x',padx=15,pady=12)
        def copy():root.clipboard_clear();root.clipboard_append(details);root.update()
        tk.Button(row,text='Copy error details',command=copy).pack(side='left')
        tk.Button(row,text='Close',command=root.destroy).pack(side='right')
        root.mainloop();return
    except Exception:pass
    summary='JH Card Collection could not start.\n'+location+'\n\n'+details[-1800:]
    for command in (['zenity','--error','--title=JH Card Collection','--text='+summary],
                    ['kdialog','--detailederror','JH Card Collection could not start.',summary]):
        if shutil.which(command[0]):
            try:subprocess.run(command,check=False);return
            except OSError:pass
    print(location,file=sys.stderr)


def main(argv=None,loader=None,reporter=None,log_folder=None):
    parser=argparse.ArgumentParser(description='Start JH Card Collection')
    parser.add_argument('--assets',help='Folder containing the card PNG images')
    args=parser.parse_args(argv)
    app=None
    native_diagnostics.begin(log_folder if log_folder is not None else error_folder())
    try:
        native_diagnostics.mark('Importing game modules')
        if sys.version_info<(3,10):raise RuntimeError('Python 3.10 or newer is required.')
        if loader is None:
            from card_games import App
            loader=App
        native_diagnostics.mark('Constructing application')
        app=loader(args.assets)
        native_diagnostics.mark('Entering event loop')
        app.run()
        native_diagnostics.mark('Clean exit')
        return 0
    except Exception as error:
        native_diagnostics.mark('Python exception: '+type(error).__name__+': '+str(error))
        details=(f'JH Card Collection error — {datetime.now().isoformat(timespec="seconds")}\n'
                 f'Python: {sys.version.split()[0]}\nInterpreter: {sys.executable}\n'
                 f'System: {platform.system()} {platform.release()}\n'
                 f'Game: {getattr(app,"game",None) or "opening the collection"}\n\n'+traceback.format_exc())
        if isinstance(error,ModuleNotFoundError):
            if error.name=='pygame':details+='\nPygame is missing from this Python environment. Follow the Pygame setup in README.md.\n'
            else:details+='\nExtract the complete ZIP into a new folder. Keep every Python file together.\n'
        path=write_error(details,log_folder)
        print(details,file=sys.stderr)
        pg=sys.modules.get('pygame')
        if pg is not None:
            try:pg.quit()
            except Exception:pass
        (reporter or show_error)(details,path)
        return 1
    finally:native_diagnostics.end()


if __name__=='__main__':raise SystemExit(main())
