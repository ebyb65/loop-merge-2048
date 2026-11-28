# Drop 2048: Daily Challenge and streak

Owner: Lena (design). Builder: Arjun. Backlog: d-retention. Build after 1.2.0 is live, after d-save-run and d-next-preview (it reuses both).

## Why
Drop 2048 has one mode (endless Classic) and nothing that brings a player back tomorrow. Nora's teardowns found that the big games in this genre keep players with a free daily puzzle (Block Blast, docs/research/2026-11-25-block-blast.md) and a free daily reward that players praise (Drop The Number, docs/research/2026-11-28-drop-the-number.md). We have no coins, shop or purchases, so the reward is the goal itself: stars for today and a day streak.

This only adds a free, optional mode. It doesn't add ads, change the lives or refill timer, or change Classic in any way.

## What the player sees

### Home screen
- A new button under "▶ Play Game": **📅 Daily Challenge**. A small line under it shows today's stars and the streak, e.g. `☆☆☆ · 🔥 3 days` (or `Not played today` when stars = 0 and streak = 0).
- Tapping it opens the Daily panel (a modal card, same style as How to Play):
  - Title: `Daily Challenge · 28 Nov` (device-local date, short month).
  - Goal ladder, one line each: `★ Make a 512` / `★★ Make a 1024` / `★★★ Make a 2048`, with the stars already earned today filled in.
  - A 7-day strip (Mon–Sun style, oldest on the left): each day shows its best stars (0–3), today is outlined.
  - `🔥 Streak: 3 days · Best: 5`.
  - Buttons: **Play** (or **Continue** if a daily run is saved), **Close**.
  - One line of small text: `Same board for everyone today. Free to play and retry, no lives used.`

### In the daily run
- Same game screen as Classic, with two changes in the header area:
  - The Lives box and refill timer are replaced by a goal chip: `Daily · Goal 512` that moves to `Goal 1024` then `Goal 2048` as stars are earned, and shows `★★★ Done!` after the third.
  - Best shows today's best daily score (not the Classic best). The Classic best (`drop2048_hi`) is never changed by a daily run.
- When a goal tile is made: a 1.5 s toast at the top (the existing toast style, placed so it doesn't cover the dropper strip): `★ Daily goal done! Next: 1024`. No modal, no interruption: the player keeps dropping.
- The run starts from today's starting board (8 tiles, see Rules) instead of an empty board, so each day looks different at a glance.

### When the board fills in a daily run
Modal `Board full!` with the stars earned in this run and today's best:
- **📺 Watch Ad (Clear 2 Rows)**: same rewarded ad and same effect as Classic (optional, as always).
- **Try Again**: new attempt at today's challenge, free, no life used.
- **Done**: back to Home; today's stars are kept.

### Pause menu in a daily run
Resume / Try Again / Main Menu (the run is saved, see Rules 7). No "+1 Life" button in daily runs, because lives aren't used.

## Rules
1. **Day** = device-local calendar date when the run *started* (YYYYMMDD). A run started at 23:58 and finished after midnight counts for the day it started.
2. **Seed** = that date as an integer. Use a small seeded PRNG (mulberry32 or similar) with two streams: `board = prng(seed * 7919)` for the starting board, `values = prng(seed)` for the block values. Works offline, needs no server.
3. **Starting board**: 8 tiles in the bottom two rows (a tile in row 6 only if the cell below it is filled), values from {2, 4, 8, 16}, and no two equal tiles touching up/down/left/right, so nothing merges before the first drop. (Checked on 1000 seeds: 0 boards with a ready merge, no floating tiles.)
4. **Block values**: today's `rollNextValue()` rule unchanged (2–64, capped at max(16, biggest tile ÷ 2)), but pick with the seeded stream: `choices[Math.floor(values() * choices.length)]`. With the Next preview (d-next-preview) the queue rolls one value ahead, as in that spec.
5. **Stars**: ★ = a tile of 512 or more is on the board at any moment, ★★ = 1024, ★★★ = 2048. Stars for a day = the best of all that day's attempts. Earned stars are saved immediately (not at game end).
6. **Streak**: the number of consecutive days, ending today or yesterday, with at least ★. It's shown as 0 once a full day is missed. Best streak is kept forever. A missed day quietly resets the streak: no warnings, no "you lost your streak" pop-up, no push notifications in this version.
7. **Saving**: daily runs use the d-save-run mechanism under their own key (`drop2048_daily_run`), so a daily run and a Classic run can both be resumed. A saved daily run from an earlier day is dropped at launch; its stars were already saved.
8. **Lives**: a daily run never uses, requires or refills a life. Classic is unchanged. (See Open question 1.)
9. **Ads**: no new ad placements. The rewarded Clear 2 Rows works as in Classic. The mid-game interstitial clock and the between-games break apply exactly as in Classic, including the d-idle-adclock fixes (see Open question 2). Starting a daily run or tapping Try Again must not trigger more ads than starting or restarting a Classic game does.
10. **Storage keys** (localStorage, all small): `drop2048_daily_stars` (JSON map of the last 30 days, YYYYMMDD → 0–3), `drop2048_daily_best` (JSON {date, score}), `drop2048_streak_best`, `drop2048_daily_run` (rule 7). The streak itself is computed from the stars map, so there's nothing extra to keep in sync.

## Balance (sim, 28 Nov)
Script: `docs/design/daily-challenge-sim.py` (mirrors index.html's drop, merge, gravity and roll rules; 365 daily seeds, no Clear 2 Rows used).

| Goal | Greedy bot reaches it | Random-placement bot reaches it | Median drops to reach (greedy / random) |
|---|---|---|---|
| ★ 512 | 98% | 91% | 63 / 71 |
| ★★ 1024 | 74% | 47% | 136 / 133 |
| ★★★ 2048 | 22% | 6% | 255 / 223 |

- A careless player (random columns) gets ★ on 91% of first tries in about 70 drops (around 1.5–2 minutes), and on every one of 365 days within 3 tries. That keeps the streak achievable every day.
- ★★ is about a coin flip for casual play, and ★★★ is a real challenge for a good player. That's the intended spread.
- The starting board doesn't make the run harder: the median run length (289 greedy / 207 random drops) matches Classic from an empty board (291 / 218 in the same sim).
- The sim bots are a calibration anchor, not real players. After launch, compare real star rates. If fewer than 80% of players who start a daily get ★, lower ★ to 256. Never raise a goal without a team review.

## Not in scope (v1)
- No coins, rewards shop, streak freezes, paid retries or leaderboards.
- No notifications or reminders.
- No change to Classic, lives, refill time or ad frequency.
- Possible v2 (only if daily play shows up in the numbers): a free tile colour theme unlocked at a 7-day best streak.

## Open questions
1. **For the CEO (via Maya), before building:** on 24 Nov he decided to keep Classic's 3 lives and 15-minute refill. This spec makes the daily run free of lives. That's gentler for players and doesn't change Classic, but it's a second way to play when lives are at 0. Recommended: yes, daily is free (that's the reason to come back each day).
2. **For Omar:** should the 135 s mid-game interstitial run inside daily runs? The default in this spec is "same as Classic". Skipping it would mean fewer ads, which needs no CEO approval.

## Done when (Lena checks)
- At 360x740 and 412x915: the Home button and stars line, the Daily panel, the goal chip and the toasts are readable and don't overlap the header, dropper strip or board; no horizontal scroll.
- Same date: two fresh attempts get the identical starting board and the identical first 20 values when the same columns are tapped.
- Different dates (fake the clock): different starting boards. No starting board has a ready merge (scripted check over 365 dates).
- Making 512, 1024 and 2048 (scripted) fills ★, ★★ and ★★★. Each shows a toast and no modal, and the stars survive an app restart.
- Streak: with faked dates and stars on days 1, 2 and 3, the streak is 3. Day 4 with no play still shows 3; day 5 shows 0 and Best shows 3.
- Lives: play daily with 0 lives: no Out of Lives, the lives count and refill timer are unchanged, and Classic Best is unchanged.
- Ads: starting a daily, Try Again and goal toasts don't trigger an interstitial beyond the Classic rules. No ad appears while a modal or toast is up. Clear 2 Rows rewards only after a completed ad.
- Board full → Done keeps today's stars. Continue resumes the same board (with d-save-run).
