"""Reopen every game, continue legal play, and protect saves from failed writes."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import json
import random
import tempfile
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from card_games import App,Card,RULES,eleven_moves
from game_saves import snapshot,CardData,GameSaves,InvalidSave


class SavedGames(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=Path(self.temp.name)/'settings.json'
        self.a=App(settings_path=self.path);self.a.effects.enabled=False
    def tearDown(self):self.a.pg.quit();self.temp.cleanup()
    def other(self):
        a=App(settings_path=self.path);a.effects.enabled=False;return a
    def checkpoint(self):self.assertTrue(self.a.saves.checkpoint(force=True),self.a.saves.notice)
    def advance(self,a):
        if a.collection:
            m=a.collection.model
            for _ in range(8):
                if m.phase=='match_end':break
                options=m.actions(m.turn);self.assertTrue(options,a.game);self.assertTrue(m.apply(m.choose(options)))
            a.collection.cache=None
        elif a.extra:
            m=a.extra.model
            if a.extra.is_trick:
                if m.phase=='pass':m.selected=[0,1,2];self.assertTrue(m.pass_cards())
                while m.phase=='bid':m.bid(m.estimate_bid(m.turn))
                for _ in range(6):
                    if m.phase=='trick_end':m.collect()
                    else:self.assertTrue(m.play(m.choose_card(m.turn)))
            else:
                if a.game!='FreeCell':m.draw()
                hint=m.hint()
                if hint:self.assertTrue(m.move(*hint))
        elif a.game=='Eleven Out':
            moves=eleven_moves(a.board)
            if moves:a.selected=list(moves[0]);a.remove()
        elif a.game=='Pyramid 13':a.draw_stock();a.draw_stock()
        elif a.game=='Poker Squares':
            for i in (0,6,12):a.select(i)
        elif a.game=='Memory':a.select(0)
        elif a.game=='Blackjack':a.stand()
        else:a.guess(True);a.guess(False)
    def test_all_28_games_round_trip_and_continue_legal_actions(self):
        for n,name in enumerate(RULES):
            with self.subTest(game=name):
                random.seed(n+91);a=self.a;a.start(name);self.advance(a);self.checkpoint()
                expected=snapshot(a);b=self.other()
                self.assertIsNone(b.game);self.assertIn(name,b.saves.games)
                self.assertTrue(b.saves.resume(name),b.saves.notice)
                self.assertEqual(snapshot(b),expected)
                b.draw()
                if b.collection:
                    m=b.collection.model
                    if m.phase!='match_end':self.assertTrue(m.apply(m.choose(m.actions(m.turn))))
                elif b.extra:
                    m=b.extra.model
                    if b.extra.is_trick:
                        if m.phase=='trick_end':m.collect()
                        elif m.phase=='play':self.assertTrue(m.play(m.choose_card(m.turn)))
                    else:
                        hint=m.hint()
                        if hint:self.assertTrue(m.move(*hint))
                b.draw()
        self.assertEqual(len(self.a.saves.games),28)
    def test_menu_continue_button_and_saved_game_choice(self):
        a=self.a;a.start('Poker Squares');a.select(3);self.checkpoint();expected=snapshot(a);a.open_menu();a.draw()
        rect,fn=next((rect,fn) for rect,fn in a.buttons if getattr(fn,'__self__',None) is a.saves)
        a.handle_event(a.pg.event.Event(a.pg.MOUSEBUTTONDOWN,button=1,pos=rect.center))
        self.assertEqual(snapshot(a),expected)
        a.start('Rummy');self.advance(a);self.checkpoint();rummy=snapshot(a);a.open_menu()
        a.choose_game('Poker Squares');self.assertEqual(snapshot(a),expected)
        a.open_menu();a.choose_game('Rummy');self.assertEqual(snapshot(a),rummy)
    def test_quit_saves_actual_last_move_and_reopens(self):
        a=self.a;a.start('Poker Squares');a.select(17)
        expected=snapshot(a);a.handle_event(a.pg.event.Event(a.pg.QUIT))
        b=self.other();self.assertTrue(b.saves.resume());self.assertEqual(snapshot(b),expected)
    def test_memory_remaining_timer_and_paused_settings(self):
        a=self.a;a.start('Memory')
        i,j=next((i,j) for i in range(24) for j in range(i+1,24) if a.board[i].rank!=a.board[j].rank)
        a.select(i);a.select(j);a.hide_at=11000
        with patch.object(a.pg.time,'get_ticks',return_value=10500):
            a.open_settings();self.checkpoint()
        with patch.object(a.pg.time,'get_ticks',return_value=80000):self.checkpoint()
        b=self.other()
        with patch.object(b.pg.time,'get_ticks',return_value=500):self.assertTrue(b.saves.resume('Memory'))
        self.assertEqual(b.revealed,[i,j]);self.assertEqual(b.hide_at,1000);self.assertFalse(b.settings_open)
    def test_solitaire_undo_and_duplicate_spider_identities(self):
        a=self.a;a.start('Spider (1 suit)');m=a.extra.model;m.draw();before=[col[:] for col in m.cols];self.assertEqual(len(m.history),1);self.checkpoint()
        b=self.other();self.assertTrue(b.saves.resume());bm=b.extra.model;self.assertEqual(bm.cols,before)
        cards=bm.stock+sum(bm.cols,[]);self.assertEqual(len({c.uid for c in cards}),104)
        self.assertGreater(Card(1,'spades').uid,max(c.uid for c in cards))
        bm.undo();self.assertEqual(len(bm.stock),50);self.assertEqual(len(bm.history),0)
    def test_match_scores_bags_bidding_and_trick_boundary(self):
        a=self.a;a.start('Spades');m=a.extra.model;m.scores=[230,190];m.bags=[8,4]
        while m.phase=='bid':m.bid(3)
        for _ in range(4):m.play(m.choose_card(m.turn))
        self.assertEqual(m.phase,'trick_end');self.checkpoint();expected=snapshot(a)
        b=self.other();self.assertTrue(b.saves.resume());self.assertEqual(snapshot(b),expected)
        b.extra.model.collect();self.assertEqual(b.extra.model.trick_number,1);self.assertEqual(b.extra.model.bags,[8,4])
    def test_bridge_tuple_keys_and_next_hand_factory(self):
        a=self.a;a.start('Bridge');m=a.collection.model
        while m.phase=='bid':m.apply(m.choose(m.actions(m.turn)))
        self.assertTrue(m.first_bid);self.checkpoint()
        b=self.other();self.assertTrue(b.saves.resume());bm=b.collection.model
        self.assertEqual(bm.first_bid,m.first_bid);self.assertTrue(all(isinstance(k,tuple) for k in bm.first_bid))
        while bm.phase not in ('hand_end','match_end'):self.assertTrue(bm.apply(bm.choose(bm.actions(bm.turn))))
        if bm.phase=='hand_end':
            total=bm.scores[:];self.assertTrue(bm.apply(bm.actions(0)[0]));self.assertEqual(bm.hand_number,2);self.assertEqual(bm.scores,total)
    def test_atomic_write_failure_keeps_last_good_checkpoint(self):
        a=self.a;a.start('Poker Squares');a.select(0);self.checkpoint();old=a.saves.path.read_bytes();a.select(1)
        with patch('game_saves.os.replace',side_effect=OSError('disk full')):
            self.assertFalse(a.saves.checkpoint(force=True))
        self.assertEqual(a.saves.path.read_bytes(),old);self.assertIn('Could not save',a.saves.notice)
        self.assertEqual(list(a.saves.path.parent.glob('*.tmp')),[])
        b=self.other();self.assertTrue(b.saves.resume());self.assertIsNotNone(b.board[0]);self.assertIsNone(b.board[1])
    def test_corrupt_primary_recovers_backup_and_bad_files_do_not_crash(self):
        a=self.a;a.start('Poker Squares');a.select(0);self.checkpoint();a.select(1);self.checkpoint()
        a.saves.path.write_text('truncated{')
        b=self.other();self.assertIn('Recovered',b.saves.notice);self.assertTrue(b.saves.resume());self.assertIsNotNone(b.board[0]);self.assertIsNone(b.board[1])
        a.saves.backup.write_text('broken');b=self.other();self.assertFalse(b.saves.games);self.assertIn('could not be read',b.saves.notice)
    def test_unknown_or_malformed_state_leaves_live_game_untouched(self):
        a=self.a;a.start('Rummy');good=snapshot(a);a.saves.games['Poker Squares']={'game':'Poker Squares','state':{'unexpected':'value'},'cards':{}}
        self.assertFalse(a.saves.resume('Poker Squares'));self.assertEqual(snapshot(a),good);self.assertEqual(a.saves.failed_game,'Poker Squares')
        codec=CardData(Card)
        with self.assertRaises(InvalidSave):codec.decode({'type':'execute','items':[]})
        with self.assertRaises(InvalidSave):CardData(Card,{'0':[99,'clubs']})
    def test_reopen_in_a_fresh_process_reserves_card_identities(self):
        create="""
import sys
from pathlib import Path
from card_games import App,reserve_card_ids
app=App(settings_path=Path(sys.argv[1]))
reserve_card_ids(999999)
app.start('Spider (1 suit)')
app.extra.model.draw()
assert app.saves.checkpoint(force=True)
app.pg.quit()
"""
        reopen="""
import sys
from pathlib import Path
from card_games import App,Card
app=App(settings_path=Path(sys.argv[1]))
assert app.game is None
assert app.saves.resume(),app.saves.notice
model=app.extra.model
cards=model.stock+sum(model.cols,[])
assert len(cards)==104 and len({c.uid for c in cards})==104
assert Card(1,'spades').uid>max(c.uid for c in cards)
model.undo()
assert len(model.stock)==50
model.draw()
assert len(model.stock)==40
app.pg.quit()
"""
        for script in (create,reopen):
            run=subprocess.run([sys.executable,'-c',script,str(self.path)],cwd=Path(__file__).parent,capture_output=True,text=True,timeout=20)
            self.assertEqual(run.returncode,0,run.stderr)

    def test_idle_poll_does_not_rewrite_file(self):
        a=self.a;a.start('Rummy');self.checkpoint();old=a.saves.path.stat().st_mtime_ns
        for _ in range(5):self.assertTrue(a.saves.checkpoint(force=True))
        self.assertEqual(a.saves.path.stat().st_mtime_ns,old)
    def test_restart_one_game_keeps_others_and_resume_selection(self):
        a=self.a;a.start('Rummy');rummy=snapshot(a);a.start('Eleven Out');eleven=snapshot(a)
        a.open_menu();a.choose_game('Rummy');self.assertEqual(snapshot(a),rummy)
        a.start('Rummy');self.assertNotEqual(snapshot(a)['cards'],rummy['cards'])
        a.open_menu();a.choose_game('Eleven Out');self.assertEqual(snapshot(a),eleven)

if __name__=='__main__':unittest.main()
