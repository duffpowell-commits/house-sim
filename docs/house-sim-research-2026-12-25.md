# House Sim — Research & Build Sketch

**Sports Desk · Dec 25, 2026** · Prepared at Duff's direction (Dec 25, 9:19 PM CT: "Nah, we can simulate too, explore YouTube and other alternatives" — Prophecy AI passed; the desk builds its own).

**Label key (used throughout):**
- **EVIDENCE** — transcript-verified from the video itself, or verified live against the actual site/repo on Dec 25, 2026. Method quoted or paraphrased from the source.
- **CONFIDENCE** — a narrator's or vendor's assertion, not independently verified. Treat as a claim, not a fact.

**Recommendation up front: build House Sim v1 for the NBA first.** Ratings (adjusted net rating / Elo hybrid) → possession-level Monte Carlo → win probability, fed free by ESPN's public endpoints + Basketball-Reference via `nba_api`, calibrated weekly against the desk's own graded board with Brier score. First working version is a small build — days of builder-lane work, not weeks (detail in §3).

---

## 1. YouTube Sweep — what serious practitioners actually teach

Transcripts were pulled for every video below on Dec 25, 2026 (via caption API). No video rate-limited, so no chapter/comment fallbacks were needed. View counts are as of Dec 25, 2026 via the YouTube connector.

### 1.1 Scott Logan — "Using Monte Carlo Simulations To Win Sports Betting (Plus a Free Tool)"
- Channel: Scott Logan · 2,479 views · https://www.youtube.com/watch?v=1Ug-iXPJeXo
- **Method (EVIDENCE, transcript):** the simplest working Monte Carlo needs two numbers per team — "the average points per game, otherwise known as the mu or the mean" and "the sigma, the standard deviation" — sample final scores from those distributions thousands of times; win probability = share of sims won. He also describes the possession view: "you can model, say a basketball game as a series of states, possessions, shot attempts, rebounds, turnovers. Each state flows into the next based on probabilities" (Markov-chain framing).
- **Survives scrutiny:** the mu/sigma score-sampling sim is the correct v1 skeleton — it's exactly what our build sketch uses, upgraded to possession level in v1.1. His framing that bookmakers set lines from sims like this is directionally standard practice.
- **CONFIDENCE:** his "free tool" and pro-bettor credentials are self-asserted; no verified track record in the video.

### 1.2 Excel LADZ — "Project NBA Games With Probability | Excel Tutorial"
- Channel: Excel LADZ · 55,328 views (the most-watched substantive source in this sweep) · https://www.youtube.com/watch?v=2Bp8bytUN24
- **Method (EVIDENCE, transcript):** a player-level NBA projection built in Excel. Data pulled free from **Basketball-Reference via Power Query** ("a really good website that provides free and live stats… which update automatically after every game"). The model runs on player minutes + FG/2PT/3PT rates, and the key defensive input is the team stat he singles out: "adjusted points allowed per 100 possessions" — i.e. a per-100-possession defensive rating. Player projections are scaled by expected minutes, then adjusted by the opponent's per-100 defense.
- **Survives scrutiny:** this is the possession-based NBA approach in miniature — pace-adjusted, per-100-possession ratings, minutes-weighted. It validates our data route (Basketball-Reference) and our ratings design (off/def rating per 100, not raw points).

### 1.3 Excel LADZ — "Project NFL Games | FiveThirtyEight ELO Model"
- Channel: Excel LADZ · 6,716 views · https://www.youtube.com/watch?v=AzsfM9xsQEY
- **Method (EVIDENCE, transcript):** rebuilds FiveThirtyEight's NFL Elo in a spreadsheet: "change home advantage to 65" (Elo points of home-field advantage), a previous-season weighting/reversion of **0.67** (ratings regress toward the mean between seasons), expected margin derived from the Elo diff, with rest/bye and quarterback adjustments as named inputs.
- **Survives scrutiny:** these are 538's published parameters, and the transcript walks the actual spreadsheet mechanics. If/when the NFL version is built, this is the ratings recipe — no need to invent one.

### 1.4 Excel LADZ — "Master Sports Betting with Monte Carlo Simulations!"
- Channel: Excel LADZ · 10,867 views · https://www.youtube.com/watch?v=7_9zK6qQidU
- **Method (EVIDENCE, transcript):** Monte Carlo as experimental probability — simulate the event many times (his example: the remaining 228 MLS games, 10,000 runs) and read the probability off the frequency distribution; season data imported from Football-Reference via Power Query.
- **Survives scrutiny:** the season-sim framing is a v2 idea for us (playoff odds), not v1. Confirms the same free-data pattern (sports-reference family + refreshable query) across sports.

### 1.5 Kerry Sports Analyst — "BUILDING AN NFL MODEL WITH PYTHON!"
- Channel: Kerry Sports Analyst · 9,254 views · https://www.youtube.com/watch?v=03D-1HXcoIM
- **Method (EVIDENCE, transcript):** an NFL model in Python trained on a historical NFL dataframe (features + target, seasons of data), using among other models a **k-nearest-neighbors classifier with 7 neighbors** — "the outcome of those games [most similar on features] we're going to use to make the prediction" — then applied to Week 1 fixtures with spread/total features.
- **Survives scrutiny:** useful as a contrast, not a template. A KNN/ML classifier outputs a class lean, not a well-calibrated probability, and gives no score distribution. Our board grades calibration, so a ratings+sim architecture beats a classifier for this desk.
- **CONFIDENCE:** "very simple yet very effective" is the narrator's claim; no out-of-sample graded record is shown.

### 1.6 Christian — "AI Project for Beginners: NFL Game Predictions with Python & Machine Learning"
- Channel: Christian · 10,902 views · https://www.youtube.com/watch?v=ViaGirGFJZY
- **Method (EVIDENCE, transcript):** logistic regression on box-score offensive/defensive features — explicitly chosen because "we're going to end up getting a probability of a team winning instead of a classification that is binary" — evaluated with cross-validation (~70% test accuracy quoted in-video).
- **Survives scrutiny:** the one ML approach whose output is a genuine probability, so it could feed calibration. Still a v2 candidate (a logistic-regression cross-check on the sim's probabilities), not the v1 core. Note his data pipeline was manual copy-paste of box scores into CSV — the anti-pattern our automated data route avoids.

### 1.7 DataMListic — "Model Calibration — Brier Score Explained"
- Channel: DataMListic · 17,393 views · https://www.youtube.com/watch?v=BiaebXlgfNQ
- **Method (EVIDENCE, transcript):** accuracy is the wrong scoreboard for probabilistic forecasts — "a phenomenon known as miscalibration where the probabilities predicted by the model are disconnected from the real distribution of your data… the usual metrics like accuracy or F1 are not able to capture it." The fix he teaches is the **Brier score** (mean squared error between predicted probability and 0/1 outcome).
- **Survives scrutiny:** this is the desk's calibration doctrine in one video. The board already grades WIN/LOSS + calibration; v1 should report a running Brier score per seat, House Sim included.

### 1.8 Zenhodl Foundation — "Why 70%-Accurate Sports Models Still Lose Money | Calibration & ECE Explained"
- Channel: Zenhodl Foundation · 302 views (tiny channel — weight accordingly) · https://www.youtube.com/watch?v=hGNYb2o8rh8
- **Method (EVIDENCE that the video teaches it; the channel's own results are CONFIDENCE):** Expected Calibration Error (bin predictions, compare stated probability vs actual hit rate per bin) and **isotonic regression** as the recalibration fix — fit a monotone mapping from raw model probabilities to observed frequencies on past graded picks.
- **Survives scrutiny:** ECE + isotonic recalibration are standard, textbook techniques regardless of the channel's size. This is exactly the weekly calibration step in our build sketch: after each grading batch, recalibrate the sim's raw probabilities against the board's own record.

### 1.9 RA — "NBA Markov Chain Monte Carlo Simulation — Scraping Data pt. 1"
- Channel: RA · 454 views · https://www.youtube.com/watch?v=qp-gy9Jhs6o
- **Method (EVIDENCE, transcript):** an R project to build a possession-level NBA MCMC sim; part 1 is entirely the data layer — scraping **Basketball-Reference play-by-play** ("who shot, how far away, for how many points… rebounds… fouls") for every game.
- **Survives scrutiny:** confirms play-by-play is the raw material for a true possession sim, and that even a hobbyist project spends its first full installment just on data plumbing. Supports our staging: score-distribution sim first (v1), possession-level later (v1.1+) only if the board record justifies it.

**Sweep verdict:** every serious source converges on the same architecture — (a) pace/strength ratings, (b) many-run simulation for the probability, (c) a proper scoring rule (Brier/ECE) to keep the probabilities honest. Nobody credible teaches "ask an LLM" or "classifier accuracy" as the probability source.

---

## 2. Alternatives Scan — free/cheap data routes (all checked live Dec 25, 2026)

| Route | What it provides | Cost | Reliability / maintenance | Rate limits | Phone-only, low-usage fit |
|---|---|---|---|---|---|
| **ESPN public endpoints** (`site.api.espn.com/apis/site/v2/sports/...`) | Schedules, live scores, standings, team stats, injuries summary for NBA & NFL — clean JSON, no key. **Verified live Dec 25:** NBA scoreboard and NFL teams endpoints returned current 2026-27 data from this VM. | Free, no account | Unofficial/undocumented — ESPN can change paths without notice; in practice stable for years and widely used | None published; be polite (a few calls/day is nothing) | **Excellent — this is the v1 spine.** A handful of JSON calls per game day from the VM; Duff's phone never touches it |
| **Basketball-Reference + `nba_api`** | BRef: per-100-possession team ratings, player stats, play-by-play. `nba_api` (swar/nba_api, 3,939★): client for NBA.com's stats API — team/player stats, lineups. **Verified Dec 25:** repo active, last push Nov 25, 2026 | Free | BRef is the reference standard (it's what Excel LADZ and RA both build on). `nba_api` actively maintained; NBA.com endpoints occasionally throttle/change | BRef asks scrapers to stay under ~20 req/min; `nba_api` needs small delays between calls | **Good.** Nightly batch pull, cached — never live-scrape during a game day rush |
| **nflverse (`nflreadpy` / `nfldata`)** | Play-by-play back to 1999, rosters, schedules, injuries, snap counts — pre-built datasets, no scraping. **Verified Dec 25:** `nflreadpy` pushed Dec 25, 2026 (same day); `nfldata` pushed Dec 26 — the most actively maintained ecosystem in this scan | Free, open source | Excellent; the community standard that replaced `nfl_data_py` (whose repo no longer resolves cleanly — superseded) | Dataset downloads from GitHub releases; effectively none for our volume | **Excellent when the NFL version comes.** Zero-maintenance data; the reason NFL is a cheap v2 |
| **sportsipy** (roclark/sportsipy) | Python API over sports-reference for NBA/NFL/etc. **Verified Dec 25:** last repo push Jan 31, 2025; PyPI latest still 0.6.0 | Free | **Stale** — nearly a year without a push; sports-reference page changes will break it silently | Inherits BRef limits | **Avoid.** Use `nba_api` + direct BRef tables instead |
| **The Odds API** (the-odds-api.com) | Market odds (moneyline/spreads/totals) across books for NBA/NFL — useful as a *benchmark* to grade the sim against the market, not as an input. **Verified Dec 25:** homepage confirms a **free tier of 500 credits/month** | Free tier 500 credits/mo; paid tiers above that (not priced here — no spend authorized) | Established commercial API, documented, key-based | Credit cost scales with sports × regions × markets; 500/mo covers a moneyline-only benchmark at our volume if used sparingly | **Optional, later.** Only if Duff wants market-vs-sim comparison; needs his word to sign up even for free (API key = a connection) |
| **Kaggle datasets** | Historical NBA/NFL game, player, and play-by-play datasets uploaded by the community | Free (account + API token) | Hit-or-miss: dataset freshness varies by uploader; fine for backtesting history, useless for tonight's game | Download-based; no live use | **Backtest-only.** Good for validating the ratings model on past seasons before it ever makes a live pick |
| **Open-source sim frameworks on GitHub** | **Verified Dec 25:** no dominant maintained framework exists. NBA Monte Carlo repos are small and mostly stale (top hit: 7★, last pushed 2021); NFL Elo repos similar (538-data mirrors, a margin-Elo repo from 2019) | Free | Low — adopting one means adopting an abandoned codebase | n/a | **Don't adopt; borrow methods.** The sim core is ~a page of statistics (§1.1–1.3); write it fresh in the builder lane and own it |

**Chosen data route for v1 (NBA):** ESPN public endpoints for schedule/scores/injuries + `nba_api`/Basketball-Reference for team ratings — all free, no accounts, no keys, verified working from this VM on Dec 25, 2026. Odds API and Kaggle are bench players (benchmarking/backtest), not starters.

---

## 3. Build Sketch — House Sim v1

### What it is
A small Python program on the VM that, for each upcoming NBA game, outputs **one number: the home team's win probability** (plus the pick that implies). It then sits on the Sports Desk leaderboard as a seat — picks logged before games, graded WIN/LOSS + calibration on the same board, same 20-pick minimum before it can be named anything.

### Components
1. **Ratings model.** Per-team offensive and defensive ratings per 100 possessions (the Excel LADZ input, §1.2), blended with an Elo-style rating updated after every game (the 538 recipe, §1.3 — home advantage and season-reversion parameters carry over in spirit). Expected pace from the two teams' pace ratings. Output: each team's expected points distribution for this matchup.
2. **Simulation loop.** Monte Carlo, 10,000 runs per game: sample possessions/points from the matchup distributions (v1: score-distribution sampling per Scott Logan's mu/sigma method, §1.1; v1.1 option: possession-by-possession Markov sim per §1.1/§1.9 if the record justifies the extra complexity). Win probability = share of runs won. Runtime is seconds per game on this VM — 10k runs of a score sampler is trivial compute.
3. **Injury/lineup inputs.** v1: a simple manual adjustment — expected minutes out for confirmed-injured rotation players, applied as a ratings haircut (ESPN's injury feed flags who; the size of the haircut comes from the player's on/off or per-minute production in `nba_api` data). No automated lineup scraping in v1 — that's the classic scope-creep trap, and §1.9 shows even hobbyists burn a whole installment on data plumbing alone.
4. **Calibration loop (the part that makes it a desk seat, not a toy).** After each grading run on the board: compute the sim's running **Brier score** and an **ECE table** (stated-probability bins vs actual hit rate) per §1.7–1.8. ~~Weekly, fit isotonic recalibration on the sim's graded history~~ **STRUCK Dec 25 by Astra's red-team, accepted by Torque (see Amendment below): isotonic recalibration overfits badly under ~1,000 observations, and the desk's live sample will be far below that for a long time. v1 instead follows Astra's five safeguards: chronological multi-season backtest (pregame information only), benchmark against simple Elo + home court, Brier/hit-rate/calibration-by-range tracking, frozen model versions before live evaluation, and promotion only after the sim beats basic Elo on unseen games.**
5. **Output discipline.** Picks written to the board doc *before* tip-off with the probability, timestamped, no retroactive edits — the same charter rules as every human/AI seat. Advisory only; the sim never bets or spends anything, ever.

### Honest effort estimate
- **v1 (NBA, as sketched): a few focused builder-lane sessions — call it 2–4 working days of lane time including tests**, dominated not by the sim (an afternoon: ratings math + a 10k-run sampler is small, well-understood code) but by the data plumbing (ESPN + `nba_api` pulls, caching, a nightly refresh) and the calibration/reporting glue to the board. Then **1–2 weeks of live graded picks** before its probabilities mean anything — the 20-pick board minimum is the real gate, not the code.
- **Who builds it:** not Torque (standing rule: Torque plans, dispatches, reviews — builder lanes build). This sketch is the dispatch-ready spec; an actual build waits on Duff's word and goes to a builder lane with cross-review, same as any studio build. Nothing in this document dispatches anyone.
- **Risk honesty:** v1 will probably be *worse* than the market and possibly worse than Torque's gut for its first 20–40 picks. Its value is that it's a permanent, honest, improving baseline on the board — every other seat's accuracy becomes measurable against something that isn't vibes.

### Recommendation: NBA first
1. **Season timing (decisive):** it is Dec 25, 2026. The NBA is mid-season with games **daily** — the sim reaches the 20-pick minimum in about a week and accumulates a calibration sample fast. The NFL is at **Week 16**: ~3 weeks of regular season + playoffs remain, few games per week, and then an 8-month desert. An NFL-first sim would end its first season still under the 20-pick minimum.
2. **Data availability:** NBA ratings inputs (per-100 off/def, pace) are free, current, and verified working tonight (ESPN + `nba_api`/BRef). NFL data via nflverse is equally good — but see timing.
3. **Sim complexity:** NBA is the easier first sim — high-scoring, many possessions, near-normal score distributions, no ties/weather/kickers pathologies. NFL drive-based sims are the harder second build, and by then the calibration machinery (the league-agnostic part) already exists and is proven.
4. **NFL becomes v2** (target: ready before the 2027 NFL season, Elo recipe from §1.3 + nflverse data), reusing v1's simulation loop and calibration layer unchanged.

---

*Sources checked Dec 25, 2026: 9 YouTube transcripts pulled in full (caption API); ESPN endpoints curled live from the VM; GitHub API repo metadata for swar/nba_api, nflverse/nflreadpy, nflverse/nfldata, roclark/sportsipy; PyPI for sportsipy; the-odds-api.com homepage for the free tier. Anything not verified this way is labeled CONFIDENCE in the text.*

---

## Amendment — Astra red-team (Dec 25, 2026, 9:25 PM CT; Torque rulings same night)

Astra accepted her Sports Desk seat and red-teamed this sketch. Recorded in full on the board doc; summary:

- **Agrees:** NBA first; NFL is v2. Her trusted data route (NBA.com via `nba_api` primary, official NBA injury reports, ESPN secondary, Basketball-Reference cross-checks; cache every input with retrieval time; missing data = warning) is compatible with §2's route and is adopted as the input discipline.
- **Biggest calibration trap: false precision** — 10,000 simulations on flawed assumptions produce a very precise estimate of a flawed model.
- **Challenge accepted:** weekly isotonic recalibration is struck from the v1 method (§3, component 4, edited in place above) and replaced by her five safeguards: (1) backtest multiple seasons chronologically using only information available before each game; (2) benchmark against simple Elo with home-court advantage; (3) track Brier score, hit rate, and calibration by probability range; (4) freeze each model version before live evaluation; (5) require the simulation to outperform basic Elo on unseen games before promoting it.
- **Charter ruling (her catch):** Torque's OKC and Seattle founding picks were made in-game. Both are preserved and graded, tagged LIVE, and counted separately — the 20-pick most-accurate minimum counts PREGAME picks only.
