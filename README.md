# JH Card Collection — 28 games

A fully offline Python/Pygame collection using your original card artwork,
with drag-and-drop, card sounds and win celebrations.
This package contains the full updated collection; you do not need to merge
it with the previous version. Extract the entire ZIP before starting.

## Games included

| Game | Version and features |
| --- | --- |
| Klondike | Draw one, unlimited passes, hints, undo, one-card foundation assistance |
| FreeCell | Four free cells, standard sequence space limits, hints and undo |
| Spider | Beginner one-suit, 104 cards, hints and undo |
| Hearts | You against three computers, passing, shooting the moon, match scoring |
| Spades | You and a computer partner against two computers, bidding, nil and bags |
| Eleven Out | Pairs totaling 11 or J/Q/K trios, hints and undo |
| Pyramid 13 | Exposed pairs totaling 13, stock/waste and undo |
| Poker Squares | 25 cards, 5x5 grid, automatic scoring and undo |
| Blackjack | Practice against the dealer |
| Memory | 12 pairs with attempt counter |
| Higher or Lower | Guess the next card rank and build a streak |

The collection now includes **17 additional games**, with computer opponents:
Bridge, Rummy, Gin Rummy, Euchre, Cribbage, Oh Hell, Piquet, Scat (31), Whist,
President, Big Two, Durak, Ninety-Nine, Crazy Eights, Mau Mau, Go Fish and Old Maid.
Use **Previous / Next** on the game menu to browse all 28 games.

See **GAMES_GUIDE.md** for their complete controls, deck subsets, scoring,
explicit house variants and the list of deferred special-deck games. The same
instructions are available under each game's **Rules** button.

## Fullscreen and remembered window placement

Press **F11** at any time, including in Settings, to switch between fullscreen
and a resizable window. Or use **Settings → Window → Enter fullscreen / Use window**.
Your normal window width, height and position save automatically after moving
or resizing, and again when you close the game. Fullscreen preference is saved
too. Leaving fullscreen restores the normal window rectangle.

On launch, window bounds are fitted to the current primary desktop so a change
of screen resolution cannot leave the game inaccessible. **Reset window
placement** centers a default-sized window and exits fullscreen. The operating
system may override placement, notably on Wayland. Multi-monitor positions are
fitted back onto the primary desktop on launch. Game progress is saved automatically as described below.
Audio & Motion's Restore defaults keeps the current window preferences; use
the Window screen to reset placement explicitly.

## Setup on MX Linux / other Linux

Requires Python 3.10+ and Pygame 2. The program uses only Pygame and Python's
standard library. You can use a normal Python version already installed;
there is no need to compile Python.

Open a terminal in the extracted `card_collection` folder. If Pygame is already
installed for your Python, just run:

```bash
python3 start_game.py
```

If Pygame is missing, a virtual environment keeps installation separate from
your system Python:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python start_game.py
```

If creating the virtual environment reports that venv/ensurepip is missing,
install your distribution's matching Python venv package first. On a standard
Debian/MX installation this is normally `python3-venv`, available through the
package manager. Avoid overriding your system's externally-managed protection.

After setup you can use **Start_Linux.sh**. It chooses the local `.venv` if
present, otherwise `python3`. In Thunar, choose **Run in Terminal** when prompted.
If the file is not executable after extracting, open its Properties/Permissions
and allow it to run as a program. Or use:

```bash
bash Start_Linux.sh
```

## Segmentation-fault startup fix

The startup window-position implementation now uses ordinary display events
and SDL's documented window-position hint. It no longer creates temporary
borrowed `pygame._sdl2` Window objects. A regression check reproduces the old
crash under garbage collection and event polling, then checks the replacement
through repeated startup, event polling and fullscreen/window restoration.
Window size, position and fullscreen preferences are still remembered.

The AVX2 warning printed by some Pygame builds concerns optional blitting
optimizations. It does not by itself identify the cause of a segmentation
fault, and recompiling for AVX2 is not needed for this application fix.

For a native crash, Python's regular exception dialog cannot run. The launcher
now enables Python's fault handler before importing game modules and records
startup stages in `native_startup.log`, alongside the settings files. It keeps
the previous run as `native_startup.previous.log`. On Linux this is normally
`~/.config/jh_card_collection/`. Send the native log if a segmentation fault
continues; `last_error.txt` remains the report for regular Python exceptions.
No game saves or preferences are reset by this update.

## If the game disappears or says Permission denied

This update fixes the executable permissions on the Linux launchers. Extract
**the complete updated ZIP into a new folder** and keep all Python files,
`cards` and `sounds` together. Start with **start.sh** or **Start_Linux.sh**;
opening `card_games.py` directly uses the same error-reporting launcher now.

If your archive program or drive still removes execution permissions, open a
terminal in the extracted `card_collection` folder and run:

```bash
bash start.sh
```

Bash reads the launcher without needing its executable bit. You can also use
Properties → Permissions → Allow this file to run as a program in Thunar.

If Python reports an error, the launcher shows an error window when a supported
dialog system is available, and writes the details to
`~/.config/jh_card_collection/last_error.txt` on Linux (or the XDG_CONFIG_HOME
location). On Windows it uses `%APPDATA%\jh_card_collection\last_error.txt`.
Copy the error details or send that file for diagnosis. If the configuration
folder is not writable, it tries the system temporary folder instead. Your
saved games and settings are not deleted by this error-reporting update.
The launcher does not install packages automatically.

## Windows

Install Python 3.10 or later from python.org. In the extracted folder:

```bat
py -m pip install -r requirements.txt
py start_game.py
```

After installing Pygame, double-click **Start_Windows.bat**. If you use a local
`.venv`, the launcher will use its Python instead.

The Linux launcher was checked in this environment; the Windows launcher is
provided for Windows but was not executed here. Neither launcher installs
packages automatically.

## Basic controls

- Click a game in the two-column menu.
- **Rules** opens the instructions; click it again to return to your game.
- **Settings** near the top right (or S) opens Audio & Motion, Appearance, Cards and Window screens.
- **Menu** or Escape returns to the game list.
- **New deal** restarts a solitaire/practice game. **New match** resets Hearts
  or Spades, or any of the new games. N does the same from the keyboard.
- Resize the window to fit your display; the board scales without changing
  its proportions. Larger windows make the cards easier to see.
- Drag cards while holding the left mouse button; release over a legal destination.
- Click-to-move remains available. Right-click or Escape cancels a drag.
- **Sound: On/Off** (near the top right) mutes/unmutes card sounds immediately.
  The sound preference is remembered for future launches.
- **FX: On/Off** toggles animated dealing, snapping, flips, landing pulses and animated confetti.
  Dragging still works when effects are off; cards then land immediately.

Selecting a game from the menu resumes its saved progress if available; otherwise
it starts a new deal/match. **New deal / New match** (or N) deliberately restarts
that game. **Next hand** preserves match scores. A Rules page pauses computer
players. Audio, appearance and window preferences remain separate from game saves.

## Automatic saving and continuing a game

All 28 games keep their own automatic checkpoint. Close the window normally,
then reopen and click **Continue: game name** at the top of the main menu.
You can also click any game labeled **Resume saved game**. The game remains
paused on the menu until you choose to continue, so computer opponents do not
play cards while you are away.

Saved progress includes the exact cards and stock order, concealed cards,
current turn, bids, trump, trick or meld state, match scores, lives and bags,
card selections, table/scroll position and available undo history. Memory's
remaining mismatch delay resumes from its saved duration. Card flights and
confetti finish at the saved table state instead of replaying on launch.

Checkpoints save after mouse/keyboard actions, on returning to the menu, and
on exit. A change check every quarter second also captures computer turns and
automatic Memory updates. Idle frames do not rewrite unchanged saves.
Switching games keeps each game's separate progress. **New deal / New match**
replaces only the current game's checkpoint; other saved games remain.

On MX Linux the files are normally in
`~/.config/jh_card_collection/saved_games.json` and
`~/.config/jh_card_collection/saved_games.backup.json` (or under XDG_CONFIG_HOME).
On Windows they are in `%APPDATA%\jh_card_collection`. These are separate from
the extracted program folder, so extracting an updated ZIP preserves saves.
Copy both files to the same configuration folder on another PC to transfer
progress. Keep only one collection window running when using the same save files.

Saves use versioned JSON, an atomic file replacement and a previous-checkpoint
backup. An unreadable primary file falls back to the backup when possible.
An invalid individual game stays on the menu and shows **Start new**; it does
not silently replace your live game. If saving fails, an on-screen message
explains the problem. Ensure the configuration folder is writable. An abrupt
power loss can lose the latest action since the last completed checkpoint.
Older collection versions cannot resume this newly introduced save format.

## Klondike

Seven tableau columns begin with increasing card counts and only the top
card face up. The rest form the stock. Click the stock to draw one card to
the waste. After exhausting the stock, click its empty space to recycle the
waste. This version allows unlimited passes.

Build tableau sequences down in alternating colors, such as a red 9 on a
black 10. Only a King or a valid sequence starting with a King may enter an
empty column. Move Aces to the foundation spaces, then build up to King in
the same suit. Win by placing all 52 cards on foundations.

To move: hold the left mouse button on a face-up card or the beginning of a
valid face-up sequence. Slide it across the table and release over a destination
column or foundation. The whole sequence follows the pointer. Legal targets
glow green; illegal targets glow red. A legal drop snaps into alignment with a
short slide. Invalid drops slide back without changing the deal. A small snap
margin helps with drops near the edge of a destination.

Alternatively, click a source, then a destination. Click any card in a different
destination column to place onto that column's top. A newly uncovered hidden
card flips automatically. You can move the top foundation card back to the
tableau when legal.

Click the selected card again, **Clear**, or the right mouse button to cancel
selection. **Hint** selects a legal source and highlights its destination.
**Auto to ace** moves one eligible card to a foundation, including ranks above
Ace when legal. It is assistance, not an automatic solver. **Undo** reverses
a move, automatic flip, stock draw, or recycling action.

## FreeCell

All 52 cards are dealt face up into eight columns. Four free cells each hold
one card. Build columns down in alternating colors and foundations up by suit
from Ace to King. Any card or valid sequence can occupy an empty column.

Drag a card or valid sequence onto its destination, or click source then
destination. Use an empty free cell
to hold a single card temporarily. Moving a multi-card sequence requires enough
available temporary space:

`maximum sequence = (empty free cells + 1) × 2^(other empty tableau columns)`

The destination is excluded from the empty-column count. The program enforces
this limit. Foundation cards can move back to the tableau. Hint, Clear, Undo
and Auto to ace work as in Klondike.

## Spider — one suit

This beginner variant uses eight copies of the 13 spade ranks: 104 cards.
Ten columns begin with 54 cards in total; the remaining 50 are five stock rows.

Build columns down by rank. Drag the beginning of a valid face-up descending
sequence onto its destination, or use click-to-move. Any card/valid sequence may occupy an empty
column. A complete face-up King-to-Ace run is removed automatically. Remove
eight runs to win. Exposed face-down cards flip automatically.

**Deal row** adds one face-up card to every column. Every column must already
contain a card. **Undo** also reverses row deals and automatic run removals.
**Hint** suggests a legal column move.

Solitaire deals are shuffled randomly, not selected for guaranteed solvability.
Hints suggest legal moves, not necessarily the best move. The program does not
automatically declare a loss when blocked; use Undo, the stock when available,
or New deal. Long columns keep their selected stack spacing and can be scrolled with the mouse wheel or scrollbar.

## Hearts

You sit at the bottom, against West, North and East. All four play individually.
Each heart is 1 penalty point and the Queen of Spades is 13. Aces are high.
Lowest total score wins once someone reaches 100. If lowest is tied at that
point, another hand is played.

Before a hand, select three cards and click **Pass**. Pass directions cycle
left (West), right (East), across (North), then no passing. All passes happen
simultaneously. Whoever holds the Two of Clubs after passing leads it.

Follow the led suit whenever possible. Otherwise discard another suit. The
highest card of the led suit wins; there is no trump suit. Hearts cannot be
led before a heart has been discarded on another suit, unless the leader has
only hearts left. On the first trick you cannot discard hearts or the Queen
of Spades unless your hand contains only penalty cards. The Queen does not
by itself break hearts.

Legal cards in your hand are outlined in gold. Drag one into the center of
the table to play it, or click it. An illegal/off-table drop returns the card. The
computer players move in turn. After four cards are on the table, click
**Collect trick** to see the next turn. This pause lets you inspect the cards.
Opponent labels show tricks taken and this hand's penalty points.

If one player takes all 26 penalty points, they shoot the moon: they receive
zero for that hand and each opponent receives 26. This version does not offer
the alternate subtract-26 choice. At the hand results, **Next hand** preserves
scores and continues the match. **New match** resets the scores.

## Spades

You and North form a partnership against West and East. Each player receives
13 cards, with Aces high. Spades are always trump. The dealer rotates between
hands; the player to the dealer's left bids and leads first.

When your bidding turn arrives, use **−** and **+** to choose 0–13, then click
**Confirm bid**. Zero means nil: you promise to take no tricks. Computer bids
are shown as they are made. There is no blind nil, card passing or joker use.

Follow the led suit when possible. Otherwise play any card, including a spade.
If a trick contains spades, the highest spade wins. Otherwise the highest card
of the led suit wins. Spades cannot be led until a spade has been played on
another suit, unless the leader holds only spades. Spades may be played on
the first trick when a player is void in the led suit.

Your team must take at least its combined non-nil bid. Success earns 10 points
per bid trick, plus 1 point and 1 bag for every extra trick. Missing the bid
costs 10 points per bid trick. Bags accumulate; every 10 costs 100 points,
with the remainder carried to later hands.

Each nil independently earns +100 if successful or −100 if its bidder takes
any tricks. Tricks taken by a failed-nil player do not help the partner make
the contract; they instead count as bags, worth 1 point each in this variant.
The hand summary shows contract tricks, nil score, new bags and penalties.

The match ends after a hand when a team reaches 500 or falls to −500; the
higher score wins. A tied finish continues another hand. Drag a legal card into the center to play, or click it. Cards played by the
computer also slide from their hand positions. Click **Collect trick**
and **Next hand** as in Hearts. **New match** resets everything.

The opponents in Hearts and Spades use simple strategies, not expert play.
They choose from their own cards and public trick/bid information; they do
not inspect another player's hidden hand. Computer players currently have
one difficulty level. There is no multiplayer/network mode.

## Eleven Out

This is the nine-card Elevens solitaire variant. Select two number cards
totaling 11 (Ace=1), or a Jack, Queen and King of any suits, then click
**Remove**. Spaces refill from stock. Clear all 52 cards to win. If no legal
combination remains, the deal ends. Hint selects a combination. Undo reverses
a removal and restores the exact stock order. You can also drag one number
card onto another to remove a pair totaling eleven. Use selection plus Remove
for the three-card J/Q/K combination.

## Pyramid 13

Remove uncovered pairs totaling 13 from the seven-row pyramid. King=13 and
is removed alone, Queen=12, Jack=11, Ace=1. A card is uncovered when both cards
immediately below it have gone. Pair two uncovered pyramid cards or one with
the top waste card. Draw stock flips one card. One pass, no redeals. Clear the
pyramid to win; waste and stock need not be empty. Undo reverses draws/removals.
You can also drag one exposed card onto another (or the top waste) to remove
a pair totaling thirteen. Select a King and click Remove to remove it alone.

## Poker Squares

Drag the shown next card into an empty square in a 5x5 grid, or click an
empty square to place it there. Occupied squares reject a drop. Cards cannot be
swapped, but Undo reverses placement. After 25 cards, five rows and five
columns form ten poker hands. Diagonals do not score. Completed lines score
immediately; incomplete lines show zero.

American scoring: royal flush 100, straight flush 75, four of a kind 50,
full house 25, flush 20, straight 15, three of a kind 10, two pairs 5,
one pair 2, high card 0. Aces can be low in A2345 or high in TJQKA. Only the
highest category per hand scores.

## Blackjack

Hit draws a card; Stand lets the dealer play. Dealer stands on all 17s,
including soft 17. Aces are 1 or 11; face cards are 10. Two-card blackjack
beats a 21 made with more cards. Equal totals push. Each deal uses a fresh
deck. Practice only: no betting, splitting, doubling or insurance.

## Memory

Find 12 pairs among 24 cards (Ace through Queen in clubs/spades). Equal ranks
match. Mismatches turn back after one second; pairs remain visible. Each
attempt at selecting two cards adds to the attempt count.

## Higher or Lower

Guess the next rank. Ace is low and King high. Equal ranks push and preserve
your streak. Wrong guesses reset it. Correct guesses add to your score.
Play until all 52 cards have appeared. Best streak applies to this deal.

## Artwork / copying to another PC

Keep the `cards` directory beside the Python files. Artwork is found relative
to the program, so you can launch from another terminal directory. Copy the
entire extracted folder to another PC and install Python/Pygame there.

For a different image location:

```bash
python3 start_game.py --assets "/path/to/cards"
```

Keep filenames like `ace_of_spades.png` and `cardback1.png`. Missing/unreadable
images use built-in text-card fallbacks. Restart after changing art: images
are cached while the program is running. The supplied artwork is unchanged.

## Files and extending the program

- `start_game.py`: guarded launcher, visible errors and persistent error report.
- `test_startup.py`: direct entry, missing modules, errors and Linux launcher permissions.
- `native_diagnostics.py`: startup stages and fatal-signal trace capture.
- `test_native_window.py`: isolated-process native-window regression and crash-log verification.
- `card_games.py`: entry point, Card/Deck/Hand, original six games, menu and art cache.
- `solitaire.py`: UI-independent Klondike, FreeCell and Spider rules.
- `trick_games.py`: Hearts and Spades rules, scoring and computer strategy.
- `extra_games.py`: new-game rules screens, layouts, mouse controls and computer timing.
- `card_effects.py`: card flights, flipping, shadows, target glow, snap/return animation and drag input.
- `game_feedback.py`: optional sound playback, volume control and win celebrations.
- `game_saves.py`: versioned per-game JSON checkpoints, validation, backup and resume.
- `test_game_saves.py`: all-game reopening, continued play, timers, undo and failed-write checks.
- `settings_menu.py`: saved preferences, settings tabs, Audio & Motion sliders and defaults.
- `card_layout.py`: card-size/spacing controls, shared geometry and vertical scrolling.
- `test_card_layout.py`: extreme-size layout, scroll, hit-area and drag/drop regression checks.
- `appearance.py`: themes, font loading, table rendering, color editor and Appearance controls.
- `test_appearance.py`: visual preference, import, theme and large-font regression checks.
- `test_settings.py`: slider input, saving, validation, pause and timing checks.
- `sounds/deal.wav` / `sounds/move.wav`: bundled card effects; no downloads needed at runtime.
- `test_feedback.py`: audio-control, missing-device and win-detection regression checks.
- `test_motion.py`: headless drag, drop, cancel, scaling and animation checks (requires Pygame).
- `test_rules.py`: deterministic rule checks and complete simulated hands.
- `requirements.txt`: Pygame dependency.
- `Start_Linux.sh` / `Start_Windows.bat`: optional launchers.
- `cards/`: your supplied PNG images.

Card ranks are conventional: Ace=1, Jack=11, Queen=12, King=13. This differs
from the old uploaded prototype's internal face index. Importing the modules
does not start a game or open a window.

To run the included automated rule checks from this folder:

```bash
python3 -m unittest -v test_rules
```

The rule checks do not need Pygame. Rendering was also checked separately
with Pygame using the original eleven screens, rules pages and trick-hand results.
The 28-game update adds automated checks for all new screens and complete matches.

Rule references for the implemented variants:
- https://www.pagat.com/reverse/hearts.html
- https://www.trickstercards.com/help/spades/

House rules vary; the exact variants implemented here are described above
and in each game's Rules screen.

## Visual effects update

Animated dealing and card motion are enabled by default. Cards have drop
shadows, lifted stacks have a gold outline, and accepted landings produce a
brief glow. Exposed cards and Memory cards flip. Removed pairs and collected
tricks slide away. Klondike, FreeCell, Spider, Poker Squares, Hearts, Spades,
Eleven Out and Pyramid support the drag actions described above. Memory,
Blackjack and Higher or Lower keep their usual click actions, with animated
card changes.

During a short card animation, further card moves wait until it lands so that
you cannot accidentally select a card that has not reached its visible spot.
The Menu, Rules, New deal/match and FX buttons remain available. Dragging does
not advance computer turns. Opening Rules pauses play. Switching games or
starting a new deal clears an unfinished drag. Losing window focus cancels a
drag without changing the cards. Card-dealing and movement sounds are included in the sound update below.
The Settings update saves both the Sound and FX switches, volume and animation
speeds for the next launch.

Use the included motion checks if desired:

```bash
python3 -m unittest -v test_motion
```

## Sound and winning animation update

**Sound: On/Off** is a separate button near the top right. It stops currently
playing effects and cancels queued deal sounds immediately when switched off.
Turning visual FX off does not mute sound, and muting sound does not stop
card animations. The preference is remembered across launches.

The small built-in WAV files play for a new deal, card draws, card moves,
flips, lifted drags and rejected drops. A deal uses a short sequence of soft
taps instead of playing dozens of overlapping sounds. Effects are limited to
two channels with a short repeat limit. There is no background music or win
fanfare. The audio assets were generated with the Sound plugin, trimmed and
faded for responsive playback. No additional Python package is required.

Wins show a briefly bouncing congratulations banner and colorful falling
confetti. It runs once per win, ends automatically, and does not prevent the
New deal/New match or Undo controls from working. With FX off, only the brief
static banner remains. Opening Rules pauses the celebration; a new deal or
return to the menu clears it.

A cleared solitaire deal, completed Memory game and Blackjack win trigger the
celebration. Hearts and Spades celebrate only when you (or your partnership)
win the whole match, not a single hand or an opponent's win. Poker Squares and
Higher or Lower use a clearly labeled completion banner when the grid/deck is
finished. A blocked or lost deal does not display a win banner.

If an audio device is unavailable or sound files are missing, the card games
still run; the button reports **Sound: N/A** when no effect can be loaded.
Keep the entire `sounds` folder with the Python files when moving to another
computer. The mute preference is stored in the user configuration directory:
`~/.config/jh_card_collection/settings.json` on Linux by default (or the
XDG_CONFIG_HOME location), and the APPDATA folder on Windows. A read-only
configuration location does not prevent play; the preference then applies
only to the current session.

Run all rule, movement, sound-control and celebration checks with:

```bash
python3 -m unittest -v test_rules test_motion test_feedback test_settings test_appearance test_card_layout test_collection test_window test_game_saves test_startup test_native_window
```

## Settings menu — volume and card speeds

Click **Settings** near the top right of either the game menu or a running game,
or press **S**. Use **Done**, Escape or S to return to the same game. Your deal,
hand and match scores are preserved. Computer turns, Memory's mismatch timer
and the win celebration pause while this screen is open. Opening it during a
card animation settles that animation; returning does not deal new cards.

Three sliders work with a click on the track or a click-and-drag of the knob:

| Setting | Range | Default | What it changes |
| --- | --- | --- | --- |
| Volume | 0–100% | 60% | Card sound level, including sounds already playing |
| Dealing speed | 0.25x–3.00x | 1.00x | Dealt/drawn card flights, initial deal spacing and deal-sound spacing |
| Movement speed | 0.25x–3.00x | 1.00x | Played cards, snaps, returns, flips and collection animations |

Higher values mean faster animation. These do not change the rules, computer
bidding/strategy, computer thinking delay, or how quickly cards follow your
mouse. With visual FX off, cards land instantly regardless of speed settings;
the chosen speeds remain ready for when FX is switched on again.

The live card preview demonstrates the current dealing and movement timings
without touching your game. It continues showing timing even if game FX are
off. **Test sound** plays one effect at the selected volume; it respects mute.
Volume 0% is silent without changing the Sound switch. Raising volume later
restores the level unless Sound is off.

Sound and Visual FX switches are also available here. **Restore defaults**
returns to sound on, FX on, 60% volume, and both speeds at 1.00x. Changes apply
immediately. Sliders save on release; switches/defaults save immediately, and
Done saves again. If saving fails, a message explains that the changes still
work in the current session. Existing mute-only settings files are supported.

The same user settings file described above stores all preferences. The ZIP
does not overwrite your saved preferences. Game progress is stored separately in the saved-games files, not in settings.json.

## Appearance customization

Open **Settings → Appearance**. Choices apply immediately and save automatically.
Changing the appearance keeps the same cards, deal and scores. Use **Audio &
Motion** to return to volume/speed controls; **Done** returns to the game.

### Themes and individual colors

Five presets are included: Emerald, Midnight, Burgundy, Ocean and Ivory. Ivory
is a light theme; the others use dark tables. Click a preset to replace the six
palette colors, then customize any of them independently:

- Table color: the base background and image tint color.
- Text color: the interface foreground, including game labels and instructions.
- Panels: the menu header, settings panels and result/celebration panels.
- Buttons and Button text: independent button background and foreground colors.
- Accent: selected-card outlines, highlights and decorative details.

Click a color to open its editor. Drag the Red/Green/Blue sliders, or type six
hexadecimal digits. Use Backspace to edit and Enter or Apply to accept. Cancel
or Escape restores the color that was active when the editor opened. Card-face
artwork retains its original colors so suits and ranks remain recognizable.
Legal/illegal drop indicators remain green/red, supplemented by outlines and
text feedback. Confetti retains its multicolor appearance.

### Fonts and readability

Click the font name for a paged list of installed system fonts. Previous/Next
and the mouse wheel navigate it. Built-in uses Pygame's bundled font.
**Load font...** accepts your own TTF or OTF file. Text size can be changed from
18 to 32; headings and smaller labels scale relative to this setting. Long
labels fit within their controls to keep buttons usable, so branding and some
long strings may use a smaller size. Resizing the game window also scales the
entire board for readability.

A missing or unsupported custom font falls back to the built-in font. Fonts
and images loaded by path must remain at that location. If copying the game
to another PC, copy those custom files too and select them again if the paths
change. They are not embedded in this ZIP or your settings file.

### Table backgrounds and card appearance

Click the table-style button to cycle between Felt, Gradient, Plain and Image.
Felt adds a subtle texture; Gradient adds shading; Plain uses a solid color.
**Load image...** accepts a local PNG/JPG/BMP or another format supported by your
Pygame installation. Images fill the table while keeping their aspect ratio;
excess edges are cropped. The **Image tint** slider blends the table color over
the photo: more tint makes a busy or bright image easier to read. Tint affects
Image mode only. A missing image falls back to the table color.

If a native file picker is unavailable, drag a font or image file from your file
manager onto the game window. The program opens Appearance and imports it.
Native pickers require Python's optional Tkinter module; the rest of the
program and file-drop import use Pygame only. Native dialogs were not exercised
in the headless checks; font/image loading and file-drop handling were tested.

The card-back control selects between the two supplied designs. The Shadows
switch turns card shadows on or off. Card faces and game rules do not change. Use the Cards tab to adjust dimensions
and spacing. The preview shows a sample button, text, actual table background,
card backs and selected-card accent before returning to play.

### Recovering a readable theme

**Reset appearance** restores Emerald, the built-in font, size 26, Felt, the
ornate card back and card shadows. It keeps your volume, mute, speed and FX
settings. Its fixed-contrast styling stays readable even if you choose identical
text/background colors. Restore defaults on Audio & Motion resets game presentation settings,
including appearance and card layout, while retaining window preferences. Appearance preferences share the existing user settings
file and remain in effect after restarting.

The updated styling includes a textured table, inset table border, themed
navigation panel, rounded button outlines, hover feedback and optional card
shadows. All twenty-eight game screens use the same saved theme. No extra package is
required for normal theme/color/font selection or table textures.

## Card size and spacing

Open **Settings → Cards**. These controls have a live preview and save on
release, just like the other sliders:

| Slider | Range | What it changes |
| --- | --- | --- |
| Card size | 75–150% | Requested card width and height |
| Side spacing | 50–150% | Gaps between columns, grid cards and cards in a hand |
| Stack spacing | 65–200% | Visible vertical distance between overlapping cards/rows |

Defaults are 100% for each. Increase Card size to read ranks more easily.
Increase Stack spacing to expose more of each card in solitaire. Side spacing
can spread out a sparse board or reduce gaps when more space is needed. The
actual result depends on the game's available space: Spider's ten columns,
Pyramid's triangle and the trick-center cards cap enlargement to fit safely.
Hearts/Spades fan a full hand to the window width, allowing some overlap at
large sizes. Memory changes from six columns to eight at larger sizes so all
24 cards remain visible. Layout fitting takes priority over a requested gap
when both cannot fit on screen.

Long Klondike, FreeCell and Spider columns now retain their stack spacing
instead of being squeezed into tiny strips. Use the **mouse wheel** or drag
or click the slim **right-hand scrollbar** to see lower cards. Shorter columns
stop scrolling once their bottom card is visible. Empty columns remain drop
targets. Moves into a long destination reveal its bottom cards automatically.
You may also use the wheel while holding a card to reach a long stack.

Poker Squares also gets a vertical scrollbar when an enlarged grid is taller
than the available board area. The next card and sidebar stay in place, and
all five grid rows remain reachable. Row scores scroll with the grid; column
scores stay below it. Cards, empty spaces, hit areas and drop targets use the
same updated geometry at every size.

**Reset card layout** restores these three sliders without changing your colors,
fonts, sounds or animation speeds. Appearance reset does not reset card sizing.
Restore defaults on Audio & Motion resets audio, motion, appearance and card layout; window preferences are retained. Changing a layout
never redeals or changes game scores. Maximize the window if you want the entire
board and text to be larger on your display.
