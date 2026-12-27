# New ordinary-deck games

These are offline practice versions with simple computer opponents. Bridge,
Euchre and Whist partner you with North. All deal/move sounds, volume, motion
speeds, themes, fonts, fullscreen and hand-size controls apply here too.
Selecting a saved game resumes its session. New match deliberately restarts
that game; Next hand retains scores. Each game automatically saves progress
when you leave or close. Reopen and use Continue, or select a saved game.
See README.md for save locations, backup behavior and transfer instructions.

## Controls

- Click a card to select or deselect it. Select every card in a meld/group, then
  choose an action above. Clear selection restores draw, pass and bidding choices.
- Drag a selected legal card/group into the center. A single matching action
  executes immediately. If there are several (such as choosing a wild-card suit
  or knocking instead of discarding), choose the action above after the drop.
- Bids, suit choices, rank requests and hidden-card draws use buttons. When there
  are many choices, use Previous/Next Actions. Clicking a card does not hide these
  controls in a phase that has no card actions.
- Collect trick lets you inspect a completed trick before continuing.
- Table pages show extra melds, books and Bridge dummy. They do not change play.
- When NS declares at Bridge, the hand at the bottom changes to the partnership
  hand whose turn it is. The other visible hand is on a Table page.
- Computer hands stay hidden unless the rules expose them. Computers choose from
  their own cards and public information. They are not expert partners/opponents.
- Rules and Settings pause computer turns. F11 does not redeal.

## Deck selection

| Deck | New games |
| --- | --- |
| Standard 52 | Bridge, Rummy, Gin Rummy, Cribbage, Oh Hell, Scat (31), Whist, President, Big Two, Ninety-Nine, Crazy Eights, Go Fish |
| 24 (9 through Ace) | Euchre |
| 32 (7 through Ace) | Piquet, Mau Mau |
| 36 (6 through Ace) | Durak |
| 51 (remove Queen of Clubs) | Old Maid |

The existing one-suit Spider game retains its pre-existing 104-card setup.
None of the new games requires a proprietary deck, duplicate ranks or jokers.

## Bridge

Four-board duplicate-score practice with three computer players; you and North are partners. A 52-card deck deals 13 each. Aces are high.

Bid a level and strain, pass, double an opposing contract, or redouble. Each new bid must outrank the last. Three passes after a bid end the auction; four initial passes pass out.

The first player of the winning partnership to bid the final strain declares. The opposite hand is dummy, exposed after the opening lead. You control both NS hands when your side declares.

Follow suit if possible. Highest trump wins; otherwise highest led-suit card wins. Contract target is six plus the bid level.

Automatic duplicate scoring includes vulnerability, game/slam bonuses, doubles, overtricks and undertricks. Four boards use none / NS / EW / both vulnerable. Highest signed NS/EW total wins.

Computer bidding uses simple natural point-count decisions, without a partnership convention system. This is offline practice, with no claim of expert bidding.

## Rummy

Two players, 10 cards each, standard 52-card deck. Draw stock or take the top discard, optionally meld or lay off, then discard. No jokers.

A meld is three or four equal ranks, or three or more consecutive cards of one suit. Aces are low only. Select all meld cards, then Lay meld.

Lay off a single card onto any displayed meld, including an opponent’s. You cannot immediately discard the card just taken from the discard pile.

Empty your hand, by melding, laying off or discarding, to score the opponent’s remaining cards: Ace 1, faces 10, others face value. First to 100 wins. Exhausting stock draws the hand.

## Gin Rummy

Two players, 10 cards each. Aces low; sets of three/four equal ranks and suited runs of at least three form melds. Cards stay concealed until a knock.

The nondealer may take the opening upcard or pass; dealer gets the next offer. After two passes, nondealer draws stock. Then draw stock or discard and discard one card each turn.

The just-picked discard cannot be discarded immediately. Knock is offered only when your post-discard deadwood is 10 or less. Automatic meld selection minimizes deadwood.

Gin (zero deadwood) scores 25 plus defender deadwood; no layoffs allowed. Otherwise the defender may meld and lay off onto your melds. You score the deadwood difference.

If defender deadwood is no greater, defender undercuts for 25 plus the difference. Two stock cards remaining ends a drawn hand. First to 100 wins; no additional match cash bonuses.

## Euchre

Four players in partnerships, using 9, 10, J, Q, K, A of each suit (24 cards). Five cards each, four-card kitty. First team to 10 wins.

First bidding round may order the upcard suit as trump; dealer picks it up and discards. After four passes, choose another suit. Second-round dealer must call (stick the dealer).

A caller may go alone, sitting their partner out. Left of dealer leads, skipping the inactive player.

Right bower (trump Jack) is highest; same-color Jack is left bower, second highest and counts as trump. Then A, K, Q, 10, 9. Follow effective suit if possible.

Makers taking 3–4 tricks score 1; all five score 2, or 4 when alone. If makers take fewer than three, defenders score 2.

## Cribbage

Two players, six cards each. Select two for the dealer’s crib. A starter is cut; a Jack starter scores dealer two. Dealer alternates. First to 121 wins immediately.

Nondealer pegs first. Play cards without exceeding a running total of 31; Ace 1, faces 10. Go is available when no card fits. The last card scores one unless it made 31.

During pegging: 15 or 31 scores 2; consecutive pairs / triples / quads score 2 / 6 / 12. A consecutive run at the end of the sequence scores its length. Order within the run may vary.

Reset after 31 or when neither player can continue. Player after the last player leads the reset if able. Hand counting: nondealer, dealer, then dealer’s crib.

Count every 15 for 2, every pair for 2 and all longest runs with multiplicity. Hand flush scores 4, or 5 with starter; crib flush needs all five. A hand Jack matching starter suit scores 1.

Scoring and Go are automatic; no muggins. The progress scores replace a physical scoring board.

## Oh Hell

Four players, standard deck. Nineteen hands: 1 through 10 cards, then 9 down to 1. Next stock card sets trump. Aces high.

Each player bids predicted tricks. Dealer bids last and may not make all bids total the number of tricks (the hook rule).

Left of dealer leads. Follow suit if possible; highest trump, or highest led-suit card, wins and leads next.

This collection’s scoring: exactly your bid scores 10 plus that bid; otherwise zero. Highest score after nineteen hands wins; ties share the result.

## Piquet

Two players, 32 cards (7 through Ace), twelve cards each. Nondealer is elder. Elder exchanges 1–5 cards; younger exchanges 1 to the remaining talon count.

Declarations score automatically: point is the longest suit, ties by card total (Ace 11, faces 10). Winner scores suit length. Exact equality scores neither.

Best sequence wins by length, then high card. Winner scores all runs: three = 3, four = 4, five or more = length + 10. Best set: four beats three; ties use rank. Only 10 through Ace count; triples score 3, quads 14.

Initial no-face-card hand scores carte blanche 10. Reaching 30 in declarations before the other scores gives repique +60; otherwise reaching 30 in play before the other scores gives pique +30. They do not stack.

No trump, Ace high, follow suit. Each lead scores 1; a follower winning scores 1. Last trick adds 1. Majority of tricks adds 10, or taking all twelve adds 40.

Six deals, higher total wins; tied totals continue up to eight deals, then may draw. Scored and tied declaration cards can be inspected on Table pages after the first lead. Automatic declarations replace verbal challenges; no monetary rubicon settlement.

## Scat (31)

This is the linked 31-point draw/discard game, not German Skat. Three players, standard deck, three cards and three lives each.

Only cards of one suit combine: Ace 11, faces 10, others face value. Your best suit is your score. Draw stock or top discard, then discard one.

Knock instead of drawing to give each other active player one final turn. Lowest totals lose one life; a sole losing knocker loses two. Tied lowest players all lose one.

A completed 31 ends the round immediately: all other players lose one life. This variant has no extra life after zero and no three-of-a-kind bonus. Last player with a life wins.

## Whist

Four players in partnerships, standard deck, thirteen cards each. Dealer’s last card indicates trump and remains in their hand. Aces high.

Left of dealer leads. Follow suit if possible; otherwise any card. Highest trump wins; without trump, highest led-suit card wins. Trick winner leads next.

The partnership with more than six tricks scores one per trick over six. First team to seven points wins. No bidding or honors bonus.

## President

Four players, full ordinary deck. Rank order 3 low through Ace, then 2 high. No jokers, revolution or special-card powers.

Lead a single card or two, three or four of one rank. Other players beat it with the same number at a higher rank, or pass. Passing does not bar later re-entry.

When all other active players pass, the last player leads a new group. If they already emptied their hand, the next active player leads.

Finish first to become President, second Vice, third and last lower ranks. This practice session scores 3 / 2 / 1 / 0 over five deals.

Before later deals, last gives President two best cards, third gives Vice one best. President and Vice choose any equal-count returns after receiving. First deal starts with 3 of Clubs; later President leads.

## Big Two

Four players, thirteen cards each, full deck. Rank 3 low through Ace then 2; suits diamonds, clubs, hearts, spades from low to high. First play must include 3 of Diamonds.

Play singles, pairs, triples or five-card poker combinations. Beat the same card count, or pass; you may re-enter later. Three consecutive passes clear the table.

Five-card order: straight, flush, full house, four-of-a-kind with kicker, straight flush. Compare straight top rank/suit; flush ranks descending then suit; full house by triple; four-of-a-kind by quad.

This variant’s straights run 3–7 up to 10–Ace only: no 2s or wrapping. First empty hand wins this deal.

## Durak

Two-player non-transfer Durak. Use 6 through Ace of each suit (36 cards); six each. Bottom stock card indicates trump. Lowest trump holder attacks first.

Defend with a higher card of the same suit or a trump over a nontrump. Otherwise take the table. Select a card, then Attack or Defend.

Extra attacks must match a rank already on the table. Maximum attacks is six or defender’s starting hand size, whichever is less. After Take, attacker may add matching cards before Finish attack.

Successful defense discards the table and reverses roles. Taking keeps the same attacker. Refill attacker first, then defender, to six while stock lasts. No transfers.

Once stock is empty, the first empty hand is safe; the remaining player is the Durak. Simultaneously empty hands draw.

## Ninety-Nine

This is the linked counting game, not the European trick-taking game. Three players, three cards and three lives each. Keep the count at or below 99.

Play one card then draw one: ordinary cards add face value; J/Q add 10. Ace adds 1 or 11, chosen with the action button.

4 reverses direction without adding; 9 skips the next player without adding; 10 subtracts 10; King sets the total to 99. Subtraction can take the count below zero.

If no card can be played, lose one life and reset the deal/count. Zero lives eliminates you. Last remaining player wins.

## Crazy Eights

Two players, full ordinary deck, seven cards each. Match top discard rank or active suit. Any 8 is wild: select it, then choose the new suit.

Draw one at a time until you can play, or play a legal card already in hand. Recycle covered discards when stock runs out. Both blocked ends a drawn hand.

Empty hand scores opponent’s remaining cards: 8 = 50, faces = 10, Ace = 1, others face value. First to 200 wins. No extra attack-card rules.

## Mau Mau

Two players, 32 ordinary cards (7 through Ace), five cards each. Match rank or suit. Jack is wild and chooses a suit; no Jack may be played on a Jack.

7 makes the next player draw two; another 7 stacks the penalty. Taking the penalty ends the turn. 8 skips the opponent. Otherwise draw once if needed, then play or pass.

The game announces Mau automatically. First empty hand scores remaining opposing cards: Jack 20, Ace 11, other faces 10, others face value. Finishing on Jack doubles the score.

This collection’s match target is 150. No spoken-call penalties.

## Go Fish

Two players, full deck, seven cards each. Ask for a rank you hold. Opponent must give all cards of that rank; if received, ask again.

Otherwise Go Fish draws one. If it matches the requested rank, ask again; otherwise play passes. Books of all four cards of a rank are laid down automatically.

An empty hand refills up to seven cards while stock lasts. Most books when all thirteen are complete wins. Ties share the result.

## Old Maid

Four players, ordinary deck with Queen of Clubs removed (51 cards). All rank pairs are discarded automatically, regardless of suit.

Draw a numbered face-down card from the next active player clockwise. Any new pair is removed. Empty hands are safe and skipped.

The last player holding the unmatched Queen is the Old Maid and loses. Every other player wins. Numbered choices reveal no card identities.

## Deferred under the special-deck restriction

| Game | Deck needed |
| --- | --- |
| Pinochle | 48-card pack with duplicated ranks |
| Canasta | Two packs plus jokers |
| 500, the bidding/trick-taking game | Reduced pack including a joker |
| Tichu | Standard cards plus four special cards |
| Phase 10 | Proprietary numbered/wild/skip pack |
| Skip-Bo | Proprietary numbered and wild pack |
| Dutch Blitz | Proprietary colored numbered pack |
| Exploding Kittens | Proprietary action-card pack |
| Rat-a-Tat Cat | Proprietary numbered and action-card pack |

The 500 link in the request points to Rummy 500, while the caption describes
trick-taking 500. The latter is deferred here; Rummy 500 has not been substituted.
Scat (31) and counting Ninety-Nine follow the linked game families; they are not
German Skat or trick-taking Ninety-Nine. House variants above are explicit.

## Rule references

The implementation uses original rule code, with the user-supplied
[Official Game Rules collection](https://officialgamerules.org/) as a starting
point, supplemented by [Pagat](https://www.pagat.com/) for variant details.
Useful detailed references:

- [Bridge](https://www.pagat.com/auctionwhist/bridge.html)
- [Gin Rummy](https://www.pagat.com/rummy/ginrummy.html)
- [Piquet](https://www.pagat.com/notrump/piquet.html)
- [Big Two](https://www.pagat.com/climbing/bigtwo.html)
- [President](https://www.pagat.com/climbing/president.html)
- [Scat / 31](https://www.pagat.com/draw/scat.html)
- [American Cribbage Congress rulebook](https://www.cribbage.org/NewSite/rules/ruleBook_2025.pdf)

## Verification

Run `python3 -m unittest discover -v` in the extracted folder. Tests cover
known scoring hands, legal moves, complete simulated hands, conservation of
card identities, game screens at both size extremes, and fullscreen restoration.
Headless checks use SDL's dummy display/audio drivers. Linux desktop and Windows
window-manager placement should also be checked on the actual target computer.
