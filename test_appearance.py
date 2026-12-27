"""Appearance validation, input, font/image imports and game regression checks."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
from pathlib import Path
import tempfile
import unittest
from card_games import App,RULES
from settings_menu import Preferences
from appearance import THEMES,VISUAL_DEFAULTS


class AppearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.path=Path(cls.temp.name)/'prefs.json'
        cls.a=App(settings_path=cls.path)
    @classmethod
    def tearDownClass(cls):cls.a.pg.quit();cls.temp.cleanup()
    def setUp(self):
        a=self.a;a.settings.reset();a.appearance.apply();a.open_menu();a.settings_open=False
        a.settings_panel.tab='audio';v=a.settings_panel.appearance_menu
        v.picker=None;v.active=None;v.font_page=None
    def open(self):
        a=self.a;a.open_settings();a.settings_panel.tab='appearance';a.draw();return a.settings_panel.appearance_menu
    def click(self,pos):
        a=self.a;a.handle_event(a.pg.event.Event(a.pg.MOUSEBUTTONDOWN,button=1,pos=pos))
        a.handle_event(a.pg.event.Event(a.pg.MOUSEBUTTONUP,button=1,pos=pos))
    def test_01_theme_colors_persist(self):
        v=self.open()
        for name in THEMES:
            v.select_theme(name)
            loaded=Preferences(self.path)
            for key,value in THEMES[name].items():self.assertEqual(loaded[key],value)
    def test_02_invalid_preferences_are_rejected(self):
        p=Preferences(self.path)
        for key,value in [('foreground','evil'),('accent','#ff'),('background_style','bogus'),('card_back','../invalid'),('font_size',False)]:
            previous=p[key];p.set(key,value);self.assertEqual(p[key],previous)
        p.set('font_size',999);self.assertEqual(p['font_size'],32)
        p.set('font_size',1);self.assertEqual(p['font_size'],18)
    def test_03_color_picker_updates_and_cancel_restores(self):
        v=self.open();original=self.a.settings['foreground'];v.open_color('foreground');self.a.draw()
        self.click((400,300))
        self.assertEqual(self.a.settings['foreground'][1:3],'00')
        self.a.handle_event(self.a.pg.event.Event(self.a.pg.KEYDOWN,key=self.a.pg.K_ESCAPE))
        self.assertEqual(self.a.settings['foreground'],original);self.assertIsNone(v.picker)
    def test_04_hex_color_apply(self):
        v=self.open();v.open_color('accent');v.picker['hex']=''
        for ch in '12ABEF':self.a.handle_event(self.a.pg.event.Event(self.a.pg.KEYDOWN,key=ord(ch.lower()),unicode=ch))
        self.a.handle_event(self.a.pg.event.Event(self.a.pg.KEYDOWN,key=self.a.pg.K_RETURN))
        self.assertEqual(Preferences(self.path)['accent'],'#12ABEF')
    def test_05_custom_font_and_missing_font_fallback(self):
        v=self.open();font=self.a.pg.font.match_font('dejavusans')
        if font:
            v.load_file(font,'font');self.assertEqual(Path(self.a.settings['font_path']),Path(font).resolve())
            self.a.draw()
        self.a.settings.set('font_path','/missing-font.ttf');self.a.appearance.apply();self.a.draw()
        self.assertIn('unavailable',self.a.appearance.warning)
    def test_06_background_image_and_drop_import(self):
        a=self.a;file=Path(self.temp.name)/'table.png'
        image=a.pg.Surface((40,60));image.fill((50,90,130));a.pg.image.save(image,str(file))
        a.handle_event(a.pg.event.Event(a.pg.DROPFILE,file=str(file)))
        self.assertTrue(a.settings_open);self.assertEqual(a.settings_panel.tab,'appearance')
        self.assertEqual(a.settings['background_style'],'Image');self.assertEqual(Path(a.settings['background_image']),file)
        self.assertTrue(a.appearance.surface)
    def test_07_color_reset_preserves_audio_settings(self):
        v=self.open();self.a.settings.set('volume',.27);self.a.settings.set('move_speed',2.5)
        v.select_theme('Ivory');v.change('font_size',32);v.reset()
        for key,value in VISUAL_DEFAULTS.items():self.assertEqual(self.a.settings[key],value)
        self.assertEqual(self.a.settings['volume'],.27);self.assertEqual(self.a.settings['move_speed'],2.5)
    def test_08_font_picker_mouse_selection(self):
        v=self.open();v.font_page=True;self.a.draw();self.click((300,180))
        self.assertIsNone(v.font_page);self.assertEqual(self.a.settings['font_family'],'Built-in')
    def test_09_card_back_setting_applies_to_game(self):
        a=self.a;a.settings.set('card_back','cardback');a.start('Klondike');a.draw()
        self.assertTrue(any(s['hidden'] and s['key']=='cardback' for s in a.effects.scene))
    def test_10_all_games_and_themes_render_large_text(self):
        a=self.a
        for theme in THEMES:
            a.appearance.theme(theme)
            a.settings.set('font_size',32);a.settings.set('font_family','DejaVu Sans');a.appearance.apply()
            for name in RULES:
                a.start(name);a.draw();a.draw(now=a.effects.now+2200)
                self.assertTrue(all(0<=r.left and r.right<=1100 and r.bottom<=800 for r,_ in a.buttons))
            a.open_settings();a.settings_panel.tab='appearance';a.draw()
    def test_11_unreadable_palette_has_fixed_contrast_reset(self):
        v=self.open()
        for key in ('foreground','background','button','button_text','panel'):self.a.settings.set(key,'#000000')
        self.a.appearance.apply();self.a.draw();self.click((800,640))
        self.assertEqual(self.a.settings['foreground'],VISUAL_DEFAULTS['foreground'])
    def test_12_appearance_controls_do_not_change_deal(self):
        a=self.a;a.start('FreeCell');m=a.extra.model;before=[col[:] for col in m.cols]
        v=self.open();v.select_theme('Ocean');v.change('font_size',30);v.change('card_back','cardback')
        a.close_settings();a.draw();self.assertEqual(m.cols,before)


if __name__=='__main__':unittest.main()
