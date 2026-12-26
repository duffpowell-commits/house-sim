# House Sim v1 scope contract

Base: main 1f64c7d442ecdb97c467ea5665b6828b19030c64. The frozen spec file bytes verified by builder SHA-256:

`87fdc30df7318553889ceab397b5551ced229602f7ac92c66b116e52806c85b9`

Authorized scope: NBA only, per-100 offense/defense + Elo, pace-adjusted score distributions, 10,000 Monte Carlo samples, home win probability and projected scores. Use free no-key NBA/ESPN routes, timestamped caches, explicit warnings. No automated lineup scraping or possession-by-possession simulation.

Dec 25, 2026, 9:34 PM CT gate clarification: Where historical as-of-game-time injury evidence is unavailable, backtest WITHOUT injury haircuts; disclose this. Manual injury adjustment is live-only until timestamped history exists. No current injury information may leak backward.

Promotion: strictly lower Brier score than simple Elo + home court on the same chronological holdout of at least 200 unseen games never used for fitting. Report both models' hit rate and calibration by range. The separate minimum of 20 graded pregame picks before ranking staff is not a promotion gate. Freeze each model version before live or holdout evaluation. No isotonic recalibration.

Review: separate fresh independent review; Torque is final gate. No merge from builder. Candidate picks must not count as a live leaderboard seat until promoted. No spending, wagering, external publication beyond this repository, signup, API key, or NFL work.

Public source repository authorized by owner. Keep private desk data, credentials, and third-party response archives out of the public repository.
