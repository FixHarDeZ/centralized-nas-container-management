# shorts-factory learns from its own hits: day-7 views against the channel median

Amends ADR 0004's learning loop, which was built but had stopped seeing what it
was meant to learn from. `analytics.winning_examples()` fed the writer the top
three titles by average view percentage among the last 50 uploads
(`analytics.performance`, a live Reports call). On 2026-11-30 that window
started at 11-13; the Thai channel's ten most-viewed clips (91,733 views for the
biggest, against a median near 1,000) were all from August-October, so none was
ever shown. The Topic picker saw no results at all — only `manifest.covered()`,
which avoids repeats.

Decision (`app/learning.py`):

- **Read the Manifests, not the API.** Every published clip's day-7 snapshot is
  already written daily by `app/snapshots.py`, so the whole history is used and
  no quota is spent.
- **A hit is views ≥ 2× the channel's median day-7 views**, with views relative
  to the median so a quiet month is not read as failure. ADR 0004's objection to
  views (bait wins on views) is kept as a guardrail the other way round: a hit
  must hold at least 80% of the channel's median view percentage.
- **Categories are rated** by their median lift once they have 5 measured clips
  (strong ≥ 1.3×, weak ≤ 0.6×).
- **The picker** (`suggest_topics(learned=)`) gets the strong/weak categories
  and up to 8 hits (at most 3 per category), told to rank this round's trends
  by them and to frame topics the way the hits are framed — never to bring back
  a subject; the do-not-repeat rule and the news-of-the-week rule are unchanged.
- **The writer** (`generate(winners=)`) gets the hits' titles and categories as
  a model of angle and framing. Not their hooks: the hook is the running
  Experiment's factor, and showing both arms the same winning hooks would pull
  them together.
- **Gate unchanged:** nothing is fed back below 30 measured clips per channel.
- `/learn` in Telegram prints exactly what the prompts receive.

Rejected: a model-written "pattern summary" of the hits (another slow mimo call
per round, and an unverifiable paraphrase of the data); ranking by retention
alone (what the old loop did, and not what "massed" means to the channel).
