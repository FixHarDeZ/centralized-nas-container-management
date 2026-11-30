# Daily Log — shorts-factory

## 2026-08-28 — The bot goes looking for work on its own

`/trends` no longer needs a human to ask. Three times a day (`TRENDS_HOURS`,
default `8,12,17` in the container's Asia/Bangkok clock) the poll loop runs the
same `on_trends()` path, and the list it posts carries a ✋ button and a
deadline. Nobody taps a number and nobody taps ✋ within `AUTO_PICK_MINUTES`
(default 15) → one of the five suggestions is chosen at random, the script is
written and the clip is rendered unattended. Uploading stays a button under the
finished clip; ADR 0001 has not moved.

Rides the poll loop the way `snapshots.due()` does — still no scheduler thread,
still no port, still ADR 0002 shaped. Two pure functions carry the timing so
they can be tested without a bot: `auto_slot(state, now)` and
`auto_pick_due(state, now)`.

Things that had to be got right, each of which would have been a real bug:

- **Stamp the slot before spawning, not after.** `suggest_topics()` runs off
  the loop and can take minutes; an unstamped slot fires again on the next
  30-second tick and two trends runs race. `take_snapshots()` stamps in a
  `finally` for the same reason.
- **Only the newest passed hour is owed.** A restart at 23:00 produces one
  list (the 17:00 slot, late), not three.
- **An unattended script gets no keyboard and no `message_id`.**
  `do_render()` calls `close_prompt()` on the message id it finds and replaces
  the text wholesale — a tracked review message would have been overwritten
  with "กำลัง render", erasing the only copy of a script nobody was there to
  read. `close_prompt()` no-ops on `None`, so leaving it unset is the fix.
- **Auto-render lives inside `make_script()`, at the end of the success
  path.** `await make_script(); await do_render()` would raise `KeyError:
  'script'` on every LLM failure, because the failure handler returns normally
  with `mode="idle", script=None`.
- **The ✋ branch sits above the `mode != "review"` early return in
  `on_callback()`.** The bot is idle while a list is pending, so the guard
  would have swallowed the tap silently. The button carries `suggested_at` for
  the same reason `picked()` checks it: a tap on yesterday's list must not call
  off today's run. Cancelling edits only the reply markup, so the numbered
  buttons stay pressable.
- **One clear point for the pending pick:** `state.pop("auto_pick")` at the top
  of `make_script()`. Every start path routes through it, so no caller has to
  remember. The deadline fires only while `mode == "idle"`; a human mid-script
  when it passes drops the pick rather than getting a second clip queued behind
  their own.

Tests: `test_only_the_newest_passed_slot_is_owed`,
`test_the_automatic_pick_waits_for_its_deadline`. Full suite: 86 passed, 7
failed — all seven are the pre-existing Pillow/Raqm failures that cannot pass
on macOS (`libraqm0` is a Linux apt package; they pass in the container).

## 2026-08-24 — Design settled, stack scaffolded

Ran a full design interview (`/grill-with-docs`) for a new stack that turns a
one-line Topic into a Thai vertical short. Outcome recorded as vocabulary in
the root `CONTEXT.md` and three ADRs in `docs/adr/`.

Decisions worth repeating here: no YouTube upload in v1 (Google's API
compliance audit locks API-uploaded videos to private, and a `Testing` OAuth
consent screen expires refresh tokens after 7 days); no HTTP surface at all,
so no nginx, no `.htpasswd`, no published port and no port reservation; cards
drawn with Pillow rather than headless chromium; no scheduler — the bot acts
when a Topic arrives.

Verified on the NAS before writing any render code, in a throwaway
`python:3.12-slim` container:

- Pillow 12.3.0's manylinux wheel reports `features.check("raqm") == False`.
  `ImageFont.Layout.RAQM` then falls back to basic layout with only a
  `UserWarning`, and the mai-ek over sara-ii in "ที่" is dropped. This would
  have shipped silently.
- `apt-get install libraqm0` flips it to `True` (Raqm 0.10.5) with no Pillow
  rebuild, and the same string renders correctly. Fonts come from
  `fonts-noto-core`.
- `edge-tts` has both Thai voices (`th-TH-NiwatNeural`,
  `th-TH-PremwadeeNeural`) and synthesised a mixed Thai/English line fine.

Found while writing the manifest that `shared.llm.mimo_api_key` already exists
and holds the same value ops-bot copied into its own namespace, so this stack
needs no new mimo secret and ops-bot stays untouched.

Scaffolded `Dockerfile`, `docker-compose.yml`, `requirements.txt`,
`secrets.manifest.yaml`. The Dockerfile asserts Raqm at build time. `app/` not
written yet.

### Same day — app written, built and verified on the NAS

Wrote `app/script.py` (mimo → validated Script), `app/render.py` (Pillow cards,
edge-tts narration, ffmpeg concat) and `app/main.py` (long-poll loop and the
idle → review → rendering state machine in `/data/state.json`), plus 14 tests.

Four things only showed up on the real hardware:

1. **`cpus: "3.0"` cannot be used.** The daemon refuses the container:
   "NanoCPUs can not be set, as your kernel does not support CPU CFS scheduler".
   Dropped it; `mem_limit: 2g` is fine.
2. **`edge-tts==7.0.2` is dead.** Synthesis returns `403` from the
   `speech.platform.bing.com` websocket — the `Sec-MS-GEC` token scheme moves
   server-side, so old pins rot. 7.2.8 works. Never downgrade this one.
3. **Noto Sans Thai has no Latin glyphs at all.** Verified against its cmap:
   no A-Z, a-z or digits. "เก็บ log ไว้ที่ไหน" rendered the English word as
   three tofu boxes, and Pillow does no font fallback. Every TLWG face covers
   both scripts; switched to `Waree-Bold` from `fonts-thai-tlwg`, which is also
   the heaviest of them and reads best on a phone.
4. **`scripts/deploy.sh` has a hardcoded `ALL_STACKS` list.** A stack missing
   from it gets its `.env` skipped on upload and the restart fails with
   "Failed to load ... .env: no such file or directory". Added `shorts-factory`.

Two review-flow bugs fixed before first run, both found by reading rather than
testing: `make_script` left the previous review message's buttons live, so
approving an older message would have rendered a newer script — it now retires
the old prompt first; and a transient mimo error during a revision reset the
state to idle, throwing away the Script being iterated on — it now re-posts the
pending Script and stays in review.

Verified on the NAS: 14/14 tests pass inside the image; a two-card smoke render
produced a 1080x1920 h264+aac mp4 and the extracted frames show Thai, Latin,
tone marks and the code box all correct; `mimo-v2.5-pro` returned a valid
5-card Script for a real topic on the first try, every line within the 22-char
limit. Generation takes a few minutes — slow, but it happens once per clip.

Not running yet. `/volume1/shorts` does not exist, and compose refuses to start
without it (it does not auto-create the bind path, so there is no cruft to clean
up). The bot `@JaFixShortsBot` also returns "chat not found" until the human
presses Start.

### Same day — Ken Burns motion on every card

First clips looked fine but read as a slideshow, so cards now move. Each card is
drawn oversized (`OVERSCAN = 1.12`, so 1210x2150) and ffmpeg's `zoompan` crops a
1080x1920 window that slowly pushes in or pulls out across exactly the length of
that card's narration; direction alternates per card. Drawing oversized is the
point — zooming a card rendered at frame size would scale text past its native
pixels and soften it.

The zoom is driven off the frame counter (`on`) rather than accumulating into
`zoom`. Accumulation rounds at every step and the drift is visible as stutter on
a slow move. Card duration now needs `ffprobe`, so `audio_seconds()` reads it
before encoding.

Verified on the NAS: 17/17 tests pass in the image, and measuring the hook
card's yellow text across a rendered clip shows it growing 680px wide at t=0.2
to 724px at t=2.0 — the move is really happening, not just configured. Sampling
the final card at six points gives 864, 876, 894, 906, 921, 936 px: a clean
ramp, not the per-input-frame sawtooth `zoompan` produces when it is fed a
looped still the wrong way.

Timed a full-length render because the motion pass makes every frame distinct
where `-tune stillimage` used to coast on identical ones: a real 5-card Script
produced a **36.4s clip in 17.4s** inside the 2g cap, no OOM kill. Roughly half
real-time, so the render button stays a button.

### Same day — stock footage behind every card

Ken Burns alone still read as a moving slideshow, so cards now sit on real
video. Each Card carries a `query` (2-4 English words, something that can
actually be filmed) and `app/footage.py` pulls one portrait clip per Card from
the free Pexels API.

Two rendering paths now, picked per Card:

- **Footage found** — the card is drawn transparent at frame size with a drop
  shadow behind the text, the clip is scaled/cropped to fill 1080x1920, held
  back by a `black@0.5` scrim, and the card is overlaid. `-stream_loop -1`
  covers narration longer than the clip; no zoompan, the footage already moves.
- **No footage** — the original gradient card with the Ken Burns move.

`footage.fetch()` never raises: no key, no result, a timeout or a bad download
all return `None` and the Card quietly falls back to the gradient. That is the
whole failure story for this feature.

Verified on the NAS: 20/20 tests pass, and the same 5-card Script rendered to
36.4s in **54.7s** with footage (17.4s without) inside the 2g cap — three
Pexels downloads and five composites cost about 37 extra seconds. Extracted
frames confirm the footage is really behind the text, the scrim holds it back
far enough to read, and the code box stays legible over it.

`PEXELS_API_KEY` lives at `stacks.shorts_factory.pexels_api_key`. One test had
to stop hardcoding chat id 42 — it now reads `main.CHAT_ID`, because this suite
also runs with the real `.env` mounted.

### Same day — first real topic failed on a one-character overrun

"สายงานใหม่ AIOps กำลังมาหรอ?" came back with `card 4: บรรทัดยาว 23 ตัว เกิน 22`
and the whole clip was refused, twice, since the retry could not fix it either.

The rule was wrong, not the model. `validate()` was enforcing a limit the
renderer already handles — `_fit()` measures real pixel width and shrinks the
font — and character count is a bad proxy for width in Thai, where vowels and
tone marks have no advance at all. mimo naturally writes 17-23 character lines,
so a limit of 22 sat exactly on the boundary and rejected good scripts.

Split the number in two: 22 stays as the target in the prompt, and the enforced
limit is now 30, measured rather than guessed. At the renderer's smallest font
(44px, lowered from 52) thirty full-width Thai consonants measure 947px against
994px of usable card width and 32 overflow, while a natural 34-character Thai
line measures only ~788px. So 30 is the worst case still guaranteed to fit, and
anything under it renders without a hard failure.

Re-ran the same topic: 7 cards, longest line 23 characters — the exact case
that used to fail — with sensible footage queries on every card.

### Same day — narration prosody made configurable

Feedback was that the voice does not sound natural enough. Worth recording that
**edge-tts is Azure's neural voices** — it calls Edge's read-aloud endpoint —
so paying for Azure Speech buys the same audio. A real quality jump would mean
a different vendor (Google's Thai Chirp/Neural2, or a Thai specialist), not a
paid tier of what is already here.

Within edge-tts there are exactly three levers: voice (Thai has only Niwat and
Premwadee), `rate`/`pitch`, and the text itself. `speak()` now passes `TTS_RATE`
and `TTS_PITCH` through, defaulting to `+10%` / `+0Hz` — the stock rate reads
slow and flat.

Wrote ten A/B samples of one real narration line to `/volume1/shorts/tts-samples/`
for the human to listen to: both voices at +0/+10/+15%, pitch ±20Hz, plus two
text variants — one with commas inserted for breath pauses, one with the English
tech terms transliterated into Thai ("ด็อกเกอร์", "ล็อก") to test whether the
mid-sentence switch between Thai and English phonemes is what sounds wrong. If a
text variant wins, the fix belongs in the mimo prompt, not in the audio settings.

### Same day — narration rules moved into the prompt

The listening test picked samples 06 and 07: commas for breath pauses, and
English tech terms transliterated into Thai. Both are text properties, so the
fix went into mimo's system prompt rather than the audio settings, exactly where
the A/B was designed to point.

The important split: transliteration applies to `narration` **only**. On-screen
`lines` keep the English spelling, because "Docker" reads better on a card than
"ด็อกเกอร์" and the flags have to be shown verbatim to be useful. Command flags
that would be nonsense spoken (`--log-opt`) are described in words instead.

No validation added for this. Character-count enforcement had just caused a
hard failure on a good script, and the same trap applies here: a rule like "no
Latin letters in narration" would reject clips over a stray "Production".

Checked against a regenerated Script: cards came back with 1-3 commas each and
narration like "เอไอออปส์ คือการเอาเอไอ มาช่วยจัดการ โอเปอเรชันส์, ใช้เมชีนเลิร์นนิง
วิเคราะห์ข้อมูลปริมาณมหาศาล". Compliance is high but not total — one card still
had "Production" in Latin. Left as is; if it turns out to grate, a small
substitution table for the most common terms would be the deterministic fix.

`TTS_RATE` now defaults to `+10%`, which both winning samples used.

### Same day — narration is now one take, and the images are cut to it

Outside advice, and it was right: speak the whole Script as one continuous file
and mark where the images change, instead of synthesising per Card. Speaking
Card by Card restarts the intonation on every card and leaves silence at each
join, which is a large part of why the delivery sounded stitched together.

Finding the cut points took two probes. **Thai emits no `WordBoundary` events
at all** — no spaces to boundary on — so word-level timing is not available.
But the endpoint does emit **one `SentenceBoundary` per Card** when the Cards
are joined with `".\n\n"`, carrying `offset`, `duration` and `text`; it did not
split on a `?` inside a Card. As a cross-check, `silencedetect` separates the
joins cleanly too: card joins measure ~0.9s of silence against 0.4-0.5s for the
commas inside a sentence.

Architecture change that falls out of it: segments are now **video only**
(`-an`, duration from `-t`), concatenated, and the single narration is muxed
over the result. Nothing cuts the audio, so there is no join to click. Two
traps, both avoided deliberately:

- Sentence `duration` overshoots the file (last event ended at 19.98s on a
  19.30s file), so the final span comes from `audio_seconds()` and the video is
  padded `TAIL_PAD = 0.2s` past the audio, letting `-shortest` trim video
  instead of clipping the last words.
- A matching boundary count is not alignment — one Card split and two merged
  counts right too. Each boundary's `text` is checked against the start of its
  Card, and any mismatch falls back to the old per-Card path.

Verified end to end on a real 6-card Script: narration 38.136s, silent video
38.333s (the pad), final clip 38.136s with both streams — no truncated speech.
`silencedetect` found exactly five long gaps for five card joins. Frame
differencing across each join scored 29-51 against 4-22 for samples inside a
card, so every image change really does land on a sentence start. Render took
64.3s for a 38s clip under the 2g cap.

### Same day — background music, ducked under the narration

Now that the narration is a single continuous track, music is one filter rather
than a per-segment problem. `mux()` optionally takes a track, drops it to 0.35,
fades it out over the last 2s, and runs it through `sidechaincompress` keyed on
the narration itself, followed by `alimiter`. Speech stays on top because the
compressor is driven by the speech, not because a level was guessed.

Music comes from a folder (`BGM_DIR`, default `/output/bgm` = `/volume1/shorts/bgm`)
and one track is picked at random per clip. No folder or no tracks means no
music at all — that is the default state, since the folder does not exist yet.
Deliberately no music API: the risk here is Content ID, not integration.

Measured on two renders of the same Script, one with music and one without:

| window | no music | with music | delta |
| :--- | ---: | ---: | ---: |
| in a card gap | -90.0 dB (silence) | -27.9 dB | +62.1 dB |
| while speaking | -41.4 dB | -39.3 dB | +2.1 dB |

Music fills the gaps between cards and all but disappears under the voice.

Fetched six candidate tracks to `/volume1/shorts/bgm-candidates/` with 30-second
previews and a `LICENSES.txt`. All six are CC0, so no credit line is needed.
Worth recording how they were chosen: archive.org's `licenseurl` metadata is
supplied by uploaders and cannot be trusted on its own — a plain CC0 search
returns Pacman and Sega "game over" jingles tagged CC0, which they plainly are
not. Restricting to `collection:netlabels`, which is netlabel releases published
under CC from the start, gives real licences.

### Same day — YouTube upload behind a button

Closing the gap ADR 0001 left open. Chosen: `public`, a button rather than
automatic, and mimo's own title/description/hashtags.

`app/youtube.py` refreshes the token and does a resumable upload with plain
httpx — no `google-api-python-client`, since that is one POST and two requests.
The **privacy status is read back from the response instead of assumed**, which
turns the untested claim in ADR 0001 into a measurement: if an unaudited
project really does force uploads to private, the bot will say so on the first
upload rather than leaving someone to wonder why the video is not visible.

`scripts/youtube_auth.py` handles the one-time consent on the workstation:
stdlib only (no pip install), loopback redirect on :8765, `access_type=offline`
plus `prompt=consent` — without the latter Google omits the refresh token on
every authorisation after the first, which is a classic hour lost.

The button only appears when all three credentials are set, so the feature is
invisible until it is actually configured. Publishing stays behind a tap
because it is outward-facing and cannot be undone quietly, unlike everything
before it in the pipeline.

Vault keys `stacks.shorts_factory.youtube.{client_id,client_secret,refresh_token}`
exist but are empty, waiting on the Google Cloud setup, which needs the account
owner. 32/32 tests pass. The upload path itself is unrun — it cannot be
exercised until those credentials exist.

### Same day — YouTube credentials in place

First consent attempt failed with `Error 403: access_denied` — "the app is
currently being tested, and can only be accessed by developer-approved testers".
That is the Testing-status trap the script's docstring warns about, hit in its
other form: not the 7-day token expiry but an outright block. Publishing the app
(Google Auth Platform → Audience → Publish app) fixed it. Verification was not
needed; the unverified-app warning is clicked through once by the app's owner.

Also fixed the script's wait loop, which was a `while ... : pass` spin — now a
`threading.Event` with a 10-minute timeout.

Credentials are in the vault and deployed. Verified the refresh token by
exchanging it for an access token inside the container: it works. A follow-up
call to the channels endpoint returned `403 Insufficient Permission`, which is
the correct result — the grant is `youtube.upload` only, so reading channel
data is legitimately out of scope.

Still unproven: whether an upload actually lands, and what `privacyStatus`
YouTube applies to it. That needs a real upload, which stays a human button
press by design.

### Same day — the music mix was quietly attenuating the narration

Review caught what the earlier ducking measurement could not distinguish:
`amix` defaults to `normalize=1`, scaling every input by 1/n, so the presence of
*any* music dropped the voice by roughly 6dB. Comparing total RMS at the same
timestamps cannot tell "music ducked away" apart from "voice turned down and
music filling the hole" — both look like a small delta.

The test that separates them is a **silent** music track: any level change can
then only come from the filter chain. It measured -2.8dB and -5.5dB on the
narration. With `normalize=0`, whole-file RMS is -21.204dB without music against
-21.206dB with a silent track, and the peaks match too — the music path is now
an identity when there is nothing to mix.

Also turned off `alimiter`'s auto-level (`level=false`), which would otherwise
have made a clip with music louder than one without; peak protection was the
only thing wanted from it.

Two smaller fixes alongside: ADR 0003 still told readers to install
`fonts-noto-core` after the switch to Waree, which would have reintroduced the
tofu-box bug; and retiring the upload button used `editMessageText`, which
cannot touch a video message — that carries a caption, not text — so it now
uses `editMessageReplyMarkup`, which works on both.

## 2026-08-26 — thumbnail from the opening frame

After a successful upload the bot now grabs frame one of the clip and sets it
as the video's thumbnail. That frame is the hook card, which is the one screen
written specifically to stop a scroll, so it is already the right picture —
checked against a real clip rather than assumed: the opening frame shows the
hook text legible over its footage, not a black or mid-fade frame.

`thumbnails.set` accepts the `youtube.upload` scope already granted, so no
re-consent. Custom thumbnails do need a **phone-verified channel**; without one
YouTube answers 403. The video is already published by that point, so a
thumbnail failure is reported as a nuisance ("ตั้งเองใน Studio ได้") and never
as a failed upload.

Unrun, like the upload itself — it needs a real video id.

### 2026-08-26 — first upload, and what the thumbnail actually controls

First real upload: video `mOyx9mDhly8`, and it came back **`public`**. That
settles the open question behind ADR 0001 — an unaudited project did *not* have
its upload forced to private, at least for this account. `thumbnails.set`
returned success on the same run.

Then the cover looked wrong, and the investigation is worth keeping because the
code turned out to be correct:

- The JPEG sent is frame 0 exactly — re-extracting it from the finished clip and
  differencing gives a mean absolute difference of 0.00.
- The thumbnail YouTube actually serves
  (`i.ytimg.com/vi/<id>/maxresdefault.jpg`) **is** that image: the hook card over
  its footage, fitted into a 16:9 canvas with the sides filled by a zoomed,
  darkened copy. That letterboxing is why it reads as a different picture.
- **The Shorts feed ignores custom thumbnails entirely.** It picks its own frame,
  and there is no API for that cover — only the YouTube mobile app can set it,
  where the first option in the picker happens to be the opening frame.

So `thumbnails.set` still earns its place (search, channel page, suggestions),
but the Shorts cover cannot be automated. The upload message now says so and
tells the human the three taps, rather than leaving them to conclude the feature
is broken.

### 2026-08-26 — captions, upload history, performance feedback

Three additions, all free, all on demand — **no scheduler was added**, because
ADR 0002's "nothing needs to listen" is load-bearing for the whole shape. A
weekly digest would have broken it; `/stats` plus priming the prompt at
generation time gets the same value.

- **Captions.** `write_srt()` builds a subtitle track from the Card boundaries
  already computed for the video, so the timings cost nothing extra. It uses
  each Card's **raw** narration, not the `_speakable()` form: transliteration is
  right for the voice and wrong on screen, where "Docker" should read as
  "Docker". Attached after upload via `captions.insert`, which is a single
  multipart request rather than the resumable flow used for the video. The
  `.srt` is also kept beside the mp4 in `/volume1/shorts`.
- **History.** Every successful upload appends to `/data/history.json`. It is
  the only record of which videos are ours — YouTube is never enumerated — and
  it feeds the last 30 titles into the prompt as "already covered, do not repeat
  the same angle".
- **Performance.** `/stats` reports views and retention per uploaded clip,
  sorted by **percentage watched rather than views**, which for Shorts is the
  number that says whether the writing worked. The top three titles are fed
  into every subsequent generation as examples to write more like. Failure to
  fetch stats returns an empty list and never blocks writing a script.

Scopes were widened in one consent round (`youtube.force-ssl`,
`yt-analytics.readonly`). The old refresh token was kept until the new one was
proven — verified via `tokeninfo` that all three scopes were granted before
overwriting the vault. The YouTube Analytics API still needs enabling in the
Cloud project; it is separate from YouTube Data API v3 and currently answers
403.

### Same day — the bot froze twice, and the first fix was wrong

Two topics hung at "กำลังเขียนสคริปต์" with no error. The logs looked healthy —
`POST .../chat/completions "HTTP/1.1 200 OK"` — which is the trap: **httpx logs
that line when the headers arrive, not when the body finishes.** The connection
to mimo was still open 14 minutes later.

First fix set `timeout=180` on `AsyncOpenAI`, and it did not work. That value is
httpx's **per-read** timeout: a server trickling bytes resets the clock forever,
so it never fires. What was needed is a wall-clock deadline, so the call is now
wrapped in `asyncio.wait_for`.

Worth stating why this froze *everything* rather than one request: the Telegram
poll loop runs inline on the same task, so a hung model call takes the whole bot
down with it. The deadline bounds that; making generation concurrent with
polling would be the larger fix if it ever matters.

Verified afterwards against the topic that hung: a script came back in 73s with
six valid cards. Non-tech topics are handled fine by the prompt, so the freezes
were a mimo-side stall and nothing to do with the subject matter.

### 2026-08-26 (later) — why scripts kept failing, measured

Reports of frequent "เขียนสคริปต์ไม่สำเร็จ" and blank-looking covers. Both were
investigated rather than guessed at, and the script failures turned out to be
three separate causes stacked.

**The covers were never broken.** All six uploads have thumbnails served by
YouTube (60-115KB each), and downloading the newest one shows our own frame 0.
The grey tiles were the app's grid not having loaded. What *is* true is that the
Shorts feed and channel grid ignore custom thumbnails entirely, so setting one
only reaches search and suggestions. Per the request, `YOUTUBE_SET_THUMBNAIL`
now defaults to `false` — the code stays, the behaviour is opt-in.

**mimo is not down.** Benchmarked from the container: a trivial prompt answers
in 3-10s. The real prompt took 48-86s, and one run took 161s while burning
**10,457 completion tokens for 2,400 characters of output** — mimo-v2.5-pro is a
reasoning model and most of that is thinking. Latency therefore swings with how
long it chooses to think, and the tail was crossing the 180s deadline.

Three fixes, each measured:

1. `reasoning_effort="low"` — 79s / 3,796 tokens against 161s / 10,457 at the
   default, and the shorter run produced a *valid* script where the long one did
   not. `"minimal"` is rejected with a 400.
2. **A timeout now retries instead of failing.** The previous fix raised
   immediately on the deadline, so a single slow response lost the whole script
   even though the next attempt usually succeeds.
3. `HARD_MAX_CHARS_PER_LINE` 30 → 34, with the font floor 44px → 40px to match
   (34 wide Thai consonants measure 976px against 994px of usable width). The
   161s run failed validation on a 33-character line, and of three verification
   runs two produced longest lines of 30 and 31 — the old limit would have
   thrown away a third of otherwise good scripts.

Verified after: three real topics, 3/3 valid, 48-124s.

### 2026-08-26 (later) — Analytics API enabled; `/stats` is correct but early

With the API enabled the query works: channel totals return 75 views over 90
days and a per-video breakdown comes back fine. Filtering to the eight clips
this bot uploaded returns nothing, and the reason is visible in the day
dimension — **the most recent processed day is 2026-08-22 while today is the
26th.** YouTube Analytics runs a few days behind, and every clip in the history
was uploaded today, so there is genuinely nothing to report yet.

Since an empty result and a broken one look identical from Telegram, the empty
report now names the cut-off date ("ข้อมูลล่าสุด ... 2026-08-22"), fetched only
when there are no rows. Numbers should start appearing in a couple of days on
their own.

## 2026-08-27 — เสียงพูดไม่เป็นธรรมชาติ: ตัดความเงียบรอยต่อ card + บังคับทับศัพท์

**อาการที่แจ้ง:** พูดแล้วหยุดแปลกๆ ประมาณ 1 วิ กลางคลิป และพอเจอคำอังกฤษจะพูดรัวจนฟังไม่ทัน ไม่ชัด

**วัดของจริงก่อน** (สังเคราะห์สคริปต์คลิป 20260826-2028 ซ้ำในคอนเทนเนอร์ แล้ว `silencedetect`):

| ตัวคั่น card | SentenceBoundary | ความเงียบรอยต่อ |
| --- | --- | --- |
| `".\n\n"` (ของเดิม) | 1 อันต่อ card | 0.96-1.01 วิ |
| `"\n"` | 1 อันต่อ card | เท่ากันเป๊ะ |
| `". "` / `"."` / `", "` | ได้อันเดียวทั้งคลิป | 0.47 วิ |

สรุป: **ขึ้นบรรทัดใหม่** คือทั้งตัวจุด boundary และตัวที่ทำให้เงียบยาว (paragraph break)
ส่วนจุดไม่มีผลอะไรเลย. จังหวะหายใจปกติของเสียงนี้อยู่ที่ 0.12-0.53 วิ ดังนั้น 1.0 วิคือของแปลกปลอมจริง.
เอาตัวคั่นแบบอื่นไม่ได้ เพราะพอ boundary เหลืออันเดียว `narrate()` จะตีกลับแล้วหล่นไปทาง fallback
พูดทีละ card ซึ่งขาดกว่าเดิม.

**ที่แก้:**
- `render.tighten()` ตัดเสียงตาม boundary → เล็มหางเงียบเหลือ `JOIN_SILENCE` 0.30 วิ (`silenceremove`
  ต้อง `areverse` ครอบ เพราะมันทำงานกับหัวสตรีมอย่างเดียว) → ต่อกลับด้วย `concat_audio()` แบบ
  re-encode PCM (ถ้า `-c copy` mp3 จะลากส่วน padding ของ encoder เข้ามาที่รอยต่อ = เงียบกลับมาใหม่)
  แล้ววัด start ใหม่จากไฟล์ที่เล็มแล้ว ไม่เชื่อ offset ของ endpoint (มันยาวเกินจริง)
  - ⚠️ ต้อง seek ฝั่ง **input** (`-ss` ก่อน `-i`) เพราะ `-ss/-to` ฝั่ง output ทำงานหลัง filter chain
    ที่ `areverse` สลับ timestamp ไปแล้ว → ตัดไม่โดน เงียบสนิท ไม่ error (เสียเวลาไปหนึ่งรอบ)
  - วัดหลังแก้: รอยต่อ 0.92/0.87/0.90 → 0.39/0.43/0.42 วิ, คลิป 23.35 → 21.36 วิ
- การ์ดมี narration 2 ชุด: `narration` (คำอังกฤษคงไว้ → ขึ้นซับ) กับ `spoken` (ทับศัพท์ไทยล้วน →
  ให้เสียงอ่าน). `validate()` ตีกลับถ้า `spoken` มีอักษรละติน (retry loop ของ `generate()` แก้เอง).
  โมเดลเมินกฎทับศัพท์ในพรอมป์มาตลอด — คลิปนั้นเหลือ "Short Vertical Drama", "cliffhanger",
  "Netflix" ในบทพูด ซึ่งคือต้นเหตุที่พูดรัว/ไม่ชัด (เสียงสลับไปสำเนียงอังกฤษกลางประโยค)
- เทสต์: `test_card_joins_lose_their_dead_air` (tone-silence-tone ยืนยันว่าเงียบเหลือ 0.30 และ
  จำนวนช่วงพูดไม่หาย), `latin-in-spoken` / `missing-spoken` ใน parametrize เดิม

**ที่ไม่ได้แก้:** `TTS_RATE` ยัง `+10%` เท่าเดิม (ทดสอบ +12% ลดรอยต่อได้แค่ 1.01→0.90 เทียบกับ
0.40 ที่ได้จาก tighten — ปล่อยไว้เป็นปุ่มให้คนหมุนเอง)

## 2026-08-27 (2) — ออกแบบ learning loop: สัมภาษณ์ + เอกสาร ยังไม่แตะโค้ด

**โจทย์:** อยากให้ระบบเรียนรู้จากยอดวิว/ไลค์/จุดที่คนหนี แล้วแนะนำคลิปถัดไป พร้อมทำ
experiment เพื่อไม่ให้ติดอยู่กับอดีตตัวเอง (เผื่ออนาคตต่อยอดไปคลิปยาว)

**วัดของจริงก่อนออกแบบ** (Data API + Analytics API):
- 9 คลิป อัปภายใน 19 ชม. · views 182/7/5/3/3/3/2/1/0 · รวม 206 · **มัธยฐาน 3**
- likes 5 อันทั้งหมดอยู่บนคลิปเดียว และคลิปนั้นคือ "การเงิน" ซึ่งอยู่นอกบรีฟ DevOps/AI
- `analytics.performance()` คืน `[]` — ยังไม่มีแถวระดับวิดีโอเลย
- ช่องนี้**ไม่ใช่ช่องใหม่**: 197 วิดีโอ, 1,396 views สะสม, 8 subs — 9 คลิปของบอทเป็นส่วนน้อย
- traffic ตั้งแต่ 1 ส.ค.: `SHORTS` 382, `YT_CHANNEL` 48, `YT_SEARCH` 8, อื่นๆ ~20 —
  **ทั้งหมดเป็นของวิดีโอเก่าที่คนทำเอง** ไม่มีคลิปบอทโผล่ใน top-videos เลย. คลิปเก่าพวกนั้น
  retention 44-86% = มี baseline ให้เทียบ (แต่คนละฟอร์แมต ห้ามเอาไปเป็นตัวอย่างให้บอทเลียนแบบ)
- endpoint รับ `audienceWatchRatio`/`relativeRetentionPerformance` (200, schema ถูก, rows ว่าง)

**ข้อสรุปที่ตกลงกัน:** ระบบ**บันทึกทุกอย่างแต่ห้ามสรุป**จนกว่าจะผ่าน Gate
(10 คลิป + 300 views ต่อ Variant, 30 คลิปรวม). ปิด `winning_examples()` ก่อน เพราะตอนนี้
มันป้อน top-3 จากตัวอย่าง ~3 views เข้าพรอมป์ทุกครั้งอยู่แล้ว. การทดลองเป็น between-clip
สุ่มต่อคลิป (ไม่ใช่ A/B/A/B เพราะผูกกับวัน/เวลาโพสต์ และไม่ใช่ bandit เพราะจะล็อกผู้ชนะปลอม).
บันทึก Script ที่**ไม่ได้อัป**ด้วย ไม่งั้นการที่คนทิ้งคลิปห่วยจะทำให้ variant แย่ดูดีเท่าตัวดี.
วัดที่ **วันที่ 7** เสมอ. เอกสาร: `docs/adr/0004`, ศัพท์ใน root `CONTEXT.md`,
แผน 6 ขั้นที่ `.notes/plan-learning-loop.md`. แก้ถ้อยคำ ADR 0002 (เดิมอ้างว่า "ไม่มี scheduler")

**ยังไม่ยืนยัน:** Shorts มีเส้น retention ต่อวินาทีผ่าน API ไหม — rows ว่างตอนนี้ตีความได้
ทั้ง "ยังไม่ประมวลผล" และ "ไม่รองรับ" → แผนข้อ 4 คือไปเช็คก่อนสร้าง ไม่สร้างบนสมมติฐาน

## 2026-08-27 (3) — learning loop ขั้น 1-2: Manifest + ปิดการเรียนจากเสียงรบกวน

- `app/manifest.py` — 1 ไฟล์ต่อ Topic ที่ `/data/clips/<id>.json` เก็บ draft **ทุกรอบ**
  (revision ต่อท้าย ไม่ทับ), outcome (`rendered`/`discarded`/`render_failed`),
  `published`+`video_id`, และ `render` details. เขียนแม้กดทิ้ง — เพราะถ้าเก็บเฉพาะตัวที่รอด
  สายตาคน variant ที่เขียนห่วยจะดูดีเท่าตัวที่เขียนดี (ADR 0004). เขียนไม่ได้ = log แล้วไปต่อ
  ห้ามล้ม render
  - id ใช้ **มิลลิวินาที** ไม่ใช่วินาที — เทสต์จับได้ว่า 2 manifest ในวินาทีเดียวกันทับกันเงียบๆ
- `render.build()` คืน `(clip, details)` — voice/rate/pitch/`JOIN_SILENCE`/bgm/ความยาว/
  start+seconds+มี footage ไหมต่อ card. workdir ถูกลบทุกครั้ง อะไรไม่ส่งกลับตรงนี้คือหายถาวร
- `analytics.gate_note()` + `winning_examples()` คืน `[]` จนกว่าจะครบ 30 คลิป และ `/stats`
  ขึ้นคำเตือนว่ายังห้ามใช้ตัดสินใจ (ยืนยันบนเครื่องจริง: "มี 9/30 คลิป")
- **บั๊กเดิมที่เจอระหว่างทาง**: `do_render()` เคลียร์ `state["topic"]` ใน `finally` ก่อนที่ปุ่ม
  upload จะทำงาน → `history.record()` บันทึก topic เป็น `""` มาตลอด (ยืนยัน: ทั้ง 9 คลิปว่าง).
  ย้ายไปเคลียร์หลังอัปเสร็จแทน
- **บั๊กที่สองที่เจอตอนรีวิว**: ปุ่ม upload อยู่ยาวข้าม Topic — ถ้า render A แล้วส่งหัวข้อ B
  ก่อนกดอัป A, `do_upload()` จะอ่าน `state["clip_id"]` ที่กลายเป็นของ B ไปแล้ว →
  Manifest B โดนประทับ `video_id` ของ A ส่วน A ค้างเป็น `published: false`. แก้ด้วยการ
  snapshot `last_clip_id`/`last_topic` ตอน `deliver()` (แพตเทิร์นเดียวกับ `last_clip`/
  `last_script` ที่มีอยู่แล้วด้วยเหตุผลเดียวกัน) มีเทสต์ไล่ผ่าน state machine จริงคุมไว้
- deploy + `pytest` ในอิมเมจจริง: **55 passed** · ยิง `render.build()` จริงยืนยัน details
  ที่คืนกลับมา (`bgm`, `rate: +10%`, start/seconds ต่อ card)

## 2026-08-27 (4) — learning loop ขั้น 3: snapshot รายวัน + backfill

- `app/snapshots.py` — ดึง views/likes/shares/comments/subs/percent/seconds/minutes ของคลิป
  ที่อัปแล้วอายุ 0-30 วัน เขียน snapshot ลง manifest วันละครั้งหลัง `SNAPSHOT_HOUR` (default 10)
  - **ขี่ poll loop ไม่ใช้ scheduler thread** — `getUpdates` ตื่นทุก 30 วิอยู่แล้ว ไม่ต้องเพิ่ม
    dependency ไม่เปิดพอร์ต (ADR 0002 ยังยืน, ADR 0004 อธิบายไว้)
  - `add_snapshot()` ใช้ **วันที่เป็นคีย์** รันซ้ำวันเดียวกันทับของเดิม ไม่นับซ้ำ
  - `manifest.day7()` = snapshot แรกที่อายุ ≥7 วัน — ตัวเลขทางการของ Experiment
  - `/snapshot` สั่งมือได้
- `app/backfill.py` — กู้ manifest ของ 9 คลิปที่อัปก่อนมี manifest จาก `.txt`/`.srt` ใน `/output`
  (title + ขอบเขต card รอด, ที่เหลือตายไปกับ workdir) ติดธง `reconstructed: true`
  รันตอน startup, idempotent
- **ยืนยันบนเครื่องจริง**: backfill สร้าง 9 manifest (5-7 card ต่อคลิป ความยาว 27-45 วิ),
  snapshot job รัน `wanted 9` ยิง API ผ่าน (200) แต่ `rows []` — YouTube ยังไม่ประมวลผลระดับ
  วิดีโอ จะทยอยเข้ามาเองในไม่กี่วัน
- `pytest` ในอิมเมจที่ deploy: **61 passed**

**รีวิวจับเพิ่ม 3 จุด (แก้แล้วทั้งหมด):**
- ยืนยัน field mapping ของ `_rows()` กับข้อมูลจริง — ยิงคลิปเก่าที่รู้ค่าอยู่แล้ว
  (`v7ljwc_6_jM`) ได้ `[..., 361, 3, 0, 0, 1, 66.09, 13, 15]` = `row[1]` views,
  `row[6]` percent ตรงตามที่ index ไว้ (ก่อนหน้านี้ยังไม่เคยมีแถวจริงวิ่งผ่าน loop เลย)
- `list(wanted)[:MAX_VIDEOS]` เรียงจาก**เก่าไปใหม่** → พอผลิต 3 คลิป/วัน หน้าต่าง 30 วันจะมี
  ~90 คลิปชนเพดาน 50 แล้วคลิป**ใหม่สุด 40 อันจะเงียบหายไป** ซึ่งคือกลุ่มที่ยังขยับและยังไม่ได้
  เก็บ day-7. แก้เป็นเรียงจากใหม่ไปเก่า (50 อัน ≈ 16 วันที่ 3 คลิป/วัน ครอบ day-7 พอดี)
- `take_snapshots()` เดิม stamp `last_snapshot` เฉพาะตอนสำเร็จ → ถ้า refresh token ตาย
  (เคสที่ ADR 0001 เขียนไว้) `due()` จะจริงตลอด แล้วยิง token+Reports **ทุก 30 วิทั้งวัน**
  (~2,900 ครั้ง/วัน). ย้ายไป `finally` — เสียไปวันนึงไม่เป็นไรเพราะ `day7()` เอาอันแรกที่อายุ ≥7

## 2026-08-27 (5) — learning loop ขั้น 5: variant + experiment

- `app/experiment.py` — factor `hook` 2 variant (`shock_number` / `question`)
  - `assign()` สุ่มตอนเปิด Topic **ก่อนเขียนสคริปต์** เขียนลง manifest แล้ว**ไม่ re-roll**
    ตอนสั่งแก้ ไม่งั้นการที่คนสั่งเขียนใหม่จนพอใจ = เลือกผู้ชนะเงียบๆ
  - explore 1 ใน 3 (`EXPLORE_RATE`) ติดธง ไม่เข้าสมการใดๆ — ถ้าเอามารวมคือวัดการแหกแพตเทิร์น
  - เก็บ **ข้อความ clause แบบคำต่อคำ** ลง manifest เพราะพรอมป์หลักจะเปลี่ยนไปเรื่อยๆ
    ชื่อ variant เฉยๆ ไม่บอกว่าวันนั้นมันแปลว่าอะไร
  - `verdict()` ฟันธงต่อเมื่อ **ทั้งสอง arm ครบ 10 คลิป + 300 views** และ median ต่าง ≥5 จุด
    ไม่งั้นตอบ "สรุปไม่ได้" หรือ "เสมอ" — ใช้ **day-7 เท่านั้น** ไม่ใช่ค่าล่าสุด
  - `/experiment` รายงาน: จำนวนคลิป · อัตราทิ้ง · views · median day-7 ต่อ variant
- `script_gen.generate(style=...)` ต่อ clause เป็น system message เพิ่ม ไม่ยัดใน SYSTEM_PROMPT
- ยืนยันบนเครื่องจริง: `/experiment` ขึ้นคำเตือน gate ก่อนตัวเลข + ปฏิเสธฟันธง,
  สุ่ม 9 ครั้งได้ explore 2 ครั้ง variant กระจายทั้งสองฝั่ง
- `pytest` ในอิมเมจที่ deploy: **70 passed**

**รีวิวจับเพิ่ม 3 จุด (แก้แล้ว):**
- **manifest ที่ยังไม่เคยกลายเป็นคลิปถูกนับเป็นคลิป** — `manifest.start()` ตั้ง
  `outcome: "drafting"` แล้วถ้า `generate()` พัง main ไม่เคยแตะ manifest อีกเลย →
  `tally()` นับเข้า arm ทั้งที่ไม่มีสคริปต์ ทำให้ (ก) arm ผ่านเกณฑ์ 10 คลิปได้ด้วยของที่ไม่มีอยู่จริง
  (ข) อัตราทิ้งเพี้ยนกลับด้าน เพราะ failure ไปโป่งตัวหาร. แก้: นับเฉพาะ `rendered`/`discarded`,
  ที่เหลือเข้าช่อง `failed` แยก + main เขียน `outcome: "generate_failed"` ตอนเขียนสคริปต์ไม่สำเร็จ
  (เฉพาะตอนหัวข้อใหม่ ถ้าเป็นการสั่งแก้ต้องไม่แตะเพราะสคริปต์เดิมยังรอรีวิวอยู่)
- **id ชนกันได้จริง** — เทสต์ backfill idempotent จับได้ว่า `manifest.start()` 2 ครั้งใน
  มิลลิวินาทีเดียวกัน (backfill วนลูปถี่มาก) ได้ id เดียวกัน อันหลังทับอันแรกเงียบๆ
  แก้เป็นวนเพิ่ม suffix จนกว่าจะว่าง + เทสต์เปิด 20 อันรวดยืนยันไม่ชน
- `views` ในรายงานรวมจาก snapshot day-7 เท่านั้น คลิปอายุ <7 วันจะขึ้น 0 เสมอ →
  เปลี่ยนป้ายเป็น `views (day-7)` กันเข้าใจผิดว่า job พัง
- **เทสต์ที่ขาดไป**: เพิ่มตัวไล่ผ่าน state machine จริงว่าการ**สั่งแก้ไม่ re-roll variant**
  (บั๊ก 2 ตัวก่อนหน้าอยู่ตรง wiring แบบนี้ทั้งคู่ unit test มองไม่เห็น)
- `pytest` ในอิมเมจที่ deploy: **73 passed**

## 2026-08-27 (6) — learning loop ขั้น 4: เส้น retention + หาจุดที่คนหนี

**ตอบคำถามที่ค้างใน ADR 0004 ได้แล้ว: Shorts มีเส้น retention จริง**
- ยิงกับวิดีโอเก่าของช่องเองที่มีคนดูพอ: `v7ljwc_6_jM` (PT21S, 361 views) คืน **100 แถว**
  ของ `audienceWatchRatio`+`relativeRetentionPerformance` ต่อ `elapsedVideoTimeRatio` (ละเอียด 1%)
- อีก 2 คลิป (27 และ 12 views) คืน 0 แถว → **ประตูคือยอดวิว ไม่ใช่ฟอร์แมต** นี่คือเหตุผลที่
  ยิงกับคลิปบอทตอนแรกแล้วตอบไม่ได้ (ยังไม่มีใครดู)
- ทำไมต้องเก็บ card start ใน manifest: API ให้ค่ามาเป็น**สัดส่วนของคลิป** ต้องคูณความยาวจริง
  ถึงจะรู้ว่าวินาทีนั้นการ์ดไหนอยู่บนจอ

**ที่ทำ:** `app/retention.py` — ดึงเส้น, หา cliff (ชันกว่า step ปกติของคลิปนั้น 2 เท่า **และ**
อย่างน้อย 5% ของความสูงเส้น), รวม bucket ที่ติดกันเป็น cliff เดียว, map กลับเป็น card,
วาด PNG ด้วย Pillow (มีอยู่แล้ว ไม่เพิ่ม dep) ส่งเข้า Telegram ด้วย `sendPhoto`. `/retention`

**หลุมที่เจอตอนทดสอบกับของจริง:**
- เกณฑ์แรกใช้ median ของ "ช่วงที่ตกเท่านั้น" → คลิปที่มี cliff เดียวจะถูกเทียบกับตัวเอง
  แล้วไม่มีวันเข้าเกณฑ์ (เทสต์จับได้) แก้เป็น median ของทุก step + พื้นฐานขั้นต่ำ
- cliff เดียวกินหลาย bucket → ป้ายบนกราฟทับกันจนอ่านเป็น "90007" แก้ด้วยการรวม cluster
- เดิม `fetch()` เปิด client เอง → เดินหาทีละคลิปกลายเป็น refresh token ทุกคลิป
  แก้เป็นรับ client มาใช้ร่วม + จำกัดที่ 10 คลิปล่าสุด
- Reports API ตอบ **500** รายคลิปเป็นครั้งคราว เดิมทำให้ทั้งคำสั่งพังพร้อม JSON ดิบยาวเหยียด
  → ถือเป็น "คลิปนี้ยังไม่มีเส้น" แล้วเดินต่อ
- `pytest` ในอิมเมจที่ deploy: **78 passed** + วาดกราฟจากข้อมูลจริงแล้วเปิดดูด้วยตา

**รีวิวจับเพิ่ม (แก้แล้ว):** `render.build()` คืน card details ที่มีแต่ `start/seconds/footage`
ไม่มี `narration` → `/retention` ของคลิปใหม่ทุกอันจะขึ้น "card 2 — " ว่างเปล่า (คลิปเก่าที่ backfill
มาจาก srt กลับมีข้อความ) = ฟีเจอร์นี้จะใช้ไม่ได้กับคลิปที่สนใจจริงๆ. ใส่ narration เข้าไปใน details
ยืนยันด้วยการรัน `build()` จริง. เพิ่มเทสต์ว่าคำสั่ง (`/retention` ฯลฯ) ที่พิมพ์ตอนสคริปต์รอรีวิว
ต้องไม่ถูกส่งเป็น feedback ให้โมเดล — **79 passed**

## 2026-08-27 (7) — /help

เพิ่ม `/help` (และ `/start` เป็น alias) อธิบาย `/stats` `/snapshot` `/experiment` `/retention`
เป็นภาษาไทย พร้อมบอกเหตุผลสั้นๆ ว่าทำไมถึงเรียงตาม % ไม่ใช่ยอดวิว, ทำไมใช้ตัวเลขวันที่ 7,
ทำไมมีคลิป "ลองของใหม่" 1 ใน 3 และทำไมบางคลิปไม่มีกราฟ retention
- **ไม่ใช้ `parse_mode`** — legacy Markdown ของ Telegram ไม่มี `**` และจะตอบ 400 ทำให้
  หน้า help เข้าไม่ถึงเลย ตัดสัญลักษณ์ออกให้เป็น plain text แทน
- เทสต์ไล่อ่าน `main.py` หาทุก `text.startswith("/...")` แล้วเช็คว่ามีอธิบายใน `HELP` ครบ —
  เพิ่มคำสั่งใหม่แล้วลืมเขียน help จะเทสต์แดงทันที
- **80 passed**

## 2026-08-27 (8) — /trends + ปลดล็อกหัวข้อ

**ที่ตรวจมาก่อนตัดสินใจ** (ยิงจากในคอนเทนเนอร์จริง):
- Google Trends **ใช้ได้** — endpoint เก่า `dailytrends` ตายแล้ว (404) ตัวที่มาแทนคือ
  `https://trends.google.com/trending/rss?geo=TH` ตอบ 200 พร้อม `approx_traffic` + หัวข้อข่าว
- YouTube `chart=mostPopular&regionCode=TH` ใช้ได้ + ดึงชื่อหมวดภาษาไทยได้ 14 หมวด
- HN Algolia 200, GitHub search 200, **Reddit 403**
- ค้น YouTube ไทยสาย DevOps: `devops ไทย` = **0 ผลลัพธ์ใน 30 วัน**, `kubernetes สอน` = 1 คลิป
  123 views → **นิชที่ล็อกไว้ไม่มีคนดู** ล็อกต่อ = Gate ไม่มีวันถึง → ปลดล็อกหัวข้อ (แก้ ADR 0004)

**ที่ลง:** `app/trends.py` (2 แหล่ง, แหล่งไหนพังก็ข้าม ไม่ล้ม) + `script.suggest_topics()`
+ `/trends` (ส่งของดิบมาด้วยเสมอ เพื่อจับได้เวลาโมเดลมั่ว) + `trend_origin()` ติดป้ายใน manifest
ว่าหัวข้อนี้มาจาก trend ไหน (spike/evergreen/หมวด) + `category` เป็นฟิลด์บังคับใน Script

**เรื่องที่ต้องบอก: Q1 ที่แนะนำไว้ (สลับ factor เป็น `category`) ทำไม่ได้จริง** — คนเลือกหัวข้อเอง
การสุ่มหมวดจะถูก override ทันที ซึ่งการสุ่มคือสิ่งเดียวที่ทำให้เป็นการทดลอง →
ทำเป็น `by_category()` อ่านแบบ**สังเกตการณ์** ติดป้ายไว้ในรายงานว่าไม่ใช่การทดลอง
factor ที่สุ่มจริงยังเป็น `hook` เหมือนเดิม

**กันบอทแต่งเรื่องคนจริง:** ตัดหมวด YouTube 25 (ข่าว/การเมือง) กับ 17 (กีฬา) ทิ้ง + พรอมป์ห้าม
หัวข้อทรงข่าวลือ. **ทดสอบจริงรอบแรกโมเดลเสนอ "โทบี้ แม็กไกวร์กลับมาจริงไหม"** — เข้าข่ายพอดี
เลยเติมกฎห้ามคาดเดาเรื่องคนจริงพร้อมตัวอย่าง รอบสองสะอาด (ชิป M6 / Witcher 3 Remastered /
ขีปนาวุธ F-35 / ระบบ UCL 36 ทีม / ซีรีส์ข่มขลัง) และ "นายกเฮง" กับ "ไทย VS เกาหลีใต้" ถูกทิ้งเอง
- **83 passed**

**รีวิวจับเพิ่ม (แก้แล้ว):**
- `category` เป็นฟิลด์บังคับใน `validate()` แต่**ยังไม่เคยยิง `generate()` จริงหลังเพิ่ม** —
  ถ้าโมเดลไม่ใส่มาจะเผา retry แล้วเสียสคริปต์ทั้งอัน (รีโปนี้มี commit "stop losing scripts"
  มาแล้ว). ยิงจริง 3 หัวข้อ: ได้ `'เทค'`, `'สุขภาพ'`, `'สุขภาพ'` ครบตั้งแต่รอบแรก ไม่มี retry
- **เอกสารเคลมเกินโค้ด**: เขียนไว้ว่ากรอง 2 ชั้น แต่ฝั่ง Google Trends **ไม่มีฟิลด์หมวด**
  เลยไม่ได้กรองอะไรเลย — `นายกเฮง` กับแมตช์วอลเลย์บอลเข้าไปถึงโมเดล (โมเดลตัดเอง)
  แก้ถ้อยคำใน ADR + README ให้ตรง: ฝั่งนั้นมีชั้นเดียว คือพรอมป์ + คนเลือก
  ซึ่งคือเหตุผลที่ต้องพิมพ์ของดิบออกมาเสมอ
- `state["suggested"]` ไม่เคยถูกล้างและอยู่ใน `state.json` ข้ามรีสตาร์ท → อีกเดือนหนึ่งหัวข้อที่
  บังเอิญขึ้นต้นเหมือนกัน 16 ตัวอักษรจะถูกเครดิตให้ trend เก่า = ทำลายฟิลด์เดียวที่มีไว้ตอบว่า
  "หัวข้อจาก trend ดีกว่าไหม" → ใส่ `suggested_at` + อายุ 2 วัน
- `BLOCKED_CATEGORIES` ไม่มีเทสต์ทั้งที่ ADR เรียกว่าเรื่องความเสี่ยง → แยกเป็น `trends.keep()`
  แล้วเทสต์ตรงๆ
- **85 passed**

## 2026-08-27 (9) — "mimo ไม่ตอบภายใน 240 วินาที" — วัดจริงแล้วแก้

**อาการ:** หัวข้อ F-35 พังติดกัน 3 ครั้ง (14:41, 15:22, 15:48) รอบละ 8 นาที

**ไม่ใช่บั๊กเรา และไม่ใช่ mimo ล่ม** — วัด 5 ครั้งจากในคอนเทนเนอร์:

| เวลา | completion tokens |
| --- | --- |
| 93s | 3,092 |
| 112s | 4,016 |
| 197s | 7,010 |
| 207s | 5,415 |
| **347s** | **10,585** |

**เวลาแปรตามจำนวน token ที่โมเดลคิด ~30 tokens/วินาที ไม่ได้ค้างมั่ว** เพดาน 240 วิ
ตัดรอบที่คิดยาวทิ้ง แล้ว retry อีกรอบ = เงียบ 8 นาทีแล้วได้ error

**ทางที่ลองแล้วทิ้ง — streaming + idle timeout**: อ่านคำตอบเดียวกันแบบ stream ใช้ **400 วิ**
เทียบกับ **137 วิ** แบบไม่ stream. idle detection ที่ได้มาไม่คุ้มเลยเพราะ endpoint นี้
ไม่เคยเงียบ มันคิดอยู่ (deploy ไปแล้วรอบหนึ่ง เห็นรอบจริงยาวเกิน 12 นาที เลยถอยกลับ)

**ที่ลงจริง:**
- เพดานรวม 600 วิ (`MIMO_TIMEOUT_SECONDS`) และ **แชร์ข้ามความพยายามทั้ง 2 ครั้ง** ไม่ใช่ครั้งละ 600
  → timeout จึงไม่ถูก retry (หมด budget ไปแล้วโดยนิยาม) ส่วนสคริปต์ผิดกติกายัง retry ได้
- **ย้าย make_script / do_render / do_upload / on_trends ออกจาก poll loop** (`spawn()`)
  บอทตอบคำสั่งอื่นได้ระหว่างรอ + รับงานทีละชิ้น (mode `writing`/`rendering` กันชนกัน)
  ก่อนหน้านี้ระหว่าง render บอทเงียบสนิททั้งตัว
- crash กลางทางตอน `writing` รีเซ็ต state เหมือนกรณี `rendering`

**พิสูจน์:** หัวข้อเดิมที่พังซ้ำ 3 ครั้ง ตอนนี้ **OK 283 วินาที · 6 cards** — เกินเพดานเก่า 240
แต่อยู่ใต้ 600 · `pytest` ในอิมเมจที่ deploy: **85 passed**

## 2026-08-27 (10) — mimo ค้างเป็นช่วงๆ ไม่ใช่ "คิดนาน" อย่างเดียว

รอบ 19:25 พังอีกที่ 600 วิ. log บอกชัด: **`200 OK` มาที่ 19:25:45 แล้วเงียบยาว 10 นาที**
= header มาแล้วแต่ body ไม่มา ซึ่งคนละอาการกับ "คิดนาน" ที่วัดไว้ตอนแรก (93-347 วิ)

**ไล่ทดสอบต่อ:**
- คำขอเล็ก (`max_tokens=20`) ตอบใน 9-26 วิ, `models.list()` ตอบทันที → endpoint ไม่ได้ล่ม
  (หมายเหตุ: `max_tokens` เล็ก ได้ `content=''` เพราะ reasoning tokens กินโควตาหมดก่อน
  → **ห้ามใช้ max_tokens คุมเวลา**)
- ยิงหัวข้อเดิมพร้อม hedge แล้ว **ค้างทั้งคู่** จนครบ 600 วิ
- อีก 2 ชั่วโมงต่อมา หัวข้อเดิมเป๊ะ: `mimo-v2.5` **149 วิ**, `mimo-v2.5-pro` **137 วิ**
→ เป็น **tail latency เป็นช่วงๆ ของฝั่ง mimo** ไม่ใช่พรอมป์เรา ไม่ใช่หัวข้อ

**ที่ลง:** hedge — ครบ `HEDGE_AFTER` 240 วิแล้วยิงคำขอที่สองคู่ไปเลย ใครตอบก่อนใช้คนนั้น
และ**คำขอที่สองยิงไปที่ `mimo-v2.5` (`MIMO_FALLBACK_MODEL`) ไม่ใช่ pro ตัวเดิม** เพราะทดสอบแล้วว่า
ยิง pro ซ้ำสองครั้งค้างพร้อมกันทั้งคู่ (episode เดียวกัน) ส่วนตัวเล็กเขียนสคริปต์เดียวกันได้ใน 149 วิ

**88 passed** ในอิมเมจที่ deploy

## 2026-08-28 (1) — ขีดกลางใน spoken = เงียบ 1 วิ กลางประโยค

**อาการ:** คลิปล่าสุดพูดว่า "เอฟ-35" แล้วหยุดเงียบราว 1 วินาทีตรงขีด ฟังเป็นสองคำแยกกัน
ทั้งที่ควรอ่านติดกันเป็น "เอฟสามสิบห้า"

**สาเหตุ:** `validate()` กันเฉพาะอักษรละตินใน `spoken` (`LATIN = [A-Za-z]+`) ขีดกลางกับตัวเลข
ผ่านฉลุย พอส่งเข้า edge-tts มันอ่านขีดกลางเป็นจังหวะหยุด ไม่ใช่ส่วนหนึ่งของคำ

**ที่ลง:**
- `render._speakable()` ตัดขีดกลางทุกแบบ (`-`, U+2010..U+2015) พร้อมช่องว่างรอบๆ ทิ้งก่อนส่ง TTS
  แก้ที่นี่ที่เดียวครอบทั้งสองทาง — `narrate()` (ยิงทีเดียวทั้งคลิป) และ `speak()` (fallback รายการ์ด)
  ล้วนผ่าน `_tts_text()` → `_speakable()`
- พรอมป์ห้ามใส่ขีดกลางใน `spoken` เพิ่มตัวอย่าง F-35 → เอฟสามสิบห้า, GPT-4 → จีพีทีโฟร์

ไม่เพิ่มกฎใน `validate()` เพราะตีกลับทั้งสคริปต์เพื่ออักขระตัวเดียวคือเสียเวลารอ mimo อีกรอบ
ทั้งที่ล้างเองได้ตอนอ่าน (ซับบนจอยังใช้ `narration` ต้นฉบับ ขีดกลางบนจอยังอยู่ครบ)

## 2026-08-28 (2) เลือกหัวข้อจากลิสต์ /trends ด้วยปุ่ม

**ที่มา:** ลิสต์จาก `/trends` บอกให้ "พิมพ์หัวข้อที่ชอบกลับมา" ซึ่งแปลว่าต้องพิมพ์
ประโยคไทยยาวๆ ใหม่ทั้งอัน

**ที่ลง:** ข้อความหัวข้อที่น่าทำแนบ inline keyboard ปุ่มเลข 1..n (`topics_keyboard()`)
กดแล้วเข้า `on_pick()` ยิง `make_script()` ด้วย **ข้อความหัวข้อคำต่อคำ** — `trend_origin()`
จึงยัง match ได้ ต้นทาง trend ไม่หาย พิมพ์เองยังใช้ได้เหมือนเดิม

**จุดที่ต้องระวัง (ทำแล้ว):**
- `callback_data` = `pick:<suggested_at>:<index>` — ลำพัง index ไม่มีความหมาย
  สั่ง `/trends` สองรอบแล้วกดปุ่มของข้อความเก่า index จะชี้เข้าลิสต์ใหม่ = เขียนหัวข้อที่
  ไม่มีใครเลือก. `picked()` เทียบ timestamp กับ `state["suggested_at"]` ไม่ตรง = ตีกลับ
  ("ลิสต์นี้เก่าแล้ว") ขนาดยังไม่ถึงเพดาน 64 ไบต์ของ Telegram
- กดตอน `mode == "review"` = ปฏิเสธ ให้กด 🗑 ก่อน ไม่งั้นสคริปต์ที่ค้างจะถูกทิ้งโดยไม่มี
  `outcome` ค้างเป็น record เปล่าใน manifest
- กดตอน busy = ตอบเหมือน path ข้อความ
- `on_callback` เช็ค prefix `pick:` **ก่อน** guard เดิม (guard นั้นตัดทุก callback ที่
  ไม่ใช่ upload เมื่อ mode ไม่ใช่ review — pick มาตอน idle จะโดนกลืนเงียบ)

**เทส:** เพิ่ม 2 เคส (ปุ่มของลิสต์เก่าโดนตีกลับ / หัวข้อที่กดยังได้ trend origin)
`84 passed, 7 failed` บน macOS — 7 เคสที่ fail คือ Raqm ไม่มีในเครื่อง (ADR 0003)
ไม่เกี่ยวกับงานนี้ ในอิมเมจผ่านหมด. `picked()` ใช้เพดานอายุ `SUGGESTION_LIFETIME`
ตัวเดียวกับ `trend_origin()` — เกินแล้วปุ่มตีกลับ ไม่ใช่เขียนคลิปที่ไม่มีช่อง trend

## 2026-08-29 — "เขียนสคริปต์ไม่สำเร็จ: mimo ไม่ตอบภายใน 600 วินาที" ที่ mimo ไม่ได้พัง

**อาการ:** 07:45 กดเลือกหัวข้อจากลิสต์ `/trends` → 07:55 บอทตอบ "mimo ไม่ตอบภายใน 600 วินาที"

**ของจริงจาก log (`docker logs shorts-factory | grep -v api.telegram.org`):**

```
07:49:05 WARNING mimo-v2.5-pro ยังไม่ตอบใน 240 วินาที ยิงคำขอสำรอง...
07:54:48 WARNING mimo-v2.5-pro ยังไม่ตอบใน 240 วินาที ยิงคำขอสำรอง...
07:55:05 ERROR   mimo ไม่ตอบภายใน 600 วินาที
```

hedge warning **สองครั้ง = `_say()` ถูกเรียกสองครั้ง = รอบแรกได้คำตอบกลับมาแล้ว**
(timeout ไม่มีวัน retry ได้ เพราะ budget แชร์กัน — หมดเวลาแปลว่าใช้ครบ 600 แล้ว
`left < MIN_ATTEMPT` แล้ว break). ไล่เวลา: รอบแรกยิง 07:45:05 hedge +240 = 07:49:05,
คำตอบมา 07:50:48 (343 วิ) → `validate()` ตีกลับ → รอบสองเริ่ม 07:50:48 เหลือ 257 วิ
hedge +240 = 07:54:48 เหลือ slice 17 วิ → หมดเวลา 07:55:05 ตรงเป๊ะทุกจุด

**สาเหตุจริง: สคริปต์รอบแรกผิดกติกา** ไม่ใช่ mimo พัง. ข้อความที่บอทส่งโกหกเพราะ
`last_error` ถูก timeout เขียนทับ และ branch `except ScriptError` ไม่ log อะไรเลย

**แก้ (`app/script.py`):**
- `except ScriptError` → `logger.warning` บอกว่า validate ตีกลับด้วยเหตุอะไร + ความยาว raw
- timeout ไม่ลบ error เดิมทิ้ง ต่อท้าย " — รอบก่อนหน้า: ..." แทน
- `once()` log **model / วินาที / completion_tokens / tokens ต่อวินาที** ตอนสำเร็จ —
  นี่คือตัวแยก "คิดนาน" ออกจาก "endpoint พัง": คิดปกติ ~30 tokens/วินาที ไม่ว่ายาวแค่ไหน
  ส่วนคำขอที่ค้างจะไม่ถึงบรรทัดนี้เลย ขณะที่ตัว hedge ตอบได้

**หมายเหตุ:** บรรทัด `HTTP Request: POST ... 200 OK` ของ mimo ขึ้นหลังยิง ~8 วินาที**ทุกครั้ง**
(httpx log ตอน header มาถึง) ใช้ตัดสินสุขภาพไม่ได้ ตัวแปรเดียวคือเวลาของ body

**ยังไม่ได้แก้ (ตั้งใจ):** รอบ retry ได้เศษเวลาเสมอ — รอบแรกตอบช้า (343 วิ) แล้วผิดกติกา
เหลือให้รอบสอง 257 วิ ซึ่งน้อยกว่าเวลาคิดจริงที่วัดได้สูงสุด. budget แชร์เป็นการตัดสินใจ
ที่จงใจ (`script.py` comment) ทางเลือกถ้าเจอบ่อย: ส่งรอบแก้ schema ไป `mimo-v2.5` ตรงๆ
(149 วิ พอดีกับเศษเวลา) เพราะแก้ JSON ให้ถูกกติกาไม่ต้องใช้ pro

**ยืนยันของจริงหลัง deploy:** `mimo-v2.5-pro ตอบใน 59 วินาที 4135 tokens (70 tokens/วินาที)`
— `usage.completion_tokens` มีจริงในคำตอบ non-streaming ของ mimo บรรทัดนี้ใช้ได้ไม่ใช่ 0 เปล่าๆ

**ตามด้วย (วันเดียวกัน):** รอบ retry นำด้วย `mimo-v2.5` แล้ว hedge กลับไป pro
(`_say(models=(first, hedge_to))`). เหตุผล: retry ได้แค่เศษ budget ที่รอบแรกเหลือไว้
ซึ่งอาจน้อยกว่าเวลาคิดของ pro (257 วิ เทียบ worst case 347 วิ) — แก้ JSON ให้ตรง schema
ที่เพิ่งบอกไปไม่ต้องใช้ pro แต่ "ทำให้จบในเศษเวลา" ต้องใช้ตัวเล็ก. hedge ยังสลับโมเดลเสมอ
ตามเหตุผลเดิม (hedge ที่ใช้ pool เดียวกันไม่ใช่ hedge)

## 2026-08-29 — validate() วัดพิกเซลแทนนับตัวอักษร

**อาการ:** สคริปต์เรื่อง "เตรียมรับมือน้ำท่วม" ตาย 8 นาทีหลังสั่ง ด้วย `card 3: บรรทัดยาว 37 ตัว เกิน 34` — manifest `20260829-170209-185.json` outcome `generate_failed` ไม่มี scripts เก็บไว้เลย

**เหตุ:** `HARD_MAX_CHARS_PER_LINE = 34` นับ "ตัวอักษร" ซึ่งเป็น proxy ที่ผิดสำหรับไทย — สระบน/ล่าง/วรรณยุกต์ไม่กินความกว้าง วัดของจริงจาก manifest ทั้งหมด (209 บรรทัดที่เคยผ่าน) บรรทัดที่กว้างที่สุด = **719px ที่ 33 ตัวอักษร** ขณะที่พื้นที่จริงมี 864px คือทิ้งสคริปต์ทั้งอันเพราะบรรทัดที่วาดได้สบาย

**แก้:** `script._too_wide(line)` โหลด Waree ที่ `render.MIN_TEXT_SIZE` (40px) แล้ววัด `getlength()` เทียบ `render.W - MARGIN*2` = **864px** — ไม่ใช่ 994px ของการ์ด gradient เพราะ path ที่แคบกว่าคือตอนวาดทับ footage (วาดที่เฟรม 1080 ไม่ใช่การ์ด overscan 1210) โหลดฟอนต์ไม่ได้ (นอก container) ถอยไปนับตัวอักษรเหมือนเดิม

- ข้อความ error บอก "ต้องตัดออกอีกราว N ตัว" เพราะข้อความนี้ถูกป้อนกลับเข้า retry รอบ 2 โมเดลวัดพิกเซลเองไม่ได้
- prompt ยังบอก `ห้ามเกิน 34` ไว้เหมือนเดิม เป็นแค่ guidance
- comment `render.py:39` ที่ผูกกับ 994px อัปเดตตาม

**ยืนยันบนเครื่องจริง:** `pytest tests -q` = **97 passed** (รันในอิมเมจ shorts-factory) และหลัง deploy `_too_wide("น้ำท่วมปีนี้มาเร็วกว่าที่คิดไว้มากๆ")` (35 ตัว) = 0, `"ก"*60` = 30

**ข้อจำกัดที่เจอระหว่างแก้ (ยังไม่แก้):** manifest ที่ `outcome=generate_failed` เก็บแค่ `error` ส่วน `scripts` เป็น `[]` — สคริปต์ที่ถูกตีกลับหายถาวร เลยเอาบรรทัด 37 ตัวของจริงมาเทสต์ไม่ได้ ต้องใช้บรรทัดไทยที่แต่งขึ้นแทน ถ้าจะวัดเคสถัดไปได้ต้องเก็บ draft ที่ validate ไม่ผ่านลง manifest ด้วย

## 2026-08-29 (2) — footage จาก Google Flow (คนเจนเอง)

**ที่มา:** user มี Google AI Pro แล้ว ถามว่าเอา Flow มาช่วยได้ไหม — ตรวจแล้ว **Flow credits กับ Gemini API billing เป็นคนละระบบ** subscription ไม่ให้ API access เลย และ Veo API คิดต่อวินาที (~$0.40/วิ Standard = ~$18/คลิป 45 วิ, Lite ~$0.03-0.05/วิ ยังแพงกว่า Pexels ที่ฟรี) → **ไม่ยิง API** ให้คนเจนเองในแอป Flow (Android มีแล้ว เจนเสร็จเด้ง noti, 50 free credits/วัน ทับกับ 1,000/เดือนของ Pro) เขียนเป็น `docs/adr/0005`

**ข้อจำกัดที่กำหนดดีไซน์:** ทุกอย่างต้องจบบนมือถือ (S26 Ultra) — ห้ามมีขั้นตอนที่ต้องเปิด NAS/SSH/เปลี่ยนชื่อไฟล์

**วิธีแมตช์ไฟล์กับ card (คำถามหลักของ user):** บอทส่ง prompt เป็นข้อความของตัวเอง (HTML `<pre>` = Telegram มีปุ่มก๊อป) แล้วคนตอบกลับ (reply) ข้อความนั้นพร้อมแนบ mp4 → `reply_to_message.message_id` คือตัวชี้ card แบบไม่ต้องเดา **ไม่ใช้ชื่อไฟล์/ลำดับ/คีย์เวิร์ด** เพราะไฟล์ที่ไปโผล่ผิด card = คลิปที่ render ผ่านสวยงามแต่เนื้อหาผิดเรื่อง

**สิ่งที่ทำ:**
- `script.flow_prompt(topic, card)` — ยิง mimo แยกตอนกดปุ่มเท่านั้น (budget 180 วิ) ไม่พ่วงในสคริปต์ เพราะสคริปต์คิด 90-350 วิอยู่แล้วและคลิปส่วนใหญ่ไม่ใช้ Flow. prompt บังคับ 9:16 / ห้ามมีตัวหนังสือในภาพ (การ์ดไทยวาดทับ) / ห้ามมีหน้าคนที่ระบุตัวตนได้ / กลางจอโล่ง
- `main`: ปุ่ม 🎨 บน review keyboard, `on_flow()` พักคลิปใน `state["parked"]` (รอด restart เพราะอยู่ใน state.json) แล้วบอทกลับเป็น idle จริงๆ — รับหัวข้อใหม่ได้ระหว่างรอ
- `on_footage()` รับ `video`/`document` ที่ `handle()` เมื่อก่อนทิ้งทั้งหมด → `getFile` + stream ลง `/output/footage/<clip_id>/c00.mp4` (บน `/volume1/shorts` รอด workdir ที่ถูกลบ)
- `render.build(..., supplied={0: path})` — card ที่มีไฟล์แล้วข้าม Pexels, `details.cards[].footage_source` = `flow`/`pexels`/`null` เก็บลง manifest ไว้ตอบทีหลังว่า hook จาก Flow ดันตัวเลขจริงไหม
- `auto_pick_due()` คืน False ตอนมีคลิปพัก (คนกำลังทำงานอยู่ = ข้ามรอบ ตามกฎเดิมของ deadline)
- หมดอายุ 24 ชม. (`FLOW_PARK_HOURS`) → `outcome=abandoned` ตรวจในลูป poll (ไม่มี scheduler ตาม ADR 0002) และ **pop ออกจาก state ในลูปก่อน spawn** ไม่งั้น sendMessage ช้าๆ ทำให้ tick ถัดไปยิงซ้ำ

**กันพลาดที่ใส่ไว้:** ไฟล์ >20MB ตอบว่าให้ส่งแบบวิดีโอธรรมดา (`getFile` ของ cloud API เพดาน 20MB) · reply ผิดข้อความ/ไม่ reply = ปฏิเสธ ไม่เดา · กด 🎨 ซ้ำตอนมีคลิปพัก = ปฏิเสธ (พักได้ทีละ 1) · กด render คลิปที่พักตอนมีสคริปต์ค้างรีวิว = ปฏิเสธ ไม่งั้นทับ `state["script"]` แล้ว manifest ของอันเก่าค้างไม่มี outcome · เขียน prompt ไม่สำเร็จ = สคริปต์เดิมกลับมาพร้อมปุ่ม

**ยืนยัน:** `pytest tests -q` ในอิมเมจจริง = **106 passed** (เพิ่ม 9 เทสต์: พัก/ปฏิเสธ reply ผิด/ไฟล์ใหญ่/ไฟล์เข้าที่/ส่งต่อ supplied ให้ renderer/กันทับสคริปต์รีวิว/หมดอายุ/auto-pick ยืนรอ)

**แก้ระหว่างรีวิว:** ตอนแรกย้ายเงื่อนไข "มีคลิปพัก = ไม่สุ่มทำเอง" เข้าไปใน `auto_pick_due()` ซึ่งอยู่**ก่อน**บรรทัดที่ pop `state["auto_pick"]` ทิ้ง ผลคือรอบที่ควร "ข้าม" กลายเป็น "ค้างไว้" แล้วไปยิงตอนคลิปที่พักจบ — ด้วยลิสต์ /trends จากเมื่อหลายชั่วโมงก่อน แก้เป็น `take_auto_pick(state)` ที่ pop ทิ้งเสมอแล้วค่อยตอบว่าให้ทำหรือไม่ (เทสต์เดิมผ่านเพราะบั๊กพอดี จึงเขียนใหม่ให้เช็คว่า `auto_pick` หายไปจริง)

**เจอระหว่างทาง (ไม่ได้แก้):** log ของ httpx พิมพ์ URL เต็มรวม bot token ลง `docker logs` — ใครอ่าน log ได้ = ได้ token ไปเลย ควรตั้ง `logging.getLogger("httpx").setLevel(WARNING)` หรือกรอง แต่คนละงานกับรอบนี้

## 2026-08-30 — storyboard prompt (Shorts 9:16 + คลิปยาว 16:9)

**โจทย์:** user อยากได้ prompt ไปวางใน ChatGPT ให้มันสร้างภาพ storyboard แล้วเอาภาพไปทำวิดีโอต่อเองใน Google Flow — เอาทั้งแบบ Shorts และคลิปยาว

**เส้นแบ่งที่ตัดสิน (`docs/adr/0006`):** บอทออกแค่ **ข้อความ prompt** ไม่ประกอบคลิปยาว — pipeline ทั้งเส้นคิดบนสมมติฐาน Shorts (validate 5-7 card / 40-50 วิ, การ์ด 1080x1920, TTS ก้อนเดียวตัดตาม SentenceBoundary, retention เทียบเส้น Shorts) ประกอบคลิปยาว = สแตกใหม่ทั้งอัน. ผ่อนกฎ ADR 0005 ข้อเดียว: storyboard มีตัวละครสมมติที่มีหน้าได้ (คนกำกับทุกขั้น ไม่มีอะไรอัปเอง) แต่ยังห้ามบุคคลจริง/คนดัง/แบรนด์จริง

**`app/storyboard.py` ใหม่ 2 เส้น:**
- `for_script(script)` — **ไม่ยิง LLM เลย** 1 card = 1 ฉาก, `SOUND` = `narration` คำต่อคำ (ให้ LLM เขียนใหม่ = ภาพหลุดจากคำพูดที่จะอัดทับ), เติมกฎ 9:16 + กลางจอโล่ง + ห้ามตัวหนังสือในภาพ
- `for_brief(brief)` — mimo คืน **JSON** (`overview`/`character`/`scenes[camera,scene,detail,sound,note]`) → `validate()` → เราประกอบข้อความเอง มี retry 1 ครั้งบอกว่าผิดอะไร (ให้โมเดลเขียนข้อความยาวเองแล้ววันหนึ่งมันลืมหัวข้อ SOUND โดยไม่มีใครรู้). ดีฟอลต์ 4 ฉาก 16:9 จำนวนฉาก/อัตราส่วนอ่านจากบรีฟภาษาคน ไม่มีแฟลกให้จำ

**`main`:** ปุ่ม 📋 บน review keyboard (**ไม่แตะ state เลย** สคริปต์ยังรีวิวอยู่ ปุ่มครบ กดซ้ำได้) · `/storyboard <บรีฟ>` รันด้วย `spawn()` · `send_prompt()` ส่งเป็น HTML `<pre>` (ปุ่มก๊อปบนมือถือ) เกิน 4096 ตัว **หล่นเป็นไฟล์ .txt ไม่ตัดเป็นหลายข้อความ** (ก๊อปทีละใบเรียงลำดับบนมือถือ = พลาดง่าย) · Shorts เก็บ prompt ลง manifest (`storyboard_prompt`) คลิปยาวไม่เก็บ (ไม่มี Clip ก็ไม่มี Manifest)

**ยืนยัน:** `pytest tests -q` ในอิมเมจจริง = **111 passed** (เพิ่ม 5: narration คำต่อคำ / ปุ่มไม่กินสคริปต์ / validate ครบทุกช่อง / prompt คลิปยาวมีตัวละคร+ฉากครบ / ยาวเกินไปเป็นไฟล์)

**ยืนยันเส้นคลิปยาวบนเครื่องจริง (30/08):** `/storyboard "โฆษณาบ้านเดี่ยว 10 ล้าน ... ตัวละครหญิงไทย 25 ปี 6 ฉาก"` → mimo ตอบใน **103 วินาที** ได้ **6 ฉากจริง** (บรีฟ override ดีฟอลต์ 4 ฉากได้) ทุกฉากมี SOUND ครบ prompt ยาว **6,323 ตัวอักษร** = เกิน 4096 → **เส้นส่งเป็นไฟล์คือเส้นปกติของคลิปยาว ไม่ใช่เคสหายาก** (ยิง sendDocument จริงแล้วผ่าน) จึงต้องมี `parse_mode=HTML` ใน caption ด้วย ไม่งั้นคนเห็น `<b>` ดิบๆ — แก้แล้วพร้อมเทสต์

## 2026-08-31 — storyboard เขียนใหม่: เลิกผ่าน ChatGPT ยิงเข้า Google Flow ตรงๆ

**ทำไมเปลี่ยน:** ของเมื่อวานออก prompt ไทยก้อนเดียวไปวางใน ChatGPT ให้มันวาดภาพ — user บอกผลไม่โอเค และไม่อยากผ่าน ChatGPT แล้ว. ตรวจเอกสาร Flow แล้ว: **Flow ไม่มีเมนูชื่อ storyboard** ของจริงคือ **Ingredients to Video** (แนบภาพอ้างอิงได้ 3 ภาพต่อ prompt) + **Frames to Video** + ต่อคลิปใน **Scenebuilder** (คลิปละ ~8-10 วิ) และ Flow มี image model ในตัว (Nano Banana Pro) → ไม่ต้องพึ่ง ChatGPT เลย

**สคีมาใหม่ (ตาม pattern ที่ user ให้):** `overview{title, mood_tone_progression, target_audience, master_character{...locked_prompt_tag}}` + `scenes[{camera, scene_description, visual_details, sound_verbatim, on_screen_text, scene_mood_note, image_gen_prompt, motion}]` — ฟิลด์ที่คนอ่านเป็นไทย ฟิลด์ที่เอาไปป้อนโมเดลภาพเป็นอังกฤษล้วน

**สิ่งที่บังคับด้วยโค้ดไม่ใช่ขอความร่วมมือ (`validate()`):**
- ทุกฉากต้องมี `locked_prompt_tag` **คำต่อคำ** ใน `image_gen_prompt` — ถอดความในฉากเดียว = หน้าคนละคนในฉากนั้น ซึ่งรู้ตัวตอนจ่าย credits ไปแล้ว
- `image_gen_prompt`/`motion` ห้ามมีอักษรไทย, ต้องระบุอัตราส่วน, ต้องมี `no text, no watermark, no UI, no split-screen`
- เส้น Shorts: จำนวนฉากต้องเท่าจำนวน card เป๊ะ
- `sound_verbatim`/`on_screen_text` **ไม่ตรวจแต่เขียนทับ** ด้วยของจริงจาก Script (`lock_to_script()`) — ตรวจแล้ว retry เสียเวลาเปล่า ทั้งที่เรารู้คำตอบอยู่แล้ว

**ที่เปลี่ยนไปจากดีไซน์เดิม:** เส้น Shorts **ยิง LLM แล้ว** (เดิมเป็นเทมเพลตล้วน 0 วินาที) เพราะ Script ไม่มี prompt อังกฤษให้เอามาเรียง · ส่งเป็น **N+2 ข้อความ** (overview + ตัวละคร + ฉากละใบ) ฉากละ 2 กล่องก๊อป (ภาพ / วิดีโอ = image prompt + motion) แทนก้อนเดียวยาวๆ · `manifest.storyboard` เก็บ JSON ทั้งก้อนแทน `storyboard_prompt` ที่เป็นข้อความ · เส้นส่งไฟล์ .txt ไม่ต้องใช้แล้ว (ข้อความยาวสุดที่วัดได้ 1,616 ตัว)

**ยืนยันบนเครื่องจริง:**
- `pytest tests -q` = **114 passed**
- `/storyboard` คลิปยาว: **56 วินาที 4 ฉาก** tag ตัวละครครบ prompt อังกฤษผ่าน validate ทุกข้อ
- เส้น Shorts (สคริปต์น้ำท่วม 5 card): **63 วินาที 5 ฉาก** `sound_verbatim` ตรงกับ narration ทุกฉาก ส่งเข้า Telegram จริง **7 ข้อความ** ข้อความยาวสุด 1,616 ตัว (ลิมิต 4096)
- ระวังตอนแก้ต่อ: `on_storyboard()` อ่าน `clip_id` **ก่อน** เรียกโมเดล เพราะคนเริ่มหัวข้อใหม่ระหว่างรอได้ (มีเทสต์คุม)

**สเตรสเทสต์ locked_prompt_tag (บนเครื่องจริง):** เช็คว่ากติกาที่เข้มสุดในโค้ด (บังคับให้ประโยคยาว ~200 ตัวอักษรโผล่คำต่อคำในทุกฉาก) ทำให้ต้อง retry บ่อยไหม — ยิงบรีฟ "สอนทำกาแฟดริป ... 6 ฉาก" 3 รอบ: **ผ่านหมด 3/3** (6 ฉากทุกรอบ, tag ยาว 184-207 ตัว, ครบทุกฉาก) log ไม่มีบรรทัด `ผิดกติกา` เลย = retry ไม่เคยถูกใช้จริง ถ้าวันหลังเจอ retry บ่อย ให้แก้ที่ validator (แมตช์ substring เด่นๆ ของ tag แทนทั้งประโยค) ไม่ใช่ไปแก้ prompt

## 2026-08-31 — `/say`: แก้เสียงอ่านคำที่โมเดลกับ edge-tts อ่านผิด

**อาการ:** คลิป `20260831-110635-875` (หัวข้อ "TH-AI Passport") เสียงอ่านออกมาเป็น
"ที เอ ไอ พาด" ดูใน manifest แล้ว `spoken` ที่โมเดลเขียนคือ `ทีเอไอพาสปอร์ต` —
มันสะกดทีละตัวอักษรตาม pattern ที่ prompt สอนไว้ (`AI → เอไอ`, `CPU → ซีพียู`)
โดยไม่รู้ว่า TH-AI เป็นการเล่นคำที่ต้องอ่านว่า "ไทย"

**ทำไมแก้ที่ prompt อย่างเดียวไม่พอ:** ปัญหามีสองชั้น ชั้นแรกเป็นของโมเดล
(แก้ด้วย prompt ได้บ้าง แต่บังคับไม่ได้ `validate()` ตรวจไม่ได้ว่าคำไหนเป็นการเล่นคำ)
ชั้นที่สองเป็นของ edge-tts เอง — คำไทยที่สะกดถูกอยู่แล้วบางคำมันก็ออกเสียงเพี้ยน
กดปุ่มเขียนใหม่ก็ได้ข้อความเดิมและเสียงเดิม ต้องมีการแทนที่แบบตายตัวตรงปาก TTS

**ที่ทำ:**
- `render.say_as()` / `render.say_set()` เก็บคำแทนที่ไว้ที่ `/data/say.json`
  คีย์เป็นภาษาไทย เพราะ `spoken` ไม่มีอักษรละตินอยู่แล้ว (validator กันไว้)
- แทนที่ใน `_tts_text()` เท่านั้น **ห้ามย้ายไปทำตอน join ใน `narrate()`** —
  `narrate()` เทียบ `heard.startswith(spoken[:10])` ถ้าสองฝั่งเป็นคนละเวอร์ชัน
  จะ misalign ทุก card แล้วเงียบๆ ถอยไปพูดทีละ card (prosody ขาด) โดยไม่มี error
  แทนที่คีย์ยาวก่อนสั้น กันคีย์สั้นกินคีย์ยาว
- คำสั่ง `/say <ผิด> = <ถูก>` (ไม่ใส่อะไร = ดูรายการ, ปล่อยฝั่งขวาว่าง = ลบ)
- `format_script()` โชว์บรรทัด 🗣 `spoken` เฉพาะ card ที่ต่างจาก `narration`
  เพื่อให้ก๊อปคำที่อ่านผิดจากมือถือได้ ไม่ต้อง SSH เข้าไปดู manifest
- prompt เพิ่ม 2 บรรทัด: คำเล่นคำให้ใช้คำอ่าน ไม่ใช่สะกดทีละตัว (TH-AI → ไทย)
- เทสต์: override เปิดอยู่แล้ว `narrate()` ต้องยัง align ได้ (mock boundary
  ให้สะท้อนข้อความหลังแทนที่) — เทสต์ที่เช็กแค่ `_tts_text()` จับ regression
  ตัวนี้ไม่ได้

**ยังไม่ได้ทำ:** ไม่ได้ย้อนไปแก้คลิปเก่า คลิป TH-AI ต้องสั่งทำใหม่ถึงจะได้เสียงถูก

## 2026-08-31 (2) — หัวข้อทรงผลแข่ง บอทไม่รับแล้ว

**อาการที่ user เจอ:** ส่งหัวข้อวอลเลย์บอล 3 แบบ (ไทยชนะจีนได้ไปโอลิมปิก /
U19 จีนแพ้ไทยเพราะอะไร / วิเคราะห์ผลไทย vs จีน) ได้สคริปต์ "แบบเดิมเป๊ะ" ทุกครั้ง

**หลักฐาน:** ดึงทุก manifest ที่หัวข้อมี "วอลเล" ได้ 6 คลิป 3 วัน โครงเดียวกันหมด —
ตัวเล็ก/เตี้ยกว่า → บอลเร็วบอลสั้น → เกมรับเหนียว → เสิร์ฟกดดัน → "ความสูงไม่ใช่ทุกอย่าง"
คลิป 08-30 20:24 กับ 08-31 08:16 ได้ **title ตรงกันทุกตัวอักษร** ทั้งที่หัวข้อคนละอัน

**สาเหตุ:** mimo ไม่ต่อเน็ต ไม่รู้ผลแข่ง + SYSTEM_PROMPT สั่งให้ถอยไปเล่า
"ความรู้ทั่วไปที่ตรวจสอบได้" เมื่อหัวข้อพาไปทางข่าว/ผลการแข่งขัน → เหลือบ่อความรู้บ่อเดียว
ตักกี่ครั้งก็ได้น้ำเดิม. `avoid` (title 30 อันล่าสุดที่อัป) **ไม่ได้พัง** — ตอน 08-31 08:16
title ของ 08-30 อยู่ในลิสต์ครบแล้วโมเดลก็ยังคืนอันเดิม เพราะสั่ง "หามุมใหม่" กับโมเดล
ที่มีมุมเดียวเป็นคำสั่งที่ทำตามไม่ได้. คลิปที่ variant=None 3 อันคือคลิป explore
(`เขียนออกนอกแพตเทิร์น`) — สั่งให้แหกแพตเทิร์นแล้วยังออกมาโครงเดิม ยืนยันว่าไม่ใช่เรื่อง
prompt variation

**ผลข้างเคียงที่เจอระหว่างตรวจ:** 2 คลิปที่อัปขึ้น YouTube ไปแล้วมีตัวเลขที่โมเดลแต่งเอง
("ลูกเซ็ตไทยเร็วกว่าญี่ปุ่น 0.3 วินาที", "จีนสูงเฉลี่ย 186 ไทย 175") ไม่มีแหล่งอ้างอิงสักตัว

**ที่ทำ (user เลือกข้อ 1 จาก 3 ทางเลือก):** `main.RESULT_TOPIC` regex จับหัวข้อทรงผลแข่ง
แล้วปฏิเสธพร้อมบอกเหตุผล + เสนอมุมที่เล่าได้ ไม่เขียนของกลวงให้
- ด่านอยู่ใน `make_script()` **ไม่ใช่ `on_text`** — ทางเข้าหัวข้อมี 3 ทาง (พิมพ์เอง /
  ปุ่มเลขจาก /trends / auto-pick) ทุกทางลงมาที่นี่หมด ด่านเดียวคุมครบ
- เช็ค **ก่อน** `manifest.start()` และก่อน `state.pop("auto_pick")` — หัวข้อที่ถูกปฏิเสธ
  ต้องไม่ทิ้ง manifest เปล่า ไม่กิน variant และไม่ล้ม auto-pick ที่ค้างอยู่ (มีเทสต์คุม)
- ไม่เช็คตอนแก้สคริปต์ (`previous is not None`) — นั่นคือคลิปที่เปิดไปแล้ว
- ทางออกฉุกเฉินกัน false positive: ใส่ `!` นำหน้าหัวข้อ = ข้ามด่าน (prefix ถูกตัดทิ้ง
  ก่อนส่งเข้าโมเดล มีเทสต์คุม)

**ไม่ได้ทำ:** ทางเลือกข้อ 2 (รับข้อมูลที่คนแปะมาแล้วห้ามโมเดลเติมตัวเลขเอง) — user
ตัดสินใจว่าช่องนี้ไม่ทำหัวข้อผลแข่ง. ไม่ได้ต่อ search API (คีย์ใหม่ + ค่าใช้จ่าย และยังต้อง
เชื่อว่าโมเดลไม่แต่งตัวเลขอยู่ดี). ไม่ได้แตะ `avoid` เพราะไม่ใช่ต้นตอ

## 2026-08-31 (3) — `/redo` + ด่านคำสั่งพิมพ์ผิด, และเรื่องเสียง /s/ ท้ายคำ

**คำถามจาก user:** "AI Pass" อ่านออกมาเป็น "เอ ไอ พาด" ทำไมไม่เป็น "พาส"

**คำตอบ (ไม่ใช่บั๊ก):** ภาษาไทยไม่มีเสียง /s/ ท้ายพยางค์ ตัวสะกดแม่กด (ส ษ ศ ซ ทร ช)
ออกเสียง /t/ ทั้งหมด — "พาส" อ่าน "พาด" ตามกฎ. manifest `20260831-133703-103` เขียน
`spoken` ว่า `เอไอพาสทีเอช` ซึ่งสะกดถูกตามหลักทับศัพท์แล้ว สะกดยังไงก็แก้ไม่ได้
**แก้ที่บันทึกไว้เมื่อเช้าด้วย:** เคสน `พาสปอร์ต → พาด` ไม่ใช่ edge-tts G2P เพี้ยน
เป็นกฎเดียวกันนี้ ("พาด-สะ-ปอด" คือคำอ่านไทยมาตรฐาน)

ทางออกมีแค่ 2 ทาง ทั้งคู่ผ่าน `/say` ไม่ต้อง deploy — ค่าฝั่งขวาของ `/say` ไม่ผ่าน
`validate()` จึงใส่ละตินได้ (`= เอไอ Pass ทีเอช`) หรือเติมสระให้ ส ไปเป็นพยัญชนะต้น
ของพยางค์ถัดไป (`= เอไอพาสะทีเอช`) ครอบคลุมทุกคำที่ลงท้ายเสียง s: Pass, Plus, News, Class

**`/redo`:** เดิมแก้ `/say` แล้วต้องส่งหัวข้อใหม่ = รอ mimo 2-5 นาที และได้สคริปต์คนละตัว
ทั้งที่คำไม่ได้ผิด เสียงต่างหากที่ผิด. `/redo` เอา `state["last_script"]` (ที่ `deliver()`
snapshot ไว้อยู่แล้วสำหรับปุ่มอัป YouTube) ใส่กลับเข้า state แล้วเรียก `do_render()` —
ไม่ยิง LLM เลย, `clip_id`/`topic` ใส่กลับจาก `last_*` ให้ลงใน manifest เดิม ไม่เปิดคลิปใหม่,
เพลงประกอบสุ่มใหม่ตามปกติ, คลิปที่อัป YouTube ไปแล้วไม่ถูกแทนที่

**ด่านคำสั่งพิมพ์ผิด:** user พิมพ์ `/redo` ตอนที่ยังไม่มีคำสั่งนี้ → ตกไปสาขา else ของ
`on_text()` กลายเป็น "หัวข้อ" ยิงเข้า mimo แล้วพังที่ `โมเดลไม่ได้ตอบเป็น JSON`
เคยเกิดมาแล้วกับ `/stat` (30/08 มี manifest ชื่อ `/stat` outcome rendered จริงๆ)
→ ข้อความที่ขึ้นต้นด้วย `/` และไม่ตรงคำสั่งไหน ตอบ "ไม่รู้จักคำสั่ง" ไม่ส่งเข้าโมเดล

เทสต์: `/redo` ต้องไม่แตะ `generate()` + ใส่ `clip_id` เดิมกลับ, `/redo` ตอนไม่มีคลิปล่าสุด,
`/stat` ต้องไม่ถึงโมเดล

## 2026-09-01 — URL ล้วนทำให้ mimo ตอบ prose แทน Script JSON

**อาการ:** ส่ง `https://marketeeronline.co/archives/484466` ใน Telegram แล้วรอเขียน
สคริปต์ ก่อนจบด้วย `เขียนสคริปต์ไม่สำเร็จ: โมเดลไม่ได้ตอบเป็น JSON`

**ต้นเหตุ:** Telegram แสดง title/description/image เป็น link preview ให้คนเห็น แต่ข้อมูล
preview นั้นไม่ได้อยู่ใน `message.text` ที่บอทอ่าน — `on_text()` ได้ URL ล้วนและส่งต่อเป็น
Topic. `RESULT_TOPIC` จับไม่ได้เพราะ URL ไม่มีคำว่า ชนะ/แพ้/ผลแข่ง และ mimo ไม่มี browser
ให้อ่านหน้าเว็บ จึงตอบคำอธิบาย/ขอข้อมูลเพิ่มเป็น prose; `_parse()` หา `{...}` ไม่เจอ
แล้ว retry ก็ได้รับ input เดิมจึงพังแบบเดิม

**แก้:** เพิ่ม `main.BARE_URL` และตรวจในประตูรวม `make_script()` ก่อน `manifest.start()`,
ก่อนสุ่ม Variant และก่อนลบ auto-pick. URL ล้วนถูกปฏิเสธทันทีพร้อมบอกว่าให้พิมพ์หัวข้อหรือ
พาดหัวมาด้วย; ข้อความที่มีหัวข้อและแปะ URL อ้างอิงต่อท้ายยังใช้ได้ตามปกติ

**Regression:** เพิ่มเทสต์ที่ยืนยันว่า URL ล้วนไม่ถึง `script_gen.generate()` และไม่เปลี่ยน
state/สร้างงานค้าง

## 2026-09-01 (2) — Dashboard read-only ที่ port 5069

**ที่ทำ:** เพิ่ม `app/dashboard.py` (FastAPI) + `docker-compose.yml` service
ใหม่ `shorts-factory-dashboard` (image เดียวกับบอท `command` ต่างกัน,
mount `/data:ro`, ไม่มี `env_file`) + `nginx` sidecar publish `5069:80` basic
auth จาก `.htpasswd`. สี่หน้า: `/` (ลิสต์คลิปทุกอันพร้อมตัวเลข day-7),
`/clip/{id}` (manifest เต็มรวม draft ที่กดทิ้ง), `/experiment` (สอง arm +
verdict), `/now` (state.json + say.json + upload ล่าสุด)

**ทำไม:** อยากดูสถานะคลิป/experiment/state จากเบราว์เซอร์แทนไล่ manifest JSON
เอง แต่ไม่อยากเพิ่ม credential ให้ process ที่ LAN เข้าถึงได้ — เลยแยกเป็นคอนเทนเนอร์
คนละตัวจากบอท (import `app.manifest`/`app.experiment`/`app.analytics` ตัวเดียวกับ
บอทใช้ กันเลขไม่ตรงกัน), การันตี read-only สองชั้น: mount `:ro` + เทสต์
`test_no_route_can_write` เช็คว่าทุก route เป็น GET/HEAD เท่านั้น. อ่าน `say.json`
ผ่าน `_say()` เองในไฟล์ ไม่ import `app.render` เพื่อไม่ให้ Pillow/edge-tts ติดเข้ามา
ใน process ที่เปิดพอร์ต. เอกสารเหตุผลเต็มอยู่ `docs/adr/0007` (แก้ ADR 0002 ที่เคย
บอกว่า stack ไม่มี HTTP surface — ยังจริงสำหรับตัวบอท แต่ไม่จริงสำหรับทั้ง stack แล้ว)

### 2026-09-01 — dashboard deploy verified on the NAS

`./scripts/deploy.sh -s shorts-factory -y`, then, checked from the NAS itself
(port 5069 is LAN-only — it is not forwarded, so a workstation on another
network gets no connection at all, which is the intended shape):

- `shorts-factory` Up with no published ports, `shorts-factory-dashboard` Up on
  `8000/tcp` unpublished, `shorts-factory-nginx` Up on `0.0.0.0:5069->80/tcp`
- `docker exec shorts-factory-dashboard touch /data/nope` →
  `touch: cannot touch '/data/nope': Read-only file system`
- `printenv | grep -c 'TELEGRAM\|YOUTUBE\|MIMO\|PEXELS'` inside the dashboard → `0`
- `curl http://localhost:5069/` without credentials → `401`; with them, `/`,
  `/experiment`, `/now` and `/healthz` all `200`, and `/` listed the real clips
- `/clip/<real id>` → 200, `/clip/nope` → 404 (logged `อ่าน manifest nope ไม่ได้`,
  no traceback), `/clip/..%2f..%2fetc%2fpasswd` → 400
- the bot kept polling `getUpdates` through the restart; host free memory
  unchanged within noise (4.0 GB available)

Observation, pre-existing and unrelated to this change: httpx logs the full
Telegram API URL, so the bot token appears in `docker logs shorts-factory`.

## 2026-09-01 (3) — Dashboard port moved 5069 → 5071

Port 5069 collided with `dupe-sweeper` (which already owns it). Moved the
`shorts-factory-nginx` sidecar publish to `5071:80` in `docker-compose.yml`
and updated every "current state" reference (`README.md`, `.notes/00_INDEX.md`,
root `CLAUDE.md`, root `README.md`). Historical docs (ADR 0002/0007, the
2026-09-01 dashboard spec/plan, earlier daily-log entries) were left as-is —
they record the decision as made at the time, not the live port number.
Next deploy: re-run `make secrets` if the vault manifest references the port,
then `docker compose up -d` to recreate `shorts-factory-nginx` on the new port.

## 2026-09-02 — Dashboard redesign (visual, still read-only)

Restyled all four dashboard pages and reorganised what they lead with. No new
route, no new dependency, no change to what the bot does.

- `app/static/style.css` rewritten around the token set `dupe-sweeper` already
  uses (surface / surface-2 / border / muted / shadow / radius) so the two
  dashboards look like one system; the accent stays amber, which is what tells
  the browser tabs apart. Light/dark via `data-theme` following the system,
  toggle remembered in `localStorage`, with a three-line inline script in
  `<head>` — later than that and every navigation flashes the wrong theme.
- Tables become one card per row below 600px (`data-label` on each cell).
- `app/static/app.js` (new, ~20 lines, no dependency): theme toggle and the
  outcome filter. Filtering is client-side on purpose — a server-side filter
  would mean a query parameter on a route that ADR 0007 keeps to plain GET.
- `/` leads with four KPIs: published against the Gate of 30 (with a meter),
  median day-7 retention, total day-7 views, clips on record and how many were
  discarded. `state.mode` is deliberately *not* a KPI: the dashboard only reads
  what the bot wrote, and a stale mode would read as a live one.
- `/clip` draws views over age as inline SVG (`_chart()` returns polyline
  coordinates; needs two snapshots or it returns None). It is **not** drawn
  with `app.retention`'s Pillow code — see the test below.
- `/now` lifts the interesting keys into cards but still prints the whole
  `state.json` underneath, so keys the bot invents later cannot go unseen.
- Tests: `test_no_drawing_library_in_this_process` asserts `PIL` and `edge_tts`
  are absent from `sys.modules` after importing the dashboard. This is the
  property ADR 0007 actually claims; `test_no_route_can_write` only checks HTTP
  methods and would not have caught a Pillow-drawn chart. ADR 0007 amended with
  a paragraph saying so.

Verified locally: `pytest tests/test_dashboard.py` → 16 passed; the app served
against a sample `/data` returned 200 on `/`, `/clip/{id}`, `/experiment`,
`/now`. `tests/test_shorts_factory.py` cannot be collected on the workstation
(`edge_tts` is not installed there) — pre-existing, unrelated.

## 2026-09-04 — generate() gave up at a hard-coded 2 attempts, wasting ~420s of budget

Incident: an auto round's `generate()` attempt 0 (pro model) returned 60 chars
of non-JSON after 167s. The old code appended that garbage to `messages` as
an assistant turn plus a "ส่ง JSON ใหม่" correction and sent it to the weaker
fallback model, which replied with a 496-char fragment missing `title`.
`for attempt in range(2):` then ran out and raised `ScriptError` after only
~172s of the 600s `BUDGET_SECONDS` — a plain retry of the same prompt
succeeds, so the budget was there, the attempt count was not.

Fixed in `app/script.py`:
- `generate()`'s loop is deadline-driven (`while` on `deadline - now >=
  MIN_ATTEMPT`, hard cap 4 attempts) instead of `for attempt in range(2)`.
  Model selection unchanged: attempt 0 leads with the pro model, every later
  attempt leads with the fallback.
- A reply is now parsed *before* deciding whether to feed it back. Only a
  reply that parsed as JSON but failed `validate()` gets appended to
  `messages` with a correction (unchanged from before). A reply that did not
  parse at all is retried with `messages` untouched — feeding garbage back
  as an "assistant" turn only poisoned the next model's context.
- `_say`'s `once()` now reads `finish_reason` (via `getattr`, defensive
  against the test doubles that omit it) and raises `ScriptError` if it is
  `"length"` or the content is blank, instead of quietly returning junk.
  `generate()`'s `_say` call now also catches `ScriptError` (not just
  `asyncio.TimeoutError`) and retries with `messages` unchanged.
- The "model didn't return JSON" warning and the `ScriptError` message now
  carry the first ~300 chars of the raw reply alongside the length, so the
  next occurrence is diagnosable from the manifest's `error` field alone.
- The final `ScriptError` now chains every attempt's failure, most-recent-
  first (same idiom the timeout branch already used), so a fallback model's
  schema slip no longer hides the pro model's earlier failure behind it —
  main.py still truncates at 500 chars, so the newest failure is what survives.

Added two tests to `tests/test_shorts_factory.py`: a garbage-then-good reply
proves `messages` isn't polluted before the retry, and a deadline test proves
more than 2 attempts happen when the budget allows and that the loop stops on
the deadline rather than a fixed count.

Verified in the running container (`/tmp/verify` scratch copy, container
untouched): `pytest tests/test_shorts_factory.py -q` → **129 passed**.

## 2026-09-07 — English Locale, batch 1: a second audience, not a second bot

New `app/locales.py` bundles everything that changes for a different
audience — prompt language, TTS voice, on-screen line width, captions
language, output subfolder, trends country, and (once batch 2 exists) the
YouTube channel — behind `locales.get()`, which degrades an unknown or
missing locale code to `th` so a Manifest written before Locales existed
still loads. Environment is read at call time, not import, so tests can
swap a voice without reloading the module.

- English voice is `en-US-AndrewNeural` via `TTS_VOICE_EN`, added to
  `secrets.manifest.yaml` as a literal; Thai keeps `th-TH-NiwatNeural`.
  Measured on the container today: `en-US-AndrewNeural` emits
  `SentenceBoundary` the same as the Thai voice does (3 cards in, 3
  boundaries out), so English rides the same one-take narration, tighten,
  and join pipeline as Thai — no separate code path was needed.
- `/en <topic>` writes and renders an English clip; `/trends en` pulls
  Google Trends US plus the YouTube US `mostPopular` chart and its number
  buttons produce English clips the same way the Thai ones do. Every bot
  message, button and error stays Thai regardless of the clip's language.
- The `spoken`/`narration` split is mirrored rather than reused as-is: Thai
  still forbids Latin in `spoken`, English now forbids Thai in it, and
  `render._speakable()` joins words with a space for English (Thai has no
  word boundaries to join on).
- English line width is capped at 24 characters (target 18) and that cap is
  **enforced**, not just suggested to the model — `script._too_wide()` reads
  the Locale's `enforce_char_count` flag and rejects an oversized English
  line outright, because at Waree-Bold size 92 a Latin character measures
  about 50px against Thai's 21px, and the pixel floor alone would pass a
  38-character Latin line and then draw it at the 40px minimum. Thai keeps
  measuring pixels only; its 34-character figure stays prompt guidance, not
  a check.
- `experiment.py` keeps the same `hook` factor and the same two variant
  names, but the clause text is written in the clip's own language
  (`experiment.VARIANTS_EN` plus an English explore clause).
- `main.RESULT_TOPIC` now also matches English result phrasings (beat,
  defeated, final score, standings, who won, last night, …) in the same
  regex Thai uses; a leading `!` still bypasses the check either way.
- English files land in `/volume1/shorts/en` (`/output/en` inside the
  container); Thai output is unchanged at `/output`. `app/backfill.py` now
  walks with `rglob` instead of `glob` so it finds both folders, and reads
  the locale back from the folder name.

Deferred to batch 2, all still open: the second YouTube channel itself
(`YOUTUBE_EN_*` env, vault `stacks.shorts_factory.youtube_en.*`, its own
`scripts/youtube_auth.py` run with the consent screen `In production`),
per-locale analytics/retention, per-locale Gate counting in
`experiment.report()`, and a locale column on the dashboard. New:
`docs/adr/0008` records why English needs its own channel rather than a
`locale` field on a shared one.

Being accurate about what was not guarded yet at the time of writing: at the
end of the batch-1 session, `deliver()` showed the upload button whenever
`youtube.configured()` was true, with no branch on the clip's locale —
pressing it on an English clip would have published through the Thai
channel's credentials. Nothing in the code stopped that. Only the bot's Thai
`/help` text told the human that English clips had to be uploaded by hand
from `/volume1/shorts/en` for now; there was no code-level guard, and this
entry did not claim one existed. (See the addendum below — that gap has
since been closed.)

Also left alone on purpose: `storyboard.SHORTS_LAYOUT` still describes the
9:16 layout's negative space as being "for Thai subtitles" — storyboards
were not touched in this batch.

No tests were run in this session; this was a documentation-only pass over
already-implemented code.

**Addendum — upload guard added:** the gap the documentation pass above
flagged has since been closed. `youtube.py` now reads every setting —
client credentials, category id, privacy, caption language — under the
Locale's own env prefix (`YOUTUBE_` for Thai, `YOUTUBE_EN_` for English),
with no shared fallback between them. `deliver()` gates the upload button
on `youtube.configured(locale)` for the clip's own locale, so the button
simply does not appear on an English clip until `YOUTUBE_EN_*` is
provisioned. `do_upload()` carries the locale snapshotted at deliver time
through upload, thumbnail and captions, and `add_captions` tags the caption
track's language from the Locale instead of always writing `th`. History
entries now carry a `locale` field per upload (older entries have none and
read as Thai). Two tests hold the line:
`test_an_english_clip_never_uploads_through_the_thai_channel` and
`test_the_upload_uses_the_locale_the_clip_was_delivered_with`. The full
suite passes 159 in the container. The second channel itself still does not
exist — until it does, English clips are still copied by hand from
`/volume1/shorts/en`.

## 2026-09-07 — English Locale, batch 2: every number is per channel

Batch 1 (commit `b745415`) made the bot able to write, render and route an
English clip. Batch 2 makes the measurements follow the same split, because a
Gate counted across two audiences is not the Gate ADR 0004 describes.

- `history.py`: each entry records its `locale`; `video_ids(locale)` and
  `recent_titles(limit, locale)` filter on it. No argument means every
  channel; an entry written before Locales existed has no field and is read as
  Thai.
- `analytics.py`: `performance`, `latest_data_date`, `gate_note`,
  `format_report` and `winning_examples` all take a Locale and use that
  channel's own OAuth token. The Gate numbers are unchanged (30 clips, 300
  views per variant) — each channel reaches them on its own count.
- `experiment.py`: `for_locale()` filters records first; `report()` labels the
  Locale in its heading and runs `by_category` on the filtered set, or the
  Thai `เทค` and the English `tech` would sit in one table as unrelated rows.
- `snapshots.py`: one Analytics pull per channel, each with its own token and
  its own `MAX_VIDEOS` cap (that cap is a URL-length limit per request, not a
  daily budget). A Locale with no credentials is skipped with a log line, and
  a channel that fails is caught so the other still gets its daily reading.
  This is the one place where mixing would have been silent: asking a channel
  about a video id it does not own is not an error, it just returns no row,
  which reads exactly like "Analytics has not processed it yet".
- `retention.py` + `main.on_retention`: the channel comes off the clip's own
  Manifest. No `/retention <lang>` argument, so no way to pair a video id with
  the wrong channel.
- `main.py`: `/stats` prints one report per channel that has credentials —
  with only Thai configured the output is byte-identical to before.
  `/experiment` prints Thai always and another Locale once it has Manifests.
  `make_script` now feeds `avoid`/`winners` from the clip's own channel
  instead of blanking them for English.
- Dashboard: a ภาษา column on the clip list, and `/experiment` renders one
  section per Locale (heading, gate note, verdict, arms, its own clauses,
  categories). Still GET-only; `test_no_route_can_write` still passes.
- `scripts/youtube_auth.py` docstring now names both vault paths and warns
  that writing the English token over `stacks.shorts_factory.youtube.*`
  silently redirects every Thai upload.

**Deliberately not done:** `YOUTUBE_EN_CLIENT_ID` / `_CLIENT_SECRET` /
`_REFRESH_TOKEN` are still absent from `secrets.manifest.yaml`.
`scripts/render_env.py` raises `manifest references missing vault path` for a
key the vault does not hold, and `make secrets` then fails for *every* stack
in the repo. The mapping is added after the vault has the values, as a step of
the human OAuth handoff — the ordering is written out in the README under
"Provisioning the second channel".

Tests: 169 passing in the container (`docker compose run --rm --entrypoint
pytest shorts-factory tests/`), including new coverage for per-channel history
filtering, per-channel Gate counting, per-channel snapshot pulls (including a
channel with no credentials and a channel that fails), and `/retention`
reading the locale off the Manifest.

## 2026-09-07 — one Topic, both channels

Asked for: pick a topic off `/trends` once, review both scripts, render both,
upload to the two channels separately.

Shape chosen after grilling: **sequential, not simultaneous.** `/both <topic>`
(or the new 🌏 row under a `/trends` list) sets `state["pair"]`, writes the
Thai half and hands it to the existing review flow untouched. `do_render()`
sets a `delivered` flag and, outside its `finally`, spawns `continue_pair()`,
which writes the English half from an idle bot exactly as a typed Topic would.
Two scripts on screen at once would have to be read side by side on a phone,
and every revision would have to name which one it meant.

- The English half is written natively with the approved Thai Script passed as
  context (`script.generate(sibling=...)` → `_sibling_note()`), explicitly
  told not to translate: 24 characters a line against Thai's 34, and hooks
  that do not carry across.
- `pair_id` on both Manifests is the Thai half's clip id.
- A render failure or a 🗑 on the first half pops `state["pair"]` and says so
  in the chat; a generate failure does the same.
- Variants stay independently drawn per half. Locking them together would make
  each channel collect its two arms half as fast.
- The numbered `/trends` buttons and both automatic rounds are unchanged and
  still Thai-only — a Thai search spike is usually not a US topic, and an
  unattended round with nobody reviewing should not double its output.

**Bug fixed on the way, older than this feature:** the upload button carried
no Clip id, and `deliver()` kept a single `last_*` slot. Render two clips back
to back — which a pair does by design — and the first clip's button uploaded
the second clip. Buttons now carry `upload:<clip_id>` and `deliver()` records
each finished Clip in `state["uploads"]` (capped at 10). Buttons sent before
this still mean "the last clip", which is what they meant when they were sent.

Tests: 179 passing in the container.

## 2026-09-07 — one hedge was not enough

First real `/trends` → English script attempt failed: "mimo ไม่ตอบภายใน 600
วินาที". The log says exactly what happened. 16:52:39 the request went out;
16:56:31 the 240s hedge went to `mimo-v2.5`; neither answered by 17:02:31 when
the shared budget ran out.

Two pieces of evidence say this was not the English prompt and not a sick
endpoint:

- an unrelated `/trends` call at 17:00:12 — while both script requests were
  still hanging — answered in 43 seconds;
- the same topic re-run in the container at 17:04 answered in **62 seconds**
  (996 tokens, one validation retry because `Same quality, half the cost.` is
  28 characters against the English cap of 24 — the enforced count doing its
  job).

So the stall is per request. Waiting on two stuck ones for six minutes is the
worst use of the budget available. `_say()` now takes a small schedule instead
of a single `hedged` flag: hedge at `HEDGE_AFTER` (240s) to the other model,
another at `+HEDGE_AGAIN` (120s) back to the pro, and none at all once less
than `HEDGE_MIN_ROOM` (150s) of the budget is left, because a request fired
into the last seconds cannot come back. Whoever answers first still wins and
the losers are cancelled in the `finally` as before.

Tests: 181 passing. The two existing hedge tests needed `HEDGE_MIN_ROOM`
monkeypatched down — they run on budgets of a few seconds, where the real
150s floor would suppress the hedge they are testing.

## 2026-09-08 — /help was too long to send, and hedging never rescued a stall

Three reports, two bugs, one non-bug.

**`/help` had been silent for days.** HELP grew to 4690 characters. Telegram's
sendMessage caps at 4096 and answers `400 Bad Request: message is too long` —
it does not truncate, it delivers nothing. `api()` logged the description and
returned None, so the only symptom was a command that did nothing. Confirmed by
posting HELP straight at the API from inside the container:

    ERR b'{"ok":false,"error_code":400,"description":"Bad Request: message is too long"}'

`say()` now splits on paragraph breaks via `chunks()` and sends the pieces in
order. `reply_markup` and the returned `message_id` ride the **last** piece
only: callers keep one id to edit later, and a keyboard on an earlier piece
would have text posted underneath it. Two tests hold it — HELP splits and
rejoins byte-for-byte, and the keyboard lands on the final send.

`parse_mode` is the one kwarg that does *not* go tail-only, and getting that
wrong would have rebuilt the same bug on the Flow-prompt path: piece one would
render its `<pre>` as literal angle brackets and piece two would carry an
unbalanced tag into `400 can't parse entities`, delivering nothing again. Only
`reply_markup` is popped off for the last send. `send_prompt()` keeps its own
cap rather than going through `chunks()` — a Flow prompt split across two
messages is a prompt that generates the wrong frame. Reused the existing
`TELEGRAM_TEXT_LIMIT` instead of adding a second 4096 next to it.

While in there, deleted the stale line saying English clips could not be
uploaded from the bot. `YOUTUBE_EN_*` has been in `.env` since e9d026f.

**US trends already worked; nobody could find out.** `/trends en` shipped
yesterday and `locales["en"]` carries `trends_geo: US` / `trends_region: US`.
Verified live in the container — 22 rows, all American (`at&t internet
outages`, `blue jays vs athletics`). The line documenting it lives in HELP,
which is exactly what could not be sent. Fixing `/help` is the fix. One
cosmetic bug found: `watching()` hardcoded `"source": "youtube-th"` whatever
the region, so the US chart's raw rows were labelled Thai. Now
`f"youtube-{region.lower()}"`; only `format_raw()` reads the field.

**The stall: hedging has never once rescued one.** Counted every hedge in the
container's log. Two episodes:

- 2026-09-07 19:02 — the hedge fired at 240s, and then the *primary* answered
  at 268s. A healthy long think that crossed the threshold. A wasted request,
  not a rescue.
- 2026-09-08 08:02 — the primary, the 240s hedge to `mimo-v2.5` and the 360s
  hedge back to the pro were **all three** silent at the 600s deadline. Thirty
  minutes later an unrelated request answered in 51s.

Yesterday's 17:04 episode is the same shape. That contradicts the comment in
`script.py` claiming the stall is per request: its counter-example (43s at
17:00) had *completed before* the window opened. Both episodes look like a
correlated sick window of a few minutes, so a fourth concurrent request would
have died with the other three. What actually worked, both times, was asking
again a few minutes later.

So: `ScriptStalled(ScriptError)` is raised when the budget runs out with nobody
answering, and `generate()` re-raises the *shape* of the last failure rather
than flattening everything to `ScriptError`. `make_script()` catches it once,
says so in the chat, sleeps `STALL_COOLDOWN` (`MIMO_STALL_COOLDOWN_SECONDS`,
default 180s) and writes again with the same Topic. Once only — past that it is
not a window. A malformed script gets no second chance: it comes back malformed.

Worst case is now 600 + 180 + 600 ≈ 23 minutes before the bot gives up, against
10 before. The bot stays responsive throughout (`spawn()`), and the alternative
was a dead topic.

Existing hedges left alone rather than churned: they cost a spare request, and
the 268s case shows the 240s threshold sits close to a real long think.

Tests: 184 passing in the container. Deployed and `/help` verified live — two
sendMessage calls, both 200.

**Open question for the human:** should the three unattended `/trends` rounds
also run English, or stay Thai-only as ADR'd? Left Thai-only, unasked.

## 2026-09-08 (2) — the trends schedule moves into the dashboard

The automatic `/trends` rounds were `TRENDS_HOURS` and `AUTO_PICK_MINUTES` in
the environment, read at import, Thai only. Changing an hour meant
`make edit-vault` → `make secrets` → deploy → restart, for a number that is
tuned by watching what a channel does. With two channels in two time zones it
gets tuned twice as often and the two numbers are not the same.

**This amends ADR 0007**, which is why it got an ADR of its own (0009) rather
than a commit message. 0007 gave the dashboard two independent guards: `/data`
mounted `:ro`, and `test_no_route_can_write` asserting no route allows anything
but GET/HEAD. The first is untouched. The second is narrowed to "one route
writes, and it is this one" — `WRITING_ROUTES` in `tests/test_dashboard.py`
names `/settings`, so a second writing route is a test failure rather than a
judgement call in review.

The write cannot reach anything that matters. New volume
`shorts_factory_config` holding one file, `/config/schedule.json`: `:rw` on the
dashboard, `:ro` on the bot, because the dashboard owns it and the bot only
obeys it. Verified on the NAS rather than asserted —

    bot /config read-only: Read-only file system
    dashboard /data read-only: Read-only file system
    dashboard /config writable: ok

The dashboard still has no `env_file`, which was 0007's strongest claim: no bot
token, no refresh token for either channel, in the one process reachable from
the LAN. Worst case past nginx's basic auth is someone changing what hours a
trends list posts at, or switching a channel's unattended rounds on. That does
write and render a clip — but it cannot publish, because uploading is still a
button in Telegram (ADR 0001).

Considered and dropped: a Telegram command (keeps 0007 whole, but the schedule
is a table per channel and Telegram is a bad place to edit a table) and a
dashboard that renders a command to paste into Telegram (keeps the property,
makes the feature worse than nothing).

`schedule.validate()` treats the form as hostile: hours are integers 0-23, at
most 12 a day; the wait is 1-240 minutes; the Locale must be one the code
knows; and a Locale switched **on with no hours** is refused, because that
reads as "on" in the browser and behaves as "off" in the bot. The whole request
is rejected rather than half-applied — the half that applied is the half nobody
checked. Written to a temp name and renamed, since the bot reads the file every
poll tick. A file that will not parse falls back to defaults with a warning: no
trends rounds is a smaller failure than a bot that will not start.

Bot side: `auto_slot()` → `auto_slots()` returning `(locale, slot)` pairs.
`state["last_auto_trends"]` went from a bare string to a Locale→slot map, and
the old string is read as **Thai's alone** — read as a map it would satisfy
nothing and Thai would fire twice on the first tick after the upgrade. Tests
cover that migration, the disabled channel, and both due at once.

One round at a time, from `mode == "idle"` only, marked in
`state["trends_running"]` for its duration and cleared at startup because a
`finally` does not run through a kill. Two overlapping rounds would leave one
`suggested` list in state with the other round's buttons still on screen — a 💡
button that writes about something the human never saw. Not reachable before;
reachable now that two Locales can share an hour. The second Locale keeps its
slot owed and goes out on a later tick.

Defaults per the decision taken in chat: Thai keeps `8,12,17`, English ships
`enabled: false` with a placeholder 20:00, and English auto rounds render
unattended exactly like Thai once switched on. A container that has never been
given a schedule behaves precisely as it did before this existed, with a test
that says so.

`python-multipart` added — Starlette parses `<form>` bodies through it and
nothing else, and `request.form()` raises without it.

Tests: 201 passing in the container. Deployed; `/settings` verified live —
GET 200, POST 200 and the file written, a bad hour 400 with the stored schedule
unmoved, and the bot reading the new value back without a restart. nginx basic
auth answers 401 on both GET and POST for the path.

## 2026-09-08 — `/trends en` no longer offers the 🌏 pair row

An English trends list was drawn with the same two rows as a Thai one, and the
🌏 row starts a pair — which is always written Thai first. Tapping it under
`/trends en` therefore answered a US search spike with a Thai clip, then wrote
the English half afterwards, reading like a translation round trip.

`topics_keyboard()` now takes the list's locale and only appends the 🌏 row for
`locales.DEFAULT`. `_trends_round()` and `on_cancel()` (which redraws the same
keyboard) pass it through. `on_pick(pair=True)` refuses a stale 🌏 tap whose
list is not Thai, since an old message can still be on screen.

Number buttons already carried `suggested_locale`, so an English list has
always made English clips through them — only the pair row was wrong.

Test: `test_an_english_trends_list_has_no_pair_row`. Suite: 194 passed, 8
pre-existing font failures on the workstation (no Waree/libraqm; same 8 fail on
a clean tree).

## 2026-09-09 — the English half of a pair could not get past `validate()`

The Thai clip rendered, `continue_pair()` started the English one, and the
script never came back: four attempts, four rejections, all of them the same
class. Read the chain backwards — card 1 too wide by 4, card 2 too wide by 6,
card 2 **five lines**, card 2 too wide by 2. Whack-a-mole. `validate()` raised
on the first slip it found, so each reply fixed the line the message named and
overflowed a different one, and the "ขึ้นบรรทัดใหม่ได้" hint invited the
five-line reply that failed attempt 3. Every offending line was 26-30
characters against the English cap of 24, and every one split cleanly at a
space: `Showa, Heisei,` / `Millennium.`

Two fixes, both in `validate()`:

- **Rewrap instead of asking.** New locale key `wrap_lines`, on `en` only.
  `_rewrap()` re-breaks an over-long line at a word boundary and leaves the
  lines that already fit exactly as the model wrote them — they are usually a
  deliberate grouping, and re-flowing the card as one paragraph destroys it. A
  word longer than the cap keeps its own line; the pixel check still gets to
  refuse it. Thai cannot have this and does not get it: no spaces to break on,
  which is why its prompt makes the model break its own lines.
  Only if the rewrap needs more than `MAX_LINES_PER_CARD` lines is the model
  told anything, and then it is the card's *total* budget (4 x 24 = 96
  characters), not a per-line delta — past that point no per-line correction
  can converge.
- **Report every slip at once.** Per-card problems accumulate into a list and
  raise as one message joined with ` | `. Structural failures (missing field,
  card count) still raise immediately, since nothing after them is meaningful.
  The extra-line hint is now offered only where we do not wrap ourselves.

Tests: 5 new (rewrap, lines-that-fit left alone, the total-budget message, Thai
never rewrapped, all cards reported). Suite 180 passed, the same 8 pre-existing
font failures as a clean tree (no Waree/libraqm on the workstation).

## 2026-09-13 — footage renders itself, and two flaky endpoints stop costing rounds

**The footage reply is the approval.** A file replied to a Flow Prompt now
renders straight away with no keyboard. The tap it replaces bought nothing: the
script was reviewed before 🎨 was pressed, and the file arriving is the same
person acting on the same phone. The 🎬 button survives for the one case that
needs it — `render_parked()` refuses while the bot is busy or has a script under
review, and without a button that reply would be stranded, so that message keeps
`PARK_KEYBOARD` and says why.

**The English half of a pair reuses the footage and renders unattended.** Same
hook shot in both languages, and the angle was approved in Thai. `continue_pair`
passes `supplied` through to `make_script(auto=True)`, reusing the existing
unattended path (no review keyboard, no tracked message id) rather than inventing
a second one. A pair with no Flow footage keeps its normal review. The handover
happens at render time, not at download time, so what English reuses is whatever
actually went into the Thai clip after any number of overwrites. A file that has
gone missing is said out loud and falls back to Pexels with a review, rather
than quietly shipping stock footage against a promise of reuse.

**Bug found on the way: `pair` did not follow the parked clip.** 🌏 then 🎨 left
the queued English half in the live state while the bot went idle. Any unrelated
clip rendered in the meantime hit `do_render`'s tail and spawned `continue_pair`
for the *parked* topic — English half written for the wrong clip, parked one
still sitting there. `pair` now rides inside `parked` and is restored by
`render_parked()`.

**`NoAudioReceived` is not a bad request.** Reported today as
`render ล้มเหลว: No audio was received. Please verify that your parameters are
correct.` on an English clip. edge-tts raises it from `stream()` (not only
`save()`) when the socket closes with no audio on it — the endpoint drops whole
calls at random: the clip died at 23:23 while another English clip on the
same voice rendered at 19:09 the same evening (log evidence; not reproduced on
demand, so the retry is the handling either way). `_with_retry()`
asks again `TTS_ATTEMPTS` (3) times with a backoff that grows by attempt, on
both `narrate()` and `speak()`. A fresh `Communicate` per attempt, because
`stream()` refuses to run twice on one object, and the file is reopened so a
half-written take cannot be prepended to the next. Exhausting the attempts in
`narrate()` is still not fatal: it returns None and the per-card path, which
opens its own connections, gets its turn.

**A trends reply in prose no longer costs the round.** `แปลง trend เป็นหัวข้อ
ไม่สำเร็จ: โมเดลไม่ได้ตอบเป็น JSON` at 08:36, on an *automatic* round — nobody
was there to retype `/trends`. `suggest_topics()` now asks once more, feeding
back the unusable reply and what was wrong with it. Twice, not forever.

Tests: 8 new (idle footage renders with no keyboard, busy keeps the button, the
English half inherits `supplied` + `auto`, a pair without footage still gets
reviewed, `pair` travels inside `parked`, TTS retried then recovered, a dead
endpoint falls back to per-card, trends re-asked once and then gives up). Suite
208 passed, the same 8 pre-existing font failures as a clean tree (no
Waree/libraqm on the workstation).

**Two holes the same change opened.** `drop_parked()` now says the queued
English half dies with the expired clip — it rides inside `parked`, so expiry
was discarding it silently while the render-failure path has always announced
it. And `render_parked()` sends `PARK_KEYBOARD` on both refusal branches:
`on_footage()` reads the mode *before* its own sendMessage, so a job starting
in between left the reply with no button and a message telling the human to
press one. 210 passed, same 8 font failures.

**What the log actually says about `NoAudioReceived`.** The traceback is in
`speak()` (line 263), reached after `narrate()` had already fallen back on its
own — `ได้ขอบเขตประโยค 7 อัน แต่มี 6 card`. So the whole-clip take was not the
casualty; a per-card call was, and the per-card path is the fallback, which is
why the clip died outright. The English voice and env are fine
(`TTS_VOICE_EN=en-US-AndrewNeural`) and `/output/en` has a clip rendered at
19:09 the same evening, four hours before the 23:23 failure. Endpoint refusing
single calls, not a parameter fault — but not reproduced on demand, so the
retry is justified without the claim that it always recovers.


## 2026-09-15 — review ข้าม stack: hedge ออก, shared transport เข้า, state transitions

ผู้ใช้ให้ทำตามลำดับ review (ดู story-factory/.notes/daily_log 2026-09-14 ต่อ 3).

**hedge รื้อ.** `_say()` เหลือ `mimo.complete()` คำขอเดียวใต้ `budget` — เหตุผลอยู่ใน README
(นับแล้ว 0 rescue จาก 2 เคส, ทุกครั้งที่ยิงคือเผา credit ×3). `FALLBACK_MODEL` ยังใช้ที่เดียว:
retry หลัง schema slip. เทสต์ hedge 5 ข้อลบ แทนด้วย `test_a_hung_request_gives_up_on_the_budget`.

**`app/mimo.py` + `app/telegram.py` vendored จาก `shared/`** (`make sync-shared`, hash test
ที่ root `tests/test_shared_sync.py` จะจับเมื่อ commit แล้ว). `main.say/api/chunks/send_video/
close_prompt` เป็นชื่อบางๆ ทับ `telegram.Bot` — คงเป็น function ระดับโมดูลเพราะเทสต์ patch
`main.say` 41 จุด. `test_a_keyboard_rides_the_last_piece_only` ย้ายไปทดสอบ `Bot.say` ตรงๆ.

**`app/state.py`.** `to_idle()` แทน `state.update(mode="idle", ...)` 5 จุดที่เคลียร์ field
ไม่เหมือนกัน (จุด discard ไม่เคลียร์ `locale`, จุด startup เคลียร์แค่ 2 field), `busy_note()`
แทนข้อความ ⏳ ที่ก๊อป 5 ที่, `claim_auto_pick()` ไม่ save เอง (`main.take_auto_pick` save
เพราะเทสต์ stub `main.save_state`). `BUSY_MODES/PARK_LIFETIME/auto_*` re-export ผ่าน `main`.

**ที่ยังไม่ทำ (ตั้งใจ):** แยก flows/commands ออกจาก `main.py` (1,634 บรรทัด) — เทสต์ 3,200
บรรทัด patch ชื่อผ่าน `main` ~130 จุด การย้าย flow ออกต้อง retarget ทั้งหมดในรอบเดียว
และเทสต์ 8 ข้อรันบนเครื่องนี้ไม่ได้ (Raqm) = ทำเป็น session แยกที่รันเทสต์ครบได้ (ใน container).

187 passed + 8 font/Raqm เดิม (HEAD ก็ 8). ยังไม่ commit — รอ /release พร้อม root docs.

**Token leak in logs (fixed same day).** httpx INFO log printed the full Telegram URL = bot token on every request in `docker logs shorts-factory`. Muted `httpx` logger to WARNING at import in `shared/telegram.py` (covers story-factory too). ops-bot/torrentwatch checked on the NAS: 0 such lines in 48h (they do not set INFO). Redeployed.


## 2026-09-21 — storyboard: ถามตัวละครก่อน, และรับคลิปที่ประกอบเสร็จกลับมาอัป

ผู้ใช้ขอ 2 อย่างบนเส้น storyboard: (1) ยืนยันตัวละครก่อน ว่าจะให้บอทแต่งเองหรือระบุเอง
(2) หลังส่ง prompt แล้ว ให้มีที่รับคลิปเพื่ออัป YouTube เหมือนโหมดอื่น

**ถามตัวละครก่อนยิงโมเดล.** `storyboard.AUTO/OWN/NONE` + `CHARACTER_AUTO/OWN/NONE` เป็น rule 1
ของ system prompt (เดิมฝังตายอยู่ก้อนเดียว) → `_system(..., choice)`. ปุ่ม 🤖/✍️/🚫 อยู่ใน
`main.character_keyboard(token)`, callback `sbchar:<choice>:<token>` วาง**เหนือ** guard
`mode != review` เพราะ `/storyboard <บรีฟ>` ถามตอน idle (guard นั้นจะกลืนการกดเงียบๆ เหมือนที่
`PARK_RENDER_CB`/`CANCEL_CB` เคยเจอ). token อยู่ใน callback data + snapshot Script ลง
`state['storyboard_wait']` เพราะคำถามอยู่ข้ามการกด 🗑 หรือหัวข้อใหม่ได้ (เหตุผลเดียวกับปุ่มอัปที่พก
clip_id). ✍️ = ข้อความธรรมดาบรรทัดถัดไปคือลักษณะตัวละคร ดักใน `on_text` **ใต้บล็อกคำสั่ง `/`
และเหนือ mode read** ไม่งั้นโหมด review จะกลืนไปเป็น feedback แก้สคริปต์ — หมดอายุ 30 นาที
(`CHARACTER_WAIT_LIFETIME`) แล้วคืนข้อความนั้นเป็นหัวข้อตามปกติ. `validate(choice=)` ตีกลับ
🚫-แต่มีตัวละคร และ ✍️-แต่ไม่มี (retry loop เดิมเขียนใหม่ให้เอง).

**รับคลิปกลับ (ADR 0006 ไม่เปลี่ยนขอบเขต).** `send_storyboard()` คืน message_id ของข้อความท้าย
แล้ว `wait_for_clip()` เก็บ `state['clip_wait']` (message_id + Script snapshot + locale + topic).
`handle()` แยกทางจาก **`reply_to_message` เท่านั้น** — footage ของ card กับคลิปเต็มหน้าตาเหมือนกัน
เดาผิดคือไฟล์ลงผิดคลิป. `on_storyboard_clip()` โหลดลง `output_dir(locale)` + `.txt`,
`manifest.start()` **เปิด record ใหม่** (สคริปต์เดียวอาจถูก render เองด้วย ถ่าย Flow ด้วย — record
เดียวกันแปลว่า video_id ทับกัน) แล้วใส่ `state['uploads'][clip_id]` ทรงเดิม → ปุ่ม `upload:<id>`
กับ `do_upload()` เดิมทำงานต่อได้โดยไม่แตะ. คลิปยาวไม่มี Script → `storyboard.as_script()`
ใช้แค่ title คำอธิบายว่าง (ไม่เอา stage direction ไปเป็น description บน YouTube). ไม่ปิด wait หลังได้
ไฟล์ (ส่งเวอร์ชันใหม่ทับได้ นับเป็นคลิปใหม่) หมดอายุ 72 ชม. `STORYBOARD_CLIP_HOURS`
(`st.clip_wait_expired`, sweep ใน poll loop คู่กับ `parked_expired`). เพดาน getFile 20MB เหมือนเดิม
— คลิปยาวส่วนใหญ่เกิน = เส้นนั้นจบที่ prompt ตามเดิม (บอกไว้ในข้อความบอท + README + ADR).

เทสต์ใหม่ 10 ข้อ (คำถามตัวละคร 5 + คลิปกลับ 5). **216 passed + 8 Raqm/font เดิม** (baseline HEAD
ก็ 8 ข้อเดิมเป๊ะ). ruff ไม่มี error ใหม่ (diff กับ HEAD = แค่เลขบรรทัดขยับ).
เทสต์รันด้วย venv ชั่วคราว: `.venv` ของ repo ถูก `uv sync` ถอด dep ออกหมดแล้ว (เหลือแต่ pytest)
→ `uv venv /tmp/.../sfvenv -p 3.12` + `uv pip install -r shorts-factory/requirements.txt`.

**ยังไม่ commit ไม่ deploy** (ตอนนั้น — commit + deploy จริง 21/09 รอบถัดไปข้างล่าง)**.**

**รอบตรวจซ้ำ (advisor) แก้เพิ่ม 3 จุด.** (1) `topic`/`locale` เดิมอ่านจาก state สดตอนบอร์ดเสร็จ — คนเปิดหัวข้ออังกฤษระหว่างบอร์ดไทยกำลังวาง (ใช้เวลาเป็นนาที) = คลิปไทยลง `/output/en` และอัปขึ้นช่องอังกฤษเงียบๆ (ADR 0008 ห้ามไว้ตรงๆ) → snapshot ตั้งแต่ตอนถามตัวละคร ส่งผ่าน `start_storyboard` → `on_storyboard` → `wait_for_clip`. (2) โหลดไฟล์ลง `<stem>.mp4.part` แล้ว `replace()` (สตรีมขาดกลางทาง = mp4 ตัดครึ่งนอนอยู่ในคลังดูเหมือนไฟล์ดี; ทางอื่นในสแตกนี้ stage ก่อนทุกเส้น). (3) `on_footage` ที่ไม่มี parked ต่อท้ายว่า ถ้าเป็นคลิปจาก storyboard ให้ reply ข้อความท้าย storyboard (เดิมแนะนำให้ไปกด 🎨 ซึ่งผิดเรื่อง). ตรวจแล้วไม่ต้องแก้: `backfill.run()` ข้ามคลิปที่ `manifest.by_video(video_id)` เจอ = ไม่เกิด manifest ซ้ำหลัง restart, และ `experiment.tally()` ข้าม record ที่ `variant` เป็น None = คลิปจาก storyboard ไม่เข้า arm (เข้าแค่ Gate/`/stats` ในฐานะคลิปที่อัปจริง ซึ่งถูกแล้ว). 218 passed + 8 Raqm เดิม.

## 2026-09-21 — คำถามตัวละครไม่เคยขึ้นเพราะ container เก่า + หัวข้อที่พิมพ์เองตกหายก่อนถึง storyboard

คนบ่นว่า กด 📋 แล้วบอท "เลือกมิ้นให้เองตลอด" ทั้งที่พิมพ์หัวข้อมาว่า *ตัวละครหญิง 25 ปีหมวยๆ
สไตล์เกาหลีคล้ายๆ IU 6 ฉาก*. ใน transcript ที่ส่งมา **ไม่มีทั้งคำถาม 🎭 และบรรทัด
`🤖 บอทแต่งตัวละครให้เอง`** — สองอย่างหายพร้อมกัน แปลว่าไม่ใช่ "กด 🤖 เอง" แต่คือไม่เคยถูกถาม.

**เหตุที่หนึ่ง: โค้ดที่รันอยู่ไม่มีฟีเจอร์นี้.** ซอร์สบน NAS มี (`grep -c SBCHAR_CB
/volume2/docker/shorts-factory/app/main.py` = 5) แต่ **ในคอนเทนเนอร์ = 0** (image build
2026-09-14, ก่อน commit b575cf5/c265ae4). `deploy.sh` อัปไฟล์ขึ้นไปแล้ว แต่รอบนั้นไม่ได้ restart
→ ซอร์สใหม่นอนอยู่บนดิสก์ ส่วนบอทยังรันของเก่ามา 6 วัน. บทเรียน: เทียบไฟล์ใน**คอนเทนเนอร์**
ไม่ใช่บน volume ก่อนสรุปว่าฟีเจอร์พัง — สองที่นี้ไม่ตรงกันได้ทั้งสัปดาห์โดยไม่มีสัญญาณอะไรเลย.
แก้ด้วย `./scripts/deploy.sh -s shorts-factory -y` (rebuild + recreate) แล้ว verify ซ้ำในคอนเทนเนอร์.

**เหตุที่สอง (ยังอยู่แม้ deploy แล้ว): brief ของ storyboard ไม่มีหัวข้อที่คนพิมพ์.**
`_brief_from_script()` ประกอบ brief จาก `title` + cards เท่านั้น และ Script schema เก็บแค่
hook/cards/title/description/hashtags — รายละเอียดภาพที่คนพิมพ์มากับหัวข้อ ("หมวยๆ สไตล์เกาหลี")
ตายตั้งแต่ตอนเขียนสคริปต์ ส่วน `_with_character()` เติมให้เฉพาะตอน `choice == OWN` → โหมด 🤖
จึงแต่งคนใหม่ทุกครั้งอย่างถูกต้องตามที่เขียนไว้ ไม่ใช่บั๊กของโมเดล. แก้: `for_script(..., topic=)`
ส่งหัวข้อดิบเข้าไป และ `_brief_from_script(script, topic)` วางไว้หัว brief พร้อมกำกับว่า
**ใช้เฉพาะรายละเอียดภาพ/ตัวละคร ห้ามเปลี่ยนจำนวนฉาก** (หัวข้อที่เขียน "6 ฉาก" ขณะสคริปต์มี 5 การ์ด
จะทำให้ `validate()` ตีกลับแล้วเสีย retry ฟรีๆ). ข้ามการเติมเมื่อ topic เท่ากับ title (ไม่มีข้อมูลใหม่).
`on_storyboard()` ส่ง `topic` ที่ snapshot ไว้ตั้งแต่ตอนถามตัวละครอยู่แล้ว — ไม่ต้องอ่าน state สด.

เทสต์: `test_the_typed_topic_reaches_the_storyboard_brief` (+ fake `for_script` 3 ตัวในสวีตรับ
`topic=`). **219 passed + 8 Raqm/font เดิม** (baseline เท่าเดิมเป๊ะ).

**สถานะ: deploy แล้ว verify ในคอนเทนเนอร์แล้ว (`SBCHAR_CB` 5 จุด, brief ใหม่ 1 จุด, `RestartCount 0`) commit + push แล้ว.**
ทางเลือกที่ยังไม่ได้ทำ: ให้ปุ่ม 🎨 (footage เส้น Pexels-แทน) ถามตัวละครด้วย — ตอนนี้ยังไม่ถาม และ
`FLOW_SYSTEM_PROMPT` ยัง**ห้ามใบหน้าที่ระบุตัวตนได้**โดยตั้งใจ (การ์ดมีข้อความทับกลางจอ) ถ้าจะทำ
ต้องแยก system prompt 3 แบบ และ default ของเส้นนั้นคือ 🚫 ไม่ใช่ 🤖.

## 2026-09-21 — YouTube AI label notice บนคลิปที่อัปแล้ว (ไม่ได้ self-declare)

คนบ่น: คลิปที่อัปขึ้น YouTube ขึ้น notice "This video has an AI label" (ตรวจแล้วยังไม่ disclose
เอง — YouTube auto-detect synthetic media เอง). สาเหตุ: `youtube.metadata()` ส่งแค่
`privacyStatus` + `selfDeclaredMadeForKids` ใน `status`, ไม่เคยส่ง disclosure flag ของ AI content
เลย ทั้งที่คลิปมีทั้งเสียง edge-tts และการ์ด/ฟุตเทจที่ประกอบขึ้น.

แก้: เพิ่ม `"containsSyntheticMedia": True` ลงใน `status` ของ `metadata()`
(`shorts-factory/app/youtube.py`) — `part=snippet,status` ที่ resumable upload ใช้อยู่แล้วครอบคลุม
field นี้พอดี ไม่ต้องขอ scope ใหม่. เทสต์ `test_metadata_strips_hashes_into_tags` เพิ่ม assert
`containsSyntheticMedia is True`.

**สถานะ: ยังไม่ commit ไม่ deploy** (แก้ในเซสชันนี้ยังไม่ได้ทดสอบรันจริงเพราะ sandbox ไม่มี
`aiohttp`/`pillow==12.3.0` ตรงเวอร์ชัน ต้องลง repo venv บนเครื่องจริงถึงรัน pytest ได้). งานค้าง:
commit → deploy `./scripts/deploy.sh -s shorts-factory -y` → อัปคลิปใหม่ 1 อันทดสอบว่า notice
หายจริง. คลิปเก่าที่อัปไปแล้วไม่ได้รับผลจาก fix นี้ ต้องแก้ label เองใน YouTube Studio รายคลิปถ้าต้องการ.

## 2026-09-22 — auto `/trends` เงียบทั้งสองช่องเพราะ review ค้างใบเดียว + ใส่นาฬิกาให้ review

คนบ่นว่ารอบ schedule ของ `/trends` กับ `/trends en` เงียบไปตั้งแต่เมื่อวาน. ไม่มี error ใน log
เลยแม้แต่บรรทัดเดียว เพราะ branch มันถูก**ข้าม** ไม่ใช่ล้ม.

**สาเหตุ:** `state.json` ในคอนเทนเนอร์มี `mode: "review"` ค้างตั้งแต่ `review`/`suggested_at`
`2026-09-21T15:05:25` (สคริปต์ "ทำงาน 55 ชม.ต่อสัปดาห์ ผลิตภาพเพิ่ม = 0 จริงเหรอ?", `message_id`
2324) และรอบอัตโนมัติยิงจาก `mode == "idle"` เท่านั้น (`main.py` branch `owed`). เทียบ
`last_auto_trends = {"th": "2026-09-21T12", "en": "2026-09-20T23"}` กับ `/config/schedule.json`
(th `[8,12,17]`, en `[19,23]` เปิดทั้งคู่) ได้รอบที่หายตรงกับที่บ่นเป๊ะ: th 17:00 (21/09),
en 19:00 + 23:00 (21/09), th 08:00 (22/09). ตัวคลิปเองไม่ได้ค้าง — อัปคลิปสำเร็จ 21:44, 22:07
เมื่อวาน และ 09:48 วันนี้ (อัปไม่แตะ `mode`).

**ที่มาของ review ที่ค้าง:** สคริปต์นั้นถูกกด 📋 ไปทำ storyboard (มี `clip_wait` `message_id`
2339 ถือสคริปต์เดียวกัน) แต่เส้น storyboard **ไม่แตะ state** ตามดีไซน์ (`main.py:46`) → review
เดิมเปิดค้างไว้ ไม่มีใครกด 🗑/🎬. ตรวจก่อนแนะให้กด 🗑: `pair` = `null` (ไม่มีฝั่งอังกฤษพ่วงตาย),
`parked`/`trends_running`/`auto_pick` ว่างหมด, และ `to_idle()` ไม่แตะ `clip_wait` → storyboard
ที่รออยู่ไม่เสีย.

**แก้:** ไม่ทำทางที่ดูง่ายกว่า (ให้ 📋 ปล่อยเป็น idle เหมือน 🎨) — 🎨 park เพราะคลิปนั้น render
ทางอื่นไม่ได้แล้ว ส่วน 📋 คนอ่านบอร์ดแล้วเปลี่ยนใจกด 🎬 Pexels ได้ ถ้าไปเคลียร์ `script`
ปุ่มบน 2324 กลายเป็นปุ่มตาย = ตัดฟีเจอร์ในนามการแก้บั๊ก แถมคนที่ไม่กดอะไรเลยก็ยังดับบอทได้อยู่.
เลยปิดที่ invariant แทน: review เป็น wait ตัวเดียวที่ไม่มีอายุ. เพิ่ม `REVIEW_LIFETIME`
(env `REVIEW_LIFETIME_HOURS` default 6), `to_review()`, `review_expired()`, `stamp_review()`
ใน `state.py`; `review_at` เข้า `IDLE_FIELDS`; `_aged_out()` รับ `key=` เพราะ review คือ live
state ไม่ใช่ sub-record. sweep วางข้างๆ `parked_expired`/`clip_wait_expired` (เคลียร์ state
ก่อนส่งข้อความ ไม่งั้น sendMessage ช้า = tick ถัดไปทิ้งซ้ำ) → `drop_review()` บันทึก
`outcome="abandoned"`, retire ปุ่มเก่า, บอกในแชทว่า storyboard ยังรออยู่ / ยกเลิกฝั่งอังกฤษด้วย
ถ้ามี `pair`, และบอกว่า "ค้างอยู่ = รอบ /trends อัตโนมัติไม่ยิงเลย" เพราะ tick ถัดไปลิสต์ trends
จะโผล่เองภายใน 30 วิ (ไม่บอก = อ่านเหมือนบอททำอะไรเอง). ไม่มี `review_at` = ไม่หมดอายุ
(ไม่เดาอายุแล้วทิ้งงานคน) ปิดช่องด้วย `stamp_review()` ตอน startup. `README.md` เพิ่มย่อหน้า
+ แถว env; ไม่ใส่ `secrets.manifest.yaml` เพื่อให้ตรงกับ `FLOW_PARK_HOURS`/`STORYBOARD_CLIP_HOURS`
ที่ไม่ได้อยู่ในนั้น.

**เทสต์: 227 passed / 9 failed** — baseline HEAD = 219 passed / 9 failed failure list เดิมเป๊ะ
(Raqm/font 8 + `test_no_drawing_library_in_this_process`). เทสต์ใหม่ 8 ข้อ รวม
`test_every_entrance_to_review_starts_the_clock` ที่อ่านซอร์ส `main.py` แบบตัดช่องว่าง → เขียน
`mode="review"` หรือ `mode = "review"` ที่ไหนก็ตาม = แดง. ruff ไม่มี finding ใหม่ (เทียบแบบตัด
เลขบรรทัดแล้วเหมือนกันทุกบรรทัด). **venv:** `/tmp` เป็น symlink ไป `/private/tmp` บน macOS ทำให้
venv ที่สร้างใต้ `/tmp` พัง — `sys.prefix` ชี้กลับไป homebrew, `import pytest` ไม่เจอ แม้ `uv pip
install` จะสำเร็จ. ต้องสร้าง venv ใต้ real path (scratchpad ของเซสชัน) ถึงใช้ได้.

**สถานะ: ยังไม่ commit ไม่ deploy.** ค้าง 2 เรื่อง:
1. **เลข lifetime ยังไม่ฟันธง** — 6 ชม. (default ที่ใส่ไว้) กับ th slots `8,12,17` ที่ห่างสุด
   5 ชม. หมายความว่า review ที่เปิดหลังรอบหนึ่งนิดเดียว ยังกินรอบถัดไปได้ทั้งรอบ. อยากให้
   "เสียไม่เกิน 1 รอบ" ต้อง 4 ชม. รอคนเลือก (แก้ env ไม่ต้อง rebuild).
2. **deploy ไม่ได้ปลดล็อกรอบวันนี้** — `stamp_review()` รันตอน startup เท่านั้น: deploy โดยไม่กด
   🗑 = review ที่ค้างได้นาฬิกาใหม่นับจากตอน deploy แล้วหมดอายุอีก 6 ชม. ลำดับถูกคือ **กด 🗑
   ในมือถือก่อน** แล้วค่อย commit + deploy. (ยังไม่ได้ยืนยันว่าคนกด 🗑 แล้วหรือยัง)

ไฟล์ที่แก้รอบนี้: `app/state.py`, `app/main.py`, `tests/test_shorts_factory.py`, `README.md`.
แยกจากของค้างเซสชันก่อนที่ยังไม่ commit: `app/youtube.py` (+1 บรรทัด `containsSyntheticMedia`)
— คนละเหตุผล คนละคอมมิต ห้ามรวม.


## 2026-09-28 — เลือก model ของ mimo จาก dashboard

- ใหม่ `app/model_choice.py`: `/config/models.json` `{primary, fallback}` ลิสต์ปิด
  (`mimo-v2.5-pro`, `mimo-v2.5`) ว่าง = env เดิม, ไฟล์พัง = log warning แล้วใช้ env.
- `app/script.py`: ลบค่าคงที่ `PRIMARY_MODEL`/`FALLBACK_MODEL` ที่แช่ตอน import →
  เรียก `model_choice.primary()/fallback()` ทุกคำขอ (ไม่งั้นแก้แล้วต้อง restart).
  `mimo.py` ไม่แตะ (vendored จาก shared).
- `dashboard.py` + `settings.html`: dropdown 2 ช่องในฟอร์ม `/settings` เดิม (route
  เขียนยังมีอันเดียว เทสต์ WRITING_ROUTES ผ่าน), validate schedule+models ก่อนเขียน.
- เอกสาร: README, ADR 0009 amendment, root CLAUDE.md แถว shorts.
- เทสต์: +3 (dashboard save/reject ทั้งก้อน, บอทเห็นค่าใหม่ไม่ restart). ผล 231 passed,
  8 failed = baseline Raqm/font บน Mac เดิม. root tests 63 passed.
- ⚠️ commit `2b5f1e3` (docs(ink-reader), session อื่น) ลาก `app/script.py` + test 2 บรรทัด
  ของงานนี้ติดไปด้วย — ส่วนที่เหลือ commit `55c5ea5` pushed. **Deploy แล้ว 28/09**: บอทอ่าน model = mimo-v2.5-pro/mimo-v2.5 (env default), dashboard /settings มี dropdown.

### ต่อ: ลิสต์ model อัปเดตเอง
- ปัญหา: dropdown ฟิก `CHOICES` → ไม่เห็น mimo-v2.6-pro/v2.6-flash ที่ endpoint มีแล้ว.
- บอท (มีคีย์) ดึง `GET /models` ตอน start + ทุก 6 ชม. ใน poll loop (`spawn`, ครอบ
  `wait_for` 30 วิ) → กรอง asr/tts → เรียง natural ใหม่สุดก่อน → `/data/mimo_models.json`.
  dashboard อ่าน `:ro` (ไม่ต้องมีคีย์ ADR 0007 คงเดิม), โชว์เวลาที่ดึงล่าสุด. ดึงพัง = เก็บลิสต์เดิม.
- เทสต์ +3 → 234 passed / 8 failed (baseline).
- **สถานะปิดงาน 28/09:** commit `7b6b21b` pushed + deploy แล้ว. ยืนยันบน NAS: `/data/mimo_models.json`
  = v2.6-flash, v2.6-pro, v2.5, v2.5-pro (ดึง 12:06:57), dashboard `/settings` มี v2.6-pro.
  บอทยังใช้ `mimo-v2.5-pro` (ยังไม่มีใครเลือกใน dropdown).
- **ค้าง:** ยังไม่ได้ลอง v2.6 จริง — `reasoning_effort=low`/budget 600 วิ วัดบน v2.5; ควรลอง 1 คลิปมือ
  ก่อนปล่อยรอบอัตโนมัติ. ไม่ได้เปิดผ่าน nginx จากเบราว์เซอร์.

## 2026-09-28 ค้นเว็บก่อนเขียนสคริปต์ (Tavily) + แก้ด่านผลแข่งจับผิด
- ต้นเหตุ: หัวข้อ "…ดังไม่แพ้ตัว MV…" โดน `RESULT_TOPIC` ปฏิเสธเพราะคำ `แพ้` เปล่าๆ ข้อความ "(ไม่ได้ต่อเน็ต)" เป็นข้อความตายตัวของบอท ไม่ใช่ LLM ตอบ
- Phase 0 (3e1bb32): regex `(?<!ไม่)(?:ชนะ|แพ้)(?!ใจ|ทาง|ภัย|อาหาร|ยา|ฝุ่น|กุ้ง|นม)` + เทสต์ idiom ผ่าน/ผลแข่งยังโดน
- Phase 1+2 (5f69462, ADR 0014): `app/research.py` ยิง Tavily ด้วยหัวข้อตรงๆ (ไม่ให้ mimo คิด query — แพงเวลา 30-90 วิ) ≤5 ผล/3k ตัวอักษร → system message ใน `generate(facts=)`; `validate(facts=)` ตีกลับตัวเลข ≥2 หลักที่ไม่อยู่ใน sheet; รีวิวโชว์ 📎 3 ลิงก์ (unquote); แก้สคริปต์ใช้ sheet เดิม; manifest เก็บ `research`. หัวข้อผลแข่ง: ค้นเจอ = เขียน, ไม่เจอ = ปฏิเสธ (manifest `outcome=no_sources`), รอบอัตโนมัติ/ไม่มีคีย์ = ปฏิเสธก่อนค้น, `!` ข้ามได้เหมือนเดิม
- `generate()` ได้ `facts=` เฉพาะตอนมี sheet (เทสต์เก่า fake ไม่รับ kwarg นี้)
- Vault: `stacks.shorts_factory.tavily_api_key` (sops set) → manifest `TAVILY_API_KEY` → make secrets
- ผล: 245 passed / 8 failed baseline Raqm; root 63 passed; Tavily จาก Mac 1.9 วิ
- Deploy แล้ว: บน NAS `research.configured()=True`, ยิงค้นจากคอนเทนเนอร์ได้ลิงก์จริง
- ค้าง: ดูผลจริง ~10 คลิปว่าตัวเลขถูกตีกลับบ่อยจนเปลือง attempt ไหม; key เป็น `tvly-dev` (ถูกแปะในแชท — ควร rotate แล้ว `sops set` ใหม่)

### ต่อ: สคริปต์ไม่หายตอนกด render
- เดิม `do_render()` edit ข้อความสคริปต์ทับเป็น "📝 ชื่อ — กำลัง render" → หลังคลิปออกไม่มีบรรทัด 🗣 ให้ก๊อปไป `/say`
- ตอนนี้ edit เป็นสคริปต์เต็ม (+📎) ไม่มีปุ่ม footer = "🎬 กำลัง render — /say … แล้ว /redo" (`format_script(footer=)`), เทสต์ +1 → 246 passed / 8 baseline. รอบอัตโนมัติไม่เกี่ยว (ไม่มี message_id อยู่แล้ว สคริปต์ส่งแยกไม่ถูกทับ)
- **สถานะปิดงาน 28/09:** commits 3e1bb32, 5f69462, 55c0df7, 7cf52c2 pushed (main = 7cf52c2) + deploy แล้วทั้งหมด. ค้าง: rotate Tavily key (ถูกแปะในแชท) → `sops set` + `make secrets` + deploy; ดูผล research ~10 คลิป (ตีกลับตัวเลขบ่อยไหม); ยังไม่ได้ทดสอบ render/research ผ่าน Telegram จริง

## 2026-10-02 เสียงวรรคผิดที่ (ด้าน|ใน) → แปลง space ไทยเป็น comma
อาการ: "ด้านใน" อ่านเป็น "ด้าน" เงียบ แล้ว "ใน" (คลิป 20261002-073316-961 ลูกเห็บ). spoken ไม่มี space ระหว่างคำนั้น.
วัดด้วย WordBoundary + silencedetect: `th-TH-NiwatNeural` **ไม่หยุดตรง space** แต่ใส่ phrase break เองแล้วเลื่อนไป 1 คำ (`มาก ด้าน⟨0.34⟩ใน`, `แข็งเร็ว น้ำ⟨0.28⟩จะ`, `ต้นไม้⟨0.31⟩เลย`). deterministic ทุกรอบ, rate +0% ก็เป็น, ประโยคเดี่ยวสั้นไม่เป็น (ต้องมีบริบทยาว). word joiner U+2060/ZWSP ถูกตัดทิ้ง ไม่ช่วย.
แก้: `render._speakable()` ไทย → space ทุกตัวเป็น `", "` (ยกเว้น space หน้า ๆ และหลัง comma). comma ถูกเคารพ pause ลงตรงที่สคริปต์เว้น, ไม่มี break กลางคำ. แลก: ยาวขึ้น ~6% (58.5→62.3 วิ คลิปนั้น). SentenceBoundary 6/6, `narrate()` alignment ผ่านกับเสียงจริง.
`_tts_text()` แทน say.json **ก่อน** `_speakable` แล้ว (key มี space ยัง match).
เทสต์: 248 pass, 8 fail = baseline Raqm/font บน Mac. commit + deploy แล้ว (grep THAI_SPACE ในคอนเทนเนอร์ยืนยัน).
ค้าง: ฟังคลิปจริงรอบถัดไป ถ้า pause ถี่ไปจนเหมือนอ่านทีละท่อน → ทางเลือกคือให้ prompt เว้นวรรคน้อยลง (เฉพาะจุดหายใจจริง).
- **สถานะปิดงาน 02/10:** commits ff07168 (fix) + b45d67f (notes) pushed + deploy แล้ว. ค้าง: ฟังคลิปจริงรอบถัดไป.

## 2026-10-03 — รอบอัตโนมัติค้นเว็บได้แล้ว
ปัญหา: auto-pick สุ่มได้ "RoV Pro League ... ทีมไหนเข้ารอบ" → ด่าน `RESULT_TOPIC` ปฏิเสธทันทีเพราะ `auto=True` (ไม่ค้นเลย) ทั้งที่กดเองจะค้น Tavily ก่อน.
แก้: `make_script()` ตัด `auto or` ออก — รอบอัตโนมัติผ่าน research เหมือนกดเอง, ค้นไม่เจอยังปฏิเสธตามเดิม (`outcome=no_sources`). ข้อความปฏิเสธเปลี่ยนเป็น "ค้นเว็บไม่เจอแหล่งอ้างอิง". เทสต์ unattended แยกเป็น 2 (ค้นเจอ=เขียนจาก facts / ไม่เจอ=ปฏิเสธ).
เทสต์: 248 pass, 8 fail = baseline. commit b7abaf7 pushed + deploy แล้ว (grep ในคอนเทนเนอร์ยืนยัน). ค้าง: ดูรอบอัตโนมัติถัดไปที่สุ่มได้หัวข้อทรงผลแข่ง.
- **สถานะปิดงาน 03/10:** b7abaf7 + dab2230 pushed, deploy แล้ว. ค้าง: ดูรอบอัตโนมัติถัดไปที่สุ่มได้หัวข้อทรงผลแข่ง.

## 2026-10-08 — สรุปคำที่ควรฟังตรวจหลังเขียน Script

- ผู้ใช้ขอรายการตัวย่ออังกฤษ/คำทับศัพท์ที่ควรลองฟังเป็นพิเศษ และอนุมัติแบบส่ง
  checklist แยกหลัง Script ในแชทนี้แล้ว. Spec/plan อยู่ที่
  `docs/superpowers/specs/2026-10-08-shorts-factory-pronunciation-checks-design.md` และ
  `docs/superpowers/plans/2026-10-08-shorts-factory-pronunciation-checks.md`.
- ใหม่ `app/pronunciation.py` (stdlib): ตรวจ optional metadata ของแต่ละ Card
  (`term`, `spoken`, `kind`) ต้องมีคำใน narration/คำอ่านใน spoken จริง. ข้อมูลพัง
  ข้ามได้ ไม่เสีย model retry หรือ reject Script ที่ดี. คัดคำทับศัพท์ไทยจาก model
  metadata และมี Latin fallback สำหรับข้อมูลเก่า/ตกหล่น. ไม่ดึง query/code/hashtags
  ที่ไม่ได้พูด. ไม่เดาคำอ่าน; ถ้าไม่มีคู่ใช้ spoken ของ Card เป็นบริบทให้คนหา.
- รวมคำซ้ำและ Card ที่พบ (เริ่มที่ 1); คำเดียวกันคนละคำอ่านแสดงแยก. เรียง
  ตัวย่อ/ชื่อรุ่นก่อนชื่อเฉพาะและคำทับศัพท์. รองรับไทย/อังกฤษ; EN fallback ไม่เตือน
  ทุกคำธรรมดา. ครอบคลุมตัวย่อมีจุด, `2FA`, `3D`, `4K`, `GPT-4`, `F-35`,
  `C++`, `C#`, `C++17` และชื่อหลายคำ.
- `script.py` ขอ metadata ในคำตอบ Script เดิมทั้ง TH/EN ไม่เพิ่ม model call;
  sanitize ใน validate. `main.py` normalize ก่อนเก็บ Manifest และส่ง 🎧 แยก
  หลังรีวิว Script สำเร็จ/แก้สำเร็จ/คืน Script เก่าเมื่อแก้พัง/auto-pick.
  Metadata อยู่ใน Script → state/Manifest เก็บตามเดิม ไม่เพิ่ม DB/dependency.
- ไม่แตะ review keyboard/message id; ข้อความรายการไม่หายตอน render ปลดปุ่ม.
  ใช้ `say()` แบ่งข้อความ; formatter wrap บรรทัด >4096 ก่อนส่งเพราะ transport เดิม
  ตัดหางบรรทัดยาว. ไม่แก้ shared vendored สำเนา. ส่งพัง log แล้ว render ต่อได้.
  Auto set mode=rendering ก่อน await ส่ง checklist กันคนพิมพ์แก้หรือ `/redo`
  ซ้อนระหว่างส่ง; manual ยัง review ตามเดิม.
- รายงานระบุว่าเป็นคำจากข้อความ ยังไม่ได้ตรวจเสียงจริง และ `/say` override
  อาจเปลี่ยนคำอ่านตอน render. รายการว่างไม่อ้างว่าเสียงผ่าน. README และ `/help`
  อธิบายใช้ฟังคลิปแล้ว `/say` + `/redo`; ไม่เพิ่ม preview/timestamps/dashboard
  หรือ automatic pronunciation fix.
- ตรวจแบบ test-first: เทสต์ใหม่รวม 28 ข้อผ่าน. ชุด pronunciation ที่เลือกด้วย
  `-k pronunciation` = **29 passed** (รวมเทสต์เก่า 1 ข้อ). Regression ครอบคลุม
  invalid/invented metadata, dedup/different readings, fallback ทั้ง Locale,
  fresh/revision success+failure/auto, review id/ปุ่ม, send failure, auto busy
  และข้อความ/bรรทัดยาวส่งครบผ่าน HTTP MockTransport ของ transport จริง.
- ก่อนแก้ทั้งชุด **247 pass / 9 fail** ใน sandbox: 8 Raqm/font baseline + 1
  TTS DNS/network. TTS test เดิม rerun นอก sandbox = **1 pass**. หลังแก้รัน
  ทั้งชุดพร้อม network = **276 pass / 8 fail** (Raqm/font baseline เดิม),
  Starlette/anyio deprecation warning เดิม 1 ข้อ. ไม่มี failure ใหม่จากฟีเจอร์.
- `tests/test_shared_sync.py`: **5 pass**. Ruff ไฟล์ใหม่ 2 ไฟล์ผ่าน; เทียบกับ HEAD
  สำหรับ main/script/test เดิม = findings 3/3/16 เท่าเดิม ไม่มีเพิ่ม. `git diff --check`
  ผ่านก่อนบันทึก memory และตรวจอีกครั้งหลังบันทึก. Code reviewer พบ fallback
  ตัวเลขนำหน้าและ suffix C++/C# → แก้+เทสต์แล้ว; re-review **ไม่มี finding ค้าง**.
- Docker local ไม่มี daemon/socket จึงไม่ได้รัน Linux/Raqm suite ใน image และ
  ยังไม่ได้ลอง Script/คลิปจริงผ่าน Telegram. ค้าง: commit/deploy และ smoke test
  Topic ที่มีตัวย่อ/คำทับศัพท์หลัง deploy (ต้องเช็กซอร์สใน container ตาม memory เดิม).
- **สถานะตามจริง:** ฟีเจอร์อยู่ local working tree; **ยังไม่ commit, push หรือ deploy**.
  ไม่แตะงาน news-feed ที่แก้อยู่พร้อมกัน และไม่ได้ส่งข้อความไป Telegram จริง.

### ต่อ: commit → merge main → push → deploy เสร็จ 2026-10-08

- ผู้ใช้สั่ง `commit push deploy merge เข้า main` และให้ทำต่อจนจบ. Checkout ร่วม
  อยู่ `codex/news-feed-modern-dashboard` ซึ่งมีงาน news-feed ค้าง → สร้าง managed
  worktree แยก `~/.codex/worktrees/shorts-pronunciation-release/centralized-nas-container-management`
  จาก main แล้ว copy เฉพาะ 10 ไฟล์ของงานนี้ พร้อม config deploy ที่ gitignored.
- ครั้งแรก automatic approval review หยุดก่อน stage เพราะ usage limit ของ reviewer;
  ไม่ได้รันคำสั่ง. หลังผู้ใช้ให้ทำต่อ stage/commit ผ่านระบบอนุมัติเดิมสำเร็จ.
- Commit **`eb474e5`** `feat(shorts-factory): add pronunciation review checklist`
  รวม code/tests/README/spec/plan/memory 10 ไฟล์ ไม่มี co-author trailer และไม่มี secret.
  merge fast-forward เข้า **main** แล้ว push origin/main สำเร็จ.
- ยืนยัน fresh tests ใน release worktree: pronunciation **29 pass** + shared-sync
  **5 pass**, `git diff --check` ผ่าน. ก่อน deploy บอท mode=idle.
- Deploy จาก main checkout สะอาดด้วย `./scripts/deploy.sh -s shorts-factory -y`
  สำเร็จ (24s). Script upload repository main/config ตาม flow เดิมและ restart
  เฉพาะ stack shorts-factory: bot/dashboard/nginx. ไม่ deploy โค้ด news-feed
  ที่ยังไม่ commit จาก checkout ร่วม.
- ยืนยัน **ใน container**: SHA-256 ของ `/app/app/{main,script,pronunciation}.py`
  ตรง release source; prompts TH/EN มี pronunciation_checks; checklist smoke
  เก็บ CPU/2FA/C++ ได้; Raqm=True. Dashboard `/healthz` = ok.
  3 containers running, restart counts=0, ไม่มี traceback/error ใน log หลัง restart.
- ทดสอบ image ที่ deploy แล้วใน disposable container แยกจาก live data:
  **283 pass / 1 deselected** เมื่อปิด network และรัน TTS จริงที่แยกไว้ด้วย network
  **1 pass / 283 deselected** → **ทั้ง 284 ข้อผ่าน**. Starlette/anyio warning เดิม
  1 ข้อในแต่ละ run; ปัญหา Raqm/font บน Mac ทั้ง 8 ข้อไม่เกิดบน NAS.
- อัปเดต index/log/spec/plan ตามผล release; code commit อยู่ main/GitHub และ
  production ใช้ฟีเจอร์ใหม่แล้ว. สำเนา source diff ใน checkout news-feed เดิมเก็บไว้
  เพื่อไม่แก้ branch ของงานที่ทำพร้อมกัน; main ที่ worktree แยกมี commit นี้แล้ว
  ห้าม commit diff ซ้ำโดยไม่เทียบ main. Config secret ที่ copy เป็น gitignored ทั้งหมด.
- **สถานะ:** commit + merge main + push + deploy สำเร็จ. ค้างเฉพาะผู้ใช้เลือก Topic
  จริงแล้วฟังคลิปจาก Telegram; ยังไม่ได้สร้าง Topic/ส่งข้อความทดสอบเข้าบอทจริง.

### ปิดงานตามคำสั่ง “จบงาน” — 2026-10-08

- เสร็จ: checklist คำออกเสียงแยกหลังเขียน/แก้ Script พร้อมคำอ่าน, Card, เหตุผล,
  รวมคำซ้ำ และ fallback ตรวจคำอังกฤษที่ตกหล่น; ฟีเจอร์ commit `eb474e5` อยู่ main.
- สถานะจริง: merge main + push + deploy สำเร็จ; commit บันทึก release `aea0937`
  อยู่ main/origin แล้ว. ตรวจ checkout release ก่อนปิดงาน: clean, HEAD = origin/main.
- ผลตรวจ: production image ผ่านทั้ง 284 tests (283 offline + TTS จริง 1),
  shared-sync 5 pass, pronunciation 29 pass, ไม่มี Ruff finding ใหม่.
  ซอร์สใน container ตรง release; dashboard health ok และทั้ง 3 containers running.
- อัปเดต `.notes/00_INDEX.md` และ log นี้สำหรับปิด session; เปลี่ยนเฉพาะ memory
  จึงไม่ต้อง deploy ซ้ำ. เก็บงาน news-feed ใน checkout ร่วมไว้ตามเดิม.
- งานพัฒนาหรือ deployment ไม่มีค้าง. การฟังคลิปจริงผ่าน Telegram รอผู้ใช้เลือก
  Topic ครั้งถัดไป; รายการนี้สรุปจากข้อความ ไม่ได้ยืนยันคุณภาพเสียงจริง.

### ต่อ: คืน main ให้ terminal และล้าง branches — 2026-10-08

- ผู้ใช้ switch main ไม่ได้ เพราะ main ถูก checkout ใน managed release worktree;
  Git ไม่อนุญาตให้ checkout branch เดียวกันในสอง worktrees พร้อมกัน.
- ตรวจ checkout หลัก/release ว่า clean; config ignored ทั้ง 29 ไฟล์ตรงกับ checkout
  หลัก ไม่มี ignored file อื่นที่ต้องเก็บ. ปลด release เป็น detached HEAD, switch
  checkout หลักเข้า main แล้ว archive release worktree ด้วย Codex native tool สำเร็จ.
- สำรองทุก refs/history ก่อนลบด้วย Git bundle และตรวจ `git bundle verify` ผ่าน:
  `.git/branch-cleanup-backups/20261008T095910Z/branches.bundle` (28,874,947 bytes)
  กับ manifest รายชื่อ refs/hash ในโฟลเดอร์เดียวกัน. Backup อยู่ local ใน .git.
- ลบ 17 branches local และ 1 branch remote (`codex/news-feed-modern-dashboard`)
  ตามคำสั่งผู้ใช้; remote delete มี lease ตรวจ hash กันลบ commit ที่เปลี่ยนระหว่างทำ.
  Branch ที่มี commit ไม่อยู่ main ยังเรียกคืนจาก bundle ได้. Commit `bb2ca52`
  บน branch news-feed มี tree ตรง main `b437d5c`; ไม่ต้อง merge โค้ดซ้ำ.
- ผลตรวจหลังลบ: local + origin เหลือ main เท่านั้น, worktree list เหลือ checkout
  หลักเดียว และ main ตรง origin/main. ฟีเจอร์ shorts ยังอยู่ main/deploy ตามเดิม.
- การรอบนี้เปลี่ยน Git refs/checkout และ memory เท่านั้น; ไม่แก้ app ไม่ deploy ซ้ำ.

### ปิดงาน Git cleanup ตามคำสั่ง “จบงาน” — 2026-10-08

- บันทึก cleanup commit `8b55c6a` push เข้า main แล้ว. ตรวจก่อนปิด: checkout
  หลัก clean, main = origin/main และเหลือ worktree หลักเพียงแห่งเดียว.
- Local/GitHub เหลือ main; release worktree archive แล้ว. Backup branches และ
  manifest คงอยู่ใน `.git/branch-cleanup-backups/20261008T095910Z/`.
- อัปเดต index/log ทั้งสอง stack สำหรับปิดงาน. ไม่มี Git cleanup ค้าง;
  production ใช้ release เดิม งานรอบนี้แก้ memory จึงไม่ deploy ซ้ำ.

## 2026-10-09 — เริ่ม redesign dashboard / mockup review

- ผู้ใช้ขอ dashboard modern และคำแนะนำ feature; อนุมัติ browser mockup ก่อนลงโค้ดจริง.
- อ่าน stack memory/ADR และตรวจ templates/static/dashboard/settings/test เดิม.
  เสนอ 3 แนว: Creator Studio (แนะนำ charcoal/amber), Clean Light, Data Ops.
- ทำ mockup 5 หน้าใน `.superpowers/brainstorm/93903-1791514771/` (gitignored):
  library, clip detail, experiments, recorded state, settings. ข้อมูลทั้งหมดสมมติ;
  search/channel/status/theme/navigation ทำงานใน browser, save เป็นการจำลอง.
  ตัวเลือกสไตล์บันทึกผ่าน visual companion. `state/server-info` เก็บ local URL;
  screenshots desktop/mobile/light อยู่ใต้ session เดียวกัน. เปิดใน Codex browser
  ให้ผู้ใช้รีวิวและคง tab เป็น deliverable.
- เขียน draft design/spec ที่
  `docs/superpowers/specs/2026-10-09-shorts-factory-modern-dashboard-design.md`.
  ตรวจ scope/data semantics/security boundaries/missing-data handling แล้ว.
- พบจุดปรับในโค้ดเดิม: KPI หน้าแรกรวมช่องแต่ Gate default ไทย; percent label
  ควรเป็น average viewing percentage; Settings ไม่เก็บ invalid edits เมื่อ redraw;
  Card index ควรเริ่ม 1 และ state file ไม่ใช่ heartbeat. รวมใน draft scope.
- Feature ที่แนะนำรอบนี้: ค้นหา/กรอง/เลือกช่อง, metrics แยกช่อง, script copy,
  pronunciation checklist ใน detail และ feedback ของฟอร์ม. งานต่อยอด:
  local MP4/thumbnail preview (ต้อง mount/serve output แยก), real heartbeat/job stages,
  distribution analysis/recommender หลังผ่าน Gate. ไม่มีการเพิ่ม write route หรือ
  credential/PIL/edge_tts ให้ dashboard ใน proposal.
- Baseline `PYTHONPATH=shorts-factory python3 -m pytest .../test_dashboard.py`:
  17 pass / 5 fail เพราะ system Python ขาด python-multipart (error แจ้งตรงกัน).
  เติมเวอร์ชันที่ requirements pin ไว้ `0.0.20` เฉพาะ target
  `/tmp/shorts-factory-dashboard-review-deps`, rerun dashboard suite = **22 pass**.
  ไม่แก้ requirements/application เพื่อปัญหา environment นี้.
- Browser ตรวจ mockup navigation 5 หน้า, search RAM, สลับ TH/EN พร้อม KPI,
  settings simulated save, light/dark; library ที่ 390/320/768px มี scrollWidth
  เท่ากับ viewport. JS `node --check` ผ่าน; console warn/error ว่าง.
  การตรวจเหล่านี้เป็น mockup/baseline ไม่ใช่การ verify redesign production.
- **สถานะจริง:** production code ยังไม่ถูกแก้; spec/index/log อยู่ local และยัง
  **ไม่ commit, push หรือ deploy**. รอผู้ใช้เลือกแนวและอนุมัติ written scope ตาม
  brainstorming gate ก่อน implementation plan. งานยังไม่ปิด.
- ตรวจและอัปเดตทั้ง stack index/log. ไม่แตะ dirty edit ของงาน hermes ที่มีอยู่
  (`hermes-agent/docker-compose.yml`, `scripts/update-hermes.sh`), ไม่มี memory ที่ root `.notes/`.

## 2026-10-09 — Creator Studio 01 implementation (ก่อน final review)

- ผู้ใช้อนุมัติ Creator Studio และ scope ด้วย “จัด 01 ได้เลย”; ไม่ถามอนุมัติแบบซ้ำ.
- สร้าง managed worktree `shorts-creator-studio`, branch `codex/shorts-factory-creator-studio`
  จาก main. Design/plan commit `fc4810d`; ไม่แตะงาน Hermes ใน checkout หลัก.
- ใช้ FastAPI/Jinja เดิม จัดครบ 5 views: sidebar/mobile nav, charcoal/amber + light,
  metrics/Gate/schedule ต่อช่อง, library search/status/channel, decorated script title covers.
- แก้ backend presentation ให้ TH/EN ไม่ปน, None ไม่กลายเป็น zero, unknown outcome ยัง
  filter ได้; failure filter ใช้ชื่อรวมแต่แถวเก็บสาเหตุเฉพาะ. Clip detail มี latest/old drafts,
  text-only pronunciation checklist, 1-based Cards, copy feedback, sanitized HTTP(S) sources.
- Experiments คง tally/verdict/threshold เดิม และรอ channel Gate ก่อนแสดง verdict ผู้ชนะ.
  State แสดง recorded mode/waits/raw unknown fields ไม่อ้าง live heartbeat.
- Settings คงชื่อ field/POST route, validate ทั้ง schedule/models ก่อนเขียน; validation fail
  เก็บค่า raw ทั้งฟอร์มรวม unknown model ที่ escape แล้ว. README dashboard ปรับให้ตรงจริง.
- Regression tests observed red ก่อนแก้พฤติกรรม. Latest command:
  `PYTHONPATH=/tmp/shorts-factory-dashboard-review-deps:shorts-factory python3 -m pytest
  shorts-factory/tests/test_dashboard.py shorts-factory/tests/test_dashboard_studio.py
  shorts-factory/tests/test_pronunciation.py -q --tb=short` → **56 passed**.
  Root shared-sync แยกรันเพื่อเลี่ยง package `tests` ชื่อชนกัน → **5 passed**.
- Browser actual app กับ isolated synthetic data: search+status combined, no-results/reset,
  channel-specific KPI, copy success/clipboard content, old drafts/checklist disclosures,
  settings rejected raw values preserved and both stored files unchanged, save success,
  empty views, 404, light/dark และ no-JS (local CSP script-src none wrapper) ผ่าน.
  ทั้ง 5 หน้าใน 1440/768/390/320px scrollWidth=viewport; keyboard skip link โฟกัส main
  ได้, outline3px. เก็บ desktop/mobile/light screenshots ใน ignored `.superpowers/sdd/screenshots/`.
  Main preview console warn/error ว่าง; no-JS wrapper มี intentional CSP messages.
  Targeted Ruff 0.9.10 (temp dependency target) ผ่านหลังจัด imports/fixture aliases; ไม่เพิ่ม dependency ใน repo.
- Frontend task reviewer พบ P2 target เล็ก; workerแก้ shared controls/disclosures/mobile links
  ≥44px. Browser computed theme44/summary44/nav49.5; re-review approved. Node syntax,
  7 Jinja template parses, denied-storage theme VM checks และ diff-check ผ่าน.
- **สถานะจริง:** feature source/README/notes อยู่ branch นี้, final whole-branch review ยัง pending.
  ไม่ merge, push หรือ deploy. Production ใช้ release เดิม. Local preview `127.0.0.1:8071`
  ไม่ใช่ NAS; temporary data/config/scripts/screenshots เก็บ `.superpowers/sdd/` (ignored).
  ยังไม่มี real MP4 preview/thumbnail/heartbeat; เสนอเป็นงานถัดไป.
- อัปเดต index/log ใน stack เท่านั้น. No bot/credentials/compose/media route/dependency edits.

### Creator Studio — final review fixes

- Reviewer พบ Important/P2 สองจุด ไม่มี Critical: parked headline ขยาย full script/prompt,
  และ experiment arm/explore/category แสดง0เมื่อไม่มี Day7 views.
- แก้ presentation เท่านั้น: headline เหลือ scalar facts, full state/nested payload อยู่ใน
  collapsed raw disclosure; measured subset ใช้ tally/by_category เดิม เพิ่ม display_views
  และ measured coverage. Original counters/eligibility/threshold/verdict inputs ไม่เปลี่ยน.
- เพิ่ม regressions: red7failก่อนแก้ → targeted7pass; ขยาย partial-coverage/eligibility/category
  precedence test. Final dashboard/studio/pronunciation **64 passed in2.24s**; shared-sync5pass
  เดิมยังเกี่ยวข้อง → รวม69. Targeted Ruff/node/7Jinja/diff checks ผ่าน.
- Browser fixtureมี parked12Cards + long prompt/footage จริง: raw markerไม่อยู่ visible main,
  ยังอยู่ full disclosure และเปิดแล้วเห็น; /now และ /experiment ที่320/390/768/1440px
  ไม่มี horizontal overflow. ดู unavailable arm/explore กับ partial-category coverage แล้ว.
- ซอร์ส/README/notes fix รวมใน commit รอบนี้ หลัง feature `d85a546`.
  Focused re-review ยัง pending; ไม่ merge/push/deploy.

### ปิดงาน Creator Studio / main release — 2026-10-09

- ผู้ใช้สั่งทำให้จบ, commit เข้า main, push, deploy และลบ worktree แล้วสั่ง “จบงาน”.
  Focused re-review ที่ `66d2abd` ผ่าน: P2 ทั้งสองข้อแก้ครบ ไม่มี finding ใหม่.
- Merge branch `codex/shorts-factory-creator-studio` เข้า main ด้วย merge commit
  `565de60`, push origin/main สำเร็จ. Main เดิมมีงาน ai-deck/Hermes ที่ commit แล้ว;
  เก็บงาน Hermes ที่ยัง dirty ทั้งสามไฟล์ไว้ตามเดิม ไม่ stage/revert/stash.
- ก่อน merge สำรอง primary design-stage index/log/spec drafts ของงานนี้ แล้วล้าง
  เฉพาะ drafts ของ shorts เพื่อให้ merge ได้. เก็บ ignored review reports, screenshots,
  fixtures และ scripts ใน checkout หลัก `.superpowers/sdd/shorts-creator-studio/`.
- ตรวจ merged main: dashboard/studio/pronunciation **64 passed in 3.73s**,
  shared-sync **5 passed in 0.12s**, targeted Ruff, node syntax และ diff checks ผ่าน.
  Browser preview จาก main เปิดได้และใช้ demo data/config ที่แยกจาก NAS.
- NAS preflight bot mode=idle, 3 containers running/restart=0. Tag images เดิม
  `shorts-factory-rollback-{bot,dashboard}:creator-studio-20261009` และ backup source
  `/tmp/shorts-creator-studio-before.tar` แบบ root-only สำหรับ rollback.
- Upload `git archive 565de60 shorts-factory` ผ่าน tar+SSH เฉพาะ committed stack;
  ไม่ upload dirty Hermes, stack อื่น, mockup หรือ local fixtures. Existing `.env` และ
  nginx/.htpasswd checksum ไม่เปลี่ยน. Build image ล่วงหน้าขณะบริการเดิมยังทำงาน.
- Disposable image ไม่มี credentials/data mounts และปิด network: **307 passed /
  1 deselected in 12.98s**, Raqm=True. เว้น `test_narration_is_one_take_with_a_start_per_card`
  ซึ่งเรียก TTS จริง; รอบ UI นี้ไม่แก้ TTS/bot. Starlette/anyio deprecation warning เดิม 1 ข้อ.
- Deploy ด้วย `scripts/deploy.sh --restart-only -s shorts-factory -y` สำเร็จ (14s),
  maintenance window ตาม flow เดิม; restart เฉพาะ bot/dashboard/nginx ของ stack นี้.
- ยืนยันใน live containers: app source ทั้ง **34 ไฟล์** ใน bot และ dashboard ตรง main;
  ทั้ง 3 running/restart=0, recent error/traceback count=0. `/data:ro`, `/config:rw`,
  ไม่มี credential env ใน dashboard. Existing secret/auth files checksum ยังเดิม.
- GET app ภายใน live dashboard: library, existing clip detail, experiment, now,
  settings, healthz และ CSS/JS รวม 8 paths = **200**. Nginx unauthenticated GET 8 paths
  รวม assets/healthz/detail และ POST/settings = **401**. ไม่เขียน production settings.
- ข้อจำกัด smoke: SSH TCP forwarding ถูก NAS policy ปิด จึงใช้ SSH-run proxy check
  บน loopback NAS. บัญชี Basic Auth ที่ deploy เดิมไม่ตรง user/password ใน vault;
  local htpasswd ตรง NAS และไม่เปลี่ยนจากก่อน release. จึงยังไม่ได้ยืนยัน authenticated
  nginx 200 ด้วย vault credentials. ไม่มีการเปลี่ยน auth/credential เพื่อทดสอบ.
  ถ้าจะจัดการความต่างนี้ ให้เป็นงาน sync บัญชีเดิมกับ vault ที่ผู้ใช้อนุมัติแยก.
- Archive managed worktree ผ่าน Codex native tool สำเร็จ; attachment เปลี่ยนเป็น
  archived_worktree, working directory หาย และ `git worktree list` เหลือ checkout หลัก.
  ลบ local feature branch ด้วย `git branch -d` หลังยืนยัน merged ancestry แล้ว.
  ซอร์สอยู่ main/GitHub; ignored artifacts เก็บไว้แล้ว. Local preview ย้ายไปรันจาก main
  ที่ `http://127.0.0.1:8071/`, ใช้ synthetic fixtures เดิมและเก็บ tab เป็น deliverable.
- อัปเดต stack index/log ทั้งคู่และ spec/plan สำหรับปิดงาน; ไม่มี memory ที่ root `.notes/`.
  ไม่มี implementation/deployment ค้าง. งานแนะนำถัดไป: real MP4/thumbnail preview และ
  heartbeat/job timestamps; pronunciation checklist ยังเป็นการตรวจจากข้อความ ไม่ได้ฟังเสียงจริง.

## 2026-10-13 — `/shop` Product Clips (ADR 0015) — commit `3c8d73b` pushed, ยังไม่ deploy

ที่มา: บัญชี Shopee Affiliate ไม่มีสิทธิ์ Open API (ดู `shopee-short/.notes/`) ผู้ใช้เลือกให้บอททำคลิปสินค้าแล้วโพสต์เอง.
ทำ preview layout ใน container ก่อน (รูปจริง+พื้นเบลอ, ป้ายส้มบน, ซับฝังล่าง, การ์ดท้ายราคา) ผู้ใช้อนุมัติ + ขอเสียงผู้หญิง.

**ทำ**
- `docs/adr/0015-product-clips-are-a-mode-of-shorts-factory.md` + CONTEXT.md (Product Brief/Pitch/Beat/Product Clip)
- `app/shop.py`: Pitch prompt + `validate()` (lines ต่อกัน = narration, ความกว้างวัดพิกเซลที่ 54px, ตัวเลขทุกตัวรวมหลักเดียวต้องอยู่ใน Brief ไม่นับเลขในลิงก์, spoken เก็บตัวเลขเป็นเลขอารบิกและต้องตรง narration, ห้าม %, ห้าม ครับ, ห้ามลิงก์), `generate()` retry ส่งเหตุผลกลับโมเดล budget = `mimo.budget()`, caption บังคับ `#ad`
- `app/shop_render.py`: photo layer (Ken Burns) + text layer นิ่ง overlay, การ์ดท้ายวางตาม textbbox
- `render.py`: `voice=` override ใน narrate/speak/_narration_track (default เดิม)
- `state.py`: `SHOP_MODE`/`HOLDING_MODES`, open/phase/close/expired/recover; `to_idle` เคลียร์ `shop`
- `main.py`: `/shop`, route รูป (`photo` + `document` image/*) ก่อน branch footage, เลขรูปจองตามลำดับ update (โหลดขนานไม่สลับ), ปุ่ม `shop:<go|render|drop>:<id>`, 5 จุดเช็ค busy → `HOLDING_MODES`, startup recover, loop expiry
- `backfill.py` ข้าม `/output/shop/`
- เทสต์ `tests/test_shop.py` 37 ข้อ

**ตรวจ**
- Image เดิม + โค้ดใหม่ mount ro, `--network none`: **345 passed / 1 deselected** (TTS จริง); root tests 63 ผ่าน; ruff clean (main.py เหลือ 3 ข้อเดิม)
- E2E จริงใน container ชั่วคราว (env จริง ไม่แตะบอท): รอบแรก count 24 ตัวอักษรตีกลับ 2 ครั้งแล้วหมดเวลา 480s → เปลี่ยนเป็นวัดพิกเซล + budget 600; รอบสอง Pitch ผ่าน แต่ edge-tts `NoAudioReceived` หลัง retry ครบ (อาการเดิมของ endpoint); รอบสาม **Pitch 46s, render 122s, คลิป 29.6s 1080x1920** เสียง Premwadee
- เจอบั๊กการ์ดท้าย "฿499 ลด 40%" ทับ "฿299" → วางตาม textbbox แล้ว render ตรวจทั้งมี/ไม่มีราคาเดิม ผ่าน

- รีวิวรอบสองแก้ 4 จุด: กดซ้ำ ✅/🎬/พิมพ์แก้ = claim phase ก่อน spawn (เดิมเขียน/render ซ้อนได้), restart กลางงาน → ส่งปุ่มกลับให้ + `/shop` ตอนเปิดค้าง = โชว์ปุ่มอีกรอบ (เดิมติดอยู่ใน mode shop ไม่มีปุ่ม 6 ชม.), ชื่อรูปใช้ counter `seq` ไม่ใช่ len (โหลดพังแล้วชื่อชนทับไฟล์), รับไฟล์เฉพาะ jpeg/png/webp (HEIC จาก iPhone ผ่าน image/* แต่ Pillow เปิดไม่ได้) + dashboard label `shop`
- **ยังไม่มีใครฟังเสียงจริง**: Pitch ให้ `spoken` เก็บเลขอารบิก (ต่างจาก explainer ที่ให้เขียนเป็นคำ) — ต้องฟังว่า "299 บาท" / "5.3" / "IPX5" อ่านถูก

**ค้าง**: commit (stage เฉพาะไฟล์งานนี้ — tree มี hermes + nas-rails ของ session อื่น) → deploy แบบ `git archive <commit> shorts-factory` + `deploy.sh --restart-only -s shorts-factory -y` (เช็ค mode=idle ก่อน) → ผู้ใช้ลอง `/shop` จริงจากมือถือ

- Commit `3c8d73b` เข้า main + push (stage เฉพาะไฟล์งานนี้; hermes/.codex/nas-rails ของ session อื่นไม่ได้รวม). **ยังไม่ deploy** — ผู้ใช้ขอไปทำใน DSM เองก่อน.

### 2026-10-14 — คู่มือ `/shop` + ปิดงาน
- เขียน `shorts-factory/docs/shop-guide.html` (ไทย, ไฟล์เดียวไม่พึ่ง CDN, รูป 4 เฟรมจากคลิปทดสอบจริงฝัง base64 ~76KB, light/dark): เตรียมของในแอป Shopee → ขั้นตอนในบอท → อ่านสคริปต์ → โพสต์ที่ไหน (Shorts ลิงก์กดไม่ได้) → เหตุผลที่โดนตีกลับ → แก้ปัญหา → Sub ID. ลิงก์จาก README
- ตรวจด้วย headless Chrome 900px ครบ (420px โดน crop เพราะ Chrome Mac clamp ~500px ไม่ใช่ layout)
- ยืนยันกับผู้ใช้: deploy รอบนี้ **ไม่ต้องทำอะไรใน DSM** (compose/Dockerfile/requirements/secrets/nginx ไม่เปลี่ยน, `/volume1/shorts:/output` rw อยู่แล้ว)
- **สถานะ: ยังไม่ deploy** — ผู้ใช้จะบอกเอง. ค้าง: deploy, ฟังตัวเลขในเสียง, RP `:15069`/`:15067` (ผู้ใช้ทำเองใน DSM)

## 2026-10-14 — render ล้ม edge-tts 403

อาการ: รอบอัตโนมัติ (จับผิดภาพ) render ล้ม `403, message='Invalid response status', url='wss://speech.platform.bing.com/...Sec-MS-GEC-Version=1-143.0.3650.75'`.

- เวลา NAS/container ตรง UTC (ไม่ใช่ clock skew)
- edge-tts 7.3.0/7.3.1 ออก 13/10 — ทดสอบบน workstation: **7.2.8 = 403, 7.3.1 = ได้เสียง** (th-TH-NiwatNeural). ต่างกันที่ `drm.py` (token hash ใหม่) + `SEC_MS_GEC_VERSION` `1-`→`2-`; `communicate.py`/`submaker.py`/`__init__` identical = ไม่ต้องแก้โค้ด
- bump `requirements.txt` → `edge-tts==7.3.1` (**ยังไม่ commit**)
- คอนเทนเนอร์ที่รันอยู่ = image 09/10 ยังไม่มี `/shop`, state idle. hot-patch pip ในคอนเทนเนอร์ถูก auto-mode classifier บล็อก → รอผู้ใช้เลือกทาง

**ค้าง**: แก้บน NAS (hot-patch หรือ deploy เต็มที่พ่วง `/shop`), commit pin bump, deploy `/shop` เดิม

**ปิดงาน 2026-10-14**: NAS ยังไม่ได้แก้ (บอทยัง render ไม่ได้), pin bump + notes ยังไม่ commit, ยังไม่ deploy. ผู้ใช้จะเลือกระหว่าง hot-patch pip ในคอนเทนเนอร์ หรือ deploy เต็มพ่วง `/shop`.

## 2026-10-15 — คำถาม: แปะลิงก์ affiliate ในคลิป trends ปกติ (ยังไม่ทำ)

ผู้ใช้ถามว่าคลิป Shorts ปกติจาก trends แนบลิงก์ Shopee affiliate ใน description ได้ไหม (นอกจาก `/shop`). **ไม่ได้แก้โค้ด** — ตอบเชิงออกแบบ รอคำตอบผู้ใช้.

- **ลิงก์ใน description/comment ของ Shorts กดไม่ได้** ตั้งแต่ 31/08/2023 (YouTube Help 13748639) = แปะไปก็แค่ข้อความ ไม่คุ้มต้องติด `#ad` ทุกคลิป
- ทางที่กดได้จริง = **YouTube Shopping affiliate (Shopee, ไทยเปิดปลาย 2024)** ต้องอยู่ YPP (+500 subs ตามแหล่งรอง ไม่ทางการ), ติด product tag ใน Studio รายคลิป — Data API ที่ `youtube.py` ใช้น่าจะติด tag ไม่ได้ (ยังไม่ verify)
- บอทเลือกสินค้าเองไม่ได้: บัญชีไม่มี Shopee Open API (ADR 0015) + หัวข้อ trends สุ่มหมวด → รอบอัตโนมัติใส่ลิงก์ไม่ได้
- ถ้าทำ ต้องตั้ง `paidProductPlacementDetails.hasPaidProductPlacement` + เก็บ flag `affiliate` ใน Manifest แยกตอนนับ Experiment/Gate (ADR 0004) ไม่งั้นตัวเลขปน
- ข้อเสนอ: (1) ผู้ใช้เช็ค Studio → Monetization → Shopping ว่าเข้า Affiliate ได้ไหม → ได้ = ช่องวางลิงก์ optional ตอนรีวิว + paid flag + `#ad`, ติด tag เองใน Studio; (2) ไม่ได้ = ใช้ `/shop` โพสต์ Shopee Video/Facebook ต่อ; (3) description เฉยๆ ไม่แนะนำ

**ค้าง**: ผู้ใช้ตอบว่าช่องอยู่ YPP หรือยัง. เรื่องค้างจาก 14/10 ยังเดิม: edge-tts pin `7.3.1` อยู่ใน commit `d85451c` แล้ว แต่สถานะบน NAS (hot-patch/deploy `/shop`) ไม่ได้ตรวจใน session นี้.

**ปิดงาน 2026-10-15**: ไม่มีโค้ดเปลี่ยน ไม่มี deploy. แก้แค่ notes (ยังไม่ commit).


## 2026-10-15 — Shop motion redesign: initial audit

Reviewed local shop.py, shop_render.py, main.py routing, dashboard endpoints, ADR 0015 and n8n README. Current Shop accepts images only; renderer uses photo layers and Ken Burns for all beats. Pitch generation receives brief text and photo count, not image contents. No Shop job/media API or dashboard workspace. Shop holds the bot while open; long external generation needs persistent jobs independent of conversational state.

Proposed direction (not approved): mixed real product footage + Google Flow shots + existing Thai narration/subtitles/end card. Start with manual Flow export/import using existing subscription; n8n coordinates waiting and rendering via a future authenticated job API. Alternative: paid video API for full automation. Checked official Google Flow, Gemini API and n8n Wait documentation; do not assume Flow subscription credits fund API calls. Await user's preferred manual-versus-automated production path before detailed design.

Verification: source/documentation review only; no tests run, no runtime changes, no commit or deployment. NAS state not checked; previous deployment notes remain historical, not a live status assertion.


## 2026-10-15 — Shop Flow Studio detailed design

User selected semi-automatic Flow and recommended Creator Studio UI. Drafted detailed specification covering brief/shot-plan approval, manual reference/prompt export, scene uploads and acceptance, measured narration timing, separate Shop API/worker storage, render concurrency, n8n reconciliation, Telegram notifications and validation. Reviewed existing Compose, nginx and dashboard boundary; preserve bot data read-only access in dashboard. Detailed spec awaits user review; no implementation or tests yet. No deployment or live NAS/n8n inspection. Documentation commit attempted separately; see Git for resulting status.

## 2026-10-15 — Shop Flow Studio implementation (local branch)

Implemented persistent Shop product/plan/media/render API and Creator Studio UI, manual Google Flow prompt/reference export and scene import/acceptance, durable worker leases and ownership fencing, immutable render snapshots, bounded FFmpeg operations, destination-specific closings, real video composition and shared legacy render lock. Added private API/worker Compose services and authenticated nginx routing; scoped automation token added through SOPS tooling. HTML Thai visual user guide requested and linked from README/usage guide.

Review: final cross-module review PASS with no Critical/Important findings. Focused current Shop tests: 63 passed, 1 skipped (local Raqm/font dependency), one existing Starlette warning. nginx syntax and make check passed. Docker image build and container render regression still in progress. Browser visual validation unavailable; real Flow video and live providers not verified. No implementation commit, push, NAS deployment, or live n8n activation. Worktree `/private/tmp/shorts-flow-studio`, branch `codex/shorts-flow-studio`; original design commit `ec2eb27`.

### Verification follow-up — 2026-10-15

Full production-dependency container regression: **408 passed, 2 skipped, 1 deselected**, exit 0. The two repository-wiring tests skip in source-only mounts and passed locally. The live TTS integration test was deliberately excluded; no real provider calls or secrets were mounted. HTTP → durable worker → real FFmpeg → restart → MP4/caption download → approval integration passed. Synthetic output: `/private/tmp/shop-flow-artifacts/shop-flow-synthetic.mp4` (246,587 bytes; synthetic image/audio, not a real product demo). `make check` passed using the main checkout venv.

Thai standalone HTML guide completed at `docs/shop-flow-studio-guide.html`: six steps, role diagram, illustrative mockups, example, exact limits, troubleshooting/checklist, offline and print CSS. README and Markdown guide link to it. HTML anchors/local links validated; browser visual inspection unavailable. Current Flow help sources checked 15 Oct 2026. Final application review PASS; no Critical/Important findings. No production deploy, live n8n activation, or live Flow/provider acceptance. Implementation remains uncommitted in task worktree.

Guide review follow-up: explicitly documented save → validate → reapprove after changing crop/contain, source or reference, before accepting all scenes again. Final image rebuild passed.

## 2026-10-15 - Task closed at user request

Implementation and Thai HTML guide completed locally in `/private/tmp/shorts-flow-studio`, branch `codex/shorts-flow-studio`. Implementation remains UNCOMMITTED; no merge, push, NAS deployment, or live n8n import/activation. HEAD remains design commit `ec2eb27`. Main checkout memory includes this handoff so the next session can find the implementation.

Verification: Docker regression 408 passed, 2 repository wiring tests skipped (passed separately locally), 1 live TTS test deselected. Image build, make check, and final code review passed; no Critical/Important findings. HTML anchors/local links and save/validate/reapprove instructions checked. Browser visual inspection and real Flow/provider acceptance remain unverified.

Next session: resume existing worktree, review/commit full changes, configure public URL and automation credentials, import inactive n8n workflow, deploy through scripts/deploy.sh when requested, and validate a real Flow clip end-to-end on NAS before production acceptance. Local tests do not imply deployment.

Completed Shop API/UI/worker, motion scene import/approval/render/recovery and illustrated Thai guide: `/private/tmp/shorts-flow-studio/shorts-factory/docs/shop-flow-studio-guide.html`.

## 2026-10-15 - Release authorized

User explicitly requested commit to main, push, and deploy. Reopening release work. Preserve prior closure entries as history; current deployment outcome will be recorded after verification. Shop public URL now resolves from vault-managed deployment configuration using the existing Creator Studio external origin. No secrets in workflow JSON.

## 2026-10-15 - Main pushed and NAS deployment completed

Implementation commit `baa021f` fast-forwarded into main and pushed to origin/main (HTTP/2 transport failed once; retry over HTTP/1.1 succeeded). `scripts/deploy.sh -s shorts-factory -y` completed; local deploy ref points at baa021f. Existing data volumes retained. Shop API/worker, legacy bot, dashboard, and nginx all running with restart count 0. Public HTTPS /shop returned 200 with valid authentication; anonymous /shop returned 401. From the real n8n container, Shop page, job list and automation pending all returned 200; pending queue empty.

Deployment uncovered a stale gitignored nginx/.htpasswd (both username and password differed from vault). Backed up the old file locally, regenerated bcrypt from the authoritative vault dashboard credentials, verified, and redeployed through the standard script. No secrets committed. SHOP_PUBLIC_URL is vault-managed and uses the existing Creator Studio external origin.

Live n8n workflow `4uYGddwteUuqsb6j` (Shop Flow Studio) imported via public API with bound encrypted httpCustomAuth credential and all timeout/retention/timezone settings preserved; activated. n8n service was not restarted. Portable workflow JSON deliberately contains no instance-specific credential ID. Generic import helper only preserves executionOrder; documented restoration of the other settings and credential binding.

Release regression: 408 passed, 2 repository-wiring skips covered by 2 passing local tests, 1 live TTS deselection. Browser visual acceptance and a real Flow clip with live TTS remain untested; synthetic HTTP/worker/render/restart/download integration passed. No test Telegram messages or automatic publishing performed. Prior closed/uncommitted/inactive entries above describe earlier states and are superseded by this release entry.

Scheduler verification: successful GET /shop/automation/pending requests increased from 2 to 3 while no additional smoke requests were sent, with workflow active and queue empty. Worker logs contained no traceback. Successful executions are not retained by configured policy, so an empty executions list is expected. Real Flow/video/TTS production acceptance still remains.

## 2026-10-15 - Expanded end-to-end Affiliate HTML guideline

User requested instructions starting inside Shopee Affiliate and ending at publication. Expanded `docs/shop-flow-studio-guide.html` to 12 ordered steps: account readiness, product shortlist/store/variant/stock/current commission checks, media rights and campaign eligibility, affiliate-link creation and product brief, all six existing Shop/Flow production steps, detailed Shopee Video product attachment/publishing, and post-publication verification/report tracking. Added separate Facebook/YouTube paths, illustrative product-selection/posting mockups, reusable brief/caption/log templates and expanded checklist. README and Markdown guide point to the expanded scope.

Primary Shopee Help and YouTube Help sources checked and linked near claims. Explicitly distinguishes ordinary commissions from Mission/free-sample requirements; referenced Mission excludes AI, and real-footage mode still uses synthesized narration, so no eligibility guarantee. Menu positions vary by account/app version; no current UI screenshots or Shopee account access claimed. Rates, payout timing, and campaign deadlines are not hardcoded.

Verification: HTML/SVG nesting, unique IDs, all internal/local links, steps exactly 1-12, zero remote assets, and git diff --check passed. No runtime code changed; no runtime tests rerun. Browser visual inspection unavailable. This documentation change does not post products or change n8n/services; runtime remains the previously verified release. Published as commit `898c7ea` on main and pushed to origin/main. Standard deploy.sh upload-only completed successfully (16s); no services restarted and n8n unchanged.

## 2026-10-15 - Final closure: Affiliate guideline

User closed the task. Expanded 12-step HTML guide published in `898c7ea`; publication record pushed in `d9cc8e9`. Main and origin/main verified aligned before closure. NAS upload-only completed successfully; runtime and n8n were not restarted or changed by the documentation release. HTML structure, step order, links and offline assets verified; browser visual inspection and real-product/live-TTS acceptance remain unverified. No remaining requested documentation work. Existing untracked `.agents/` left untouched.

## 2026-10-15 — ข้อเสนอ: ข้อมูล Affiliate ใน Shop dashboard (ยังไม่ทำ)

ผู้ใช้ขอคำแนะนำว่าควรเพิ่มข้อมูล Shopee Affiliate อะไรใน Creator Studio `/shop`. ตอบเชิงข้อเสนอ ไม่แก้โค้ด.
ข้อจำกัด: ไม่มี Open API (ADR 0015) → ตัวเลขต้องมาจากการ import รายงานที่ export เอง. Shop job มีแค่ name/brief/destination/prices/affiliate_link; flow จบที่ approve+download ไม่รู้ว่าโพสต์ที่ไหนหรือได้เงินเท่าไร.
แนะนำเรียง: (1) Sub ID ต่อ job+ช่องทาง (2) บันทึกการโพสต์ (URL/วันที่) (3) import CSV รายงาน conversion จับคู่ด้วย Sub ID → คลิก/ออเดอร์/ค่าคอม pending/approved (4) snapshot ค่าคอม %/ร้าน/หมวด/วันหมดแคมเปญ (5) หน้าสรุปรายได้ต่อสินค้า/ช่องทาง/ชนิดฉาก. ไม่แนะนำ scrape/auto-post. ต้องเช็คในบัญชีจริงว่า export CSV ได้และมีคอลัมน์ Sub ID.
**ค้าง**: ผู้ใช้เลือกข้อ → brainstorm/spec ก่อน implement.

## 2026-10-15 — Affiliate tracking ใน Shop (ข้อ 1-6) — ทำแล้ว ยังไม่ commit/deploy

ผู้ใช้สั่ง "ทำตามลำดับ 1-6 ได้เลย". ทำครบทั้ง 6 ข้อใน checkout หลัก (main, ยังไม่ commit).

**ทำ**
- `app/shop_report.py` (ใหม่): parse CSV ของ Affiliate. Header จับผ่าน alias table หลัง normalise (อังกฤษ+ไทย), utf-8-sig/cp874, ปี พ.ศ.→ค.ศ., `฿1,234.56`. ชนิด conversions (order/checkout id + commission) หรือ clicks (click id/time). ไม่มีคอลัมน์ที่ต้องใช้หรือไม่มี Sub ID = 422 พร้อมรายชื่อ header (ไม่ import เงียบเป็นศูนย์). Commission ระดับ order ที่ซ้ำทุกแถว item นับครั้งเดียว. สถานะ → pending/completed/cancelled
- `app/shop_affiliate.py` (ใหม่): ตารางของตัวเอง `affiliate/subids/posts/conversions/clicks/imports` ใน `shop.sqlite3` เดิม. **ห้ามแตะ `job.revision`/`update_job`** (revision ใช้ fence ผล render + approve; bump แล้ว render ที่วิ่งอยู่ไม่ลง job, approve ตีกลับ, คลิปขึ้น "ก่อนแก้ไข")
  1. Sub ID `sf<8hex job id><sv|fb|yt>` ตัวอักษร+ตัวเลขล้วน สร้างครั้งเดียวเก็บไว้ (UNIQUE), จับคู่ทุกช่อง Sub ID แบบ case-insensitive + หั่น token (Shopee อาจรวมหลาย Sub ID ในช่องเดียว)
  2. Posts: channel/date/URL/render_id (+ manual clicks/orders/commission เป็น fallback); "โพสต์แล้ว" คำนวณจาก posts ไม่เขียน job.status
  3. Import upsert ตาม order|item|model (pending→completed อัปเดต ไม่นับซ้ำ), clicks dedupe click id, แถวที่ไม่ match เก็บไว้เป็น unattributed (match ย้อนหลังได้เมื่อมี Sub ID)
  4. Product snapshot: product URL (parse shop/item id ไว้ fallback same-item), ร้าน, หมวด, ค่าคอม % + history ตามวันที่, แคมเปญ + วันหมด (revision ของตัวเอง)
  5. `summary()`: ต่อสินค้า/ช่องทาง/หมวด/ชนิดฉาก; Flow vs real จาก snapshot ของ render ที่โพสต์ ไม่ใช่ plan ปัจจุบัน; เทียบได้เมื่อ ≥5 สินค้าต่อกลุ่ม
  6. `due_alerts()`/`enqueue_alerts()`: ไม่มีคลิก 7 วัน (เฉพาะไม่ใช่ Shopee + มี click report ครอบคลุม posted+7d) และแคมเปญหมดภายใน 2 วัน (เฉพาะงานที่โพสต์แล้ว). ผ่าน `Store.notify` เดิม (เพิ่ม milestone `no_clicks`/`campaign_ending` + `event_id`/`detail`), worker สแกนชั่วโมงละครั้งใน `serve()`, ข้อความ Telegram เป็นไทยแล้ว (`MILESTONES`). ไม่แก้ n8n workflow
- API: `GET/PUT /shop/api/jobs/{id}/affiliate`, `POST/PATCH/DELETE .../posts`, `POST /shop/api/affiliate/imports`, `GET /shop/api/affiliate/summary`; `/shop/api/jobs` มี `posts`. CSRF เดิมคุมทุก route เขียน
- UI: section 4 ในหน้างาน (`static/shop_affiliate.js` แยกจาก shop.js), หน้า `/shop/revenue` (register ก่อน `/shop/{job_id}`), list มีปุ่มสรุปรายได้ + filter "โพสต์แล้ว"
- Docs: README "Affiliate tracking", `docs/shop-flow-studio.md` ขั้น 7-10, root CLAUDE.md Shop section

**ตรวจ**
- `tests/test_shop_affiliate.py` 15 ข้อ (รวม regression: affiliate writes ไม่เปลี่ยน revision/plan/accepted/approved + render ที่วิ่งก่อนยังลง ready + approve ได้)
- Docker image (build ใหม่จาก tree นี้, `--network none`): **423 passed, 2 skipped, 1 deselected** (เดิม 408 + 15 ใหม่)
- ruff (uvx) ผ่านไฟล์ที่แก้; `node --check` JS ผ่าน
- Browser จริง (Chrome, preview local ข้อมูลสังเคราะห์ ใน scratchpad): section 4, `/shop/revenue`, list. เจอแล้วแก้: จำนวนโพสต์ในสรุปนับซ้ำสองเท่า, ข้อความเล็กในการ์ดโพสต์ติดกัน. บันทึก manual ผ่าน UI แล้วตัวเลขรวมถูก (2 import + 5 manual = 7). CSV ผิดรูปได้ 422 พร้อม header

- รีวิวรอบสอง: conversions ต้องมีคอลัมน์ status + item id ไม่งั้น 422 (เดิม fallback = pending ตลอด / key ตามเลขแถว import ซ้ำช่วงทับ = นับซ้ำ), import เก็บ `matched` (field ← header) โชว์ใน `/shop/revenue` ให้เช็คว่าเลือกคอลัมน์ค่าคอมถูก, alert scan สร้าง `{sub: [days]}` ครั้งเดียว (เดิมสแกน clicks ทั้งตารางต่อโพสต์ใน write lock). TZ=Asia/Bangkok ใน compose ทุก service แล้ว

**ยังไม่ยืนยัน**: ชื่อคอลัมน์จริงของ CSV ไทยจาก Affiliate Portal (alias = เดา), Sub ID ติดไปกับสินค้าที่แนบใน Shopee Video หรือไม่, รูปแบบ Sub ID ที่ Portal รับ (ใช้ตัวอักษร+ตัวเลขล้วนเพื่อเลี่ยง)
**ค้าง**: commit → deploy (`deploy.sh -s shorts-factory -y`; สำรอง volume `shorts_factory_shop` ก่อน เพราะเพิ่มตารางใน SQLite จริง — `CREATE TABLE IF NOT EXISTS` ไม่แตะตารางเดิม) → ผู้ใช้ export CSV จริงมาเช็ค alias

### 2026-10-15 — Affiliate tracking: commit + deploy
- Commit `c0672ac` บน main (ยังไม่ push — ผู้ใช้สั่ง commit + deploy)
- สำรอง SQLite ก่อน deploy ด้วย `sqlite3.backup` ในคอนเทนเนอร์ → `~/backups/shorts-factory-shop/shop-20261015-143216.sqlite3` บน NAS (integrity ok, jobs=0)
- `scripts/deploy.sh -s shorts-factory -y` ผ่าน (45s) ทั้ง 5 containers สร้างใหม่ running, restart=0
- ตรวจในคอนเทนเนอร์: `shop_affiliate.py` อยู่ใน shop + worker, ตารางใหม่ `affiliate/clicks/conversions/imports/posts/subids` สร้างแล้ว ตารางเดิมอยู่ครบ, `/shop` `/shop/revenue` `/shop/api/affiliate/summary` `/healthz` = 200 ภายใน, ผ่าน nginx ไม่มี credential = 401, ไม่มี traceback, บอท mode=idle
- ยังไม่ได้ทดสอบด้วย CSV จริงจาก Portal / ยังไม่ได้เปิดผ่าน nginx ด้วย Basic Auth จริง
**ค้าง**: push (รอผู้ใช้), CSV จริง (header + 1 แถว) เพื่อแก้ alias

### 2026-10-15 — แก้: Shop สร้างแผนฉากล้ม "beat 5: บรรทัดซับยาวเกินจอ"
งาน "เครื่องทำน้ำอุ่น SHARP WH-B55" สร้างแผนไม่ผ่าน. log worker: 3 รอบ ล้มคนละข้อทุกรอบ (lines ไม่ตรง narration → badge >20 → ซับกว้าง). เดิม `validate()` raise ข้อแรกข้อเดียว + `generate()` 3 รอบตายตัว (ใช้ไปราว 293 วิจาก budget 600). บรรทัดที่ล้ม (`มีเทอร์โมสตัทตัดไฟเมื่อความร้อนเกิน`) เกินจอแค่ ~1 ตัวอักษรเมื่อวัดด้วยฟอนต์จริง.
- `validate()` รวมปัญหาทุก beat ส่งกลับรอบเดียว (บทเรียนเดียวกับ Scripts 09/09) + บอกว่าต้องตัดกี่ตัว (`_overflow`)
- `fit_lines()` ตัดบรรทัดใหม่ที่ช่องว่างเองถ้าทำได้ (ไทยไม่มีช่องว่าง = ส่งกลับโมเดลตามเดิม ไม่ตัดกลางคำ)
- `MAX_ATTEMPTS = 5` วนตาม deadline
- Commit `438ad26`, Docker 426 pass, deploy แล้ว (บอท idle + ไม่มี command ค้างก่อน deploy), restart=0
- ผู้ใช้ต้องกด "สร้างแผนฉาก" ใหม่เอง (command เดิม failed; request_plan เปิดคิวใหม่ได้)
- Push `5dac1f3..577dd25` เข้า origin/main ตามคำสั่งผู้ใช้

## 2026-10-15 — ปิดงาน: Affiliate tracking + Pitch retry fix
ผู้ใช้สั่ง "จบงาน".
- **ทำแล้ว**: Shop affiliate tracking ข้อ 1-6 (`c0672ac`), แก้ Pitch ล้มเพราะแก้ทีละข้อ (`438ad26`), notes (`d5cfae8`, `577dd25`, note push). ทั้งหมดอยู่ main = origin/main
- **Deploy**: NAS รันโค้ด `438ad26` แล้ว (deploy สองรอบ, restart=0 ทุก container). Backup SQLite ก่อน deploy ที่ NAS `~/backups/shorts-factory-shop/shop-20261015-143216.sqlite3`
- **ตรวจ**: Docker 426 passed / 2 skipped / 1 deselected; หน้า `/shop/revenue` + section 4 ดูใน Chrome ด้วยข้อมูลสังเคราะห์ในเครื่อง; บน NAS route ภายใน 200 / ผ่าน nginx ไม่มี credential 401
- **ยังไม่ยืนยัน**: CSV จริงจาก Affiliate Portal (alias ใน `app/shop_report.py` = เดา), Sub ID ของสินค้าที่แนบใน Shopee Video, หน้าเว็บผ่าน Basic Auth จริง, งาน SHARP WH-B55 สร้างแผนผ่านหลัง fix หรือยัง (ผู้ใช้ต้องกดสร้างแผนใหม่เอง)
- **ค้าง**: ผู้ใช้ส่ง header + 1 แถว ของรายงานคำสั่งซื้อ/คลิก → แก้ alias table

## 2026-10-15 — Storyboard Studio Pack: ออกแบบ (spec เท่านั้น ยังไม่ลงโค้ด)
ผู้ใช้บอก Shop Flow Studio "ไม่เวิค ใช้ effort เยอะ manual เยอะ" + ส่งคำแนะนำ Gemini (gflow-cli ใน container บน NAS).
- **ตรวจคำแนะนำ Gemini**: README gflow-cli เอง = ไม่ headless, "container image can inspect but can't generate" → ใช้บน NAS ไม่ได้. flowkit (fork `~/MyCode/flowkit-for-th-lang` หยุดที่ 22/09 = วันเดียวกับ Flow build `20260922` ที่ทำ captcha RPC โดน `PUBLIC_ERROR_UNUSUAL_ACTIVITY`) + upstream #67 มีบัญชีโดนบล็อกเจนมือใน Flow UI ด้วย → **ห้าม automate Flow ด้วยบัญชีหลัก**. Veo API: Lite $0.05/วิ, Fast $0.10 (720p, ไม่มี free tier) — ผู้ใช้ปัด เพราะต้องฟรี
- **ทางที่เลือก**: ใช้ Storyboard Studio ของ Flow เอง. บอทออก pack (`script.md` อังกฤษล้วน ไม่มีบทพูด + หน้า dashboard `/storyboard/<id>` กล่อง copy) → คนอัป/Autofill/Animate/export ไฟล์รวมไม่มีเสียง → reply ไฟล์เดียว → บอทหั่นทุก 8 วิ + ใช้เสียงพากย์ที่เจนเก็บไว้ตอนสร้าง pack + render เดิม (`supplied=`)
- คลังตัวละคร: `/config/characters.json` (dashboard เขียนผ่าน `POST /settings`) + `/data/character_tags.json` (บอทแปลอังกฤษ cache ตาม hash). default ต่อช่อง th/en/shop. Shop รับไฟล์รวมผ่านหน้า Shop Studio (100 MiB)
- Spec: `docs/superpowers/specs/2026-10-15-storyboard-studio-pack-design.md`. ADR 0016 จะเขียนตอนลงมือ
- **ค้าง**: ผู้ใช้รีวิว spec → writing-plans → Phase 1 (Shorts) → ทดสอบจริง 1 คลิปตอบ 5 คำถาม (STYLE header, 9:16/8 วิ, `@tag` ผูก Asset Profile, export ปิดเสียง, ขนาดไฟล์) → Phase 2 Shop
- ไม่มีโค้ดเปลี่ยน ไม่มี deploy
- **แก้ spec หลัง review (commit ถัดไป)**: วัดบน NAS 280 คลิป/1,506 card: median 6.8 วิ, p90 9.3, **34% เกิน 7.5 วิ** → เลิกกติกา 1 card = 1 shot / rewrite (rewrite หลังกด Studio = ข้อความที่คนไม่ได้อนุมัติ). ใหม่: เจนเสียงก่อน แล้ว card ได้ `ceil((span+0.5)/8)` shot, ปุ่ม ✂️ ผ่าน revise ปกติ. คลิป studio ไม่เข้า `experiment.tally` (ยังนับ Gate). เสียงเก็บ `/data/studio/<clip_id>/` + hash `say.json`. **Step 0 ต้องทำก่อนเขียนโค้ด** (6 คำถามรวมเครดิต Flow ต่อ Animate + โควตา AI Pro) — script ทดสอบ 3 shot จากคลิป สินเชื่อบ้าน 15/10 ส่งให้ผู้ใช้แล้ว
- **Step 0 ผลจริง (ผู้ใช้ทดสอบ Flow web)**: 9:16 + 4/6/8/10 วิได้, Omni 1.1 Flash 720p 8 วิ = 12 เครดิต, Ingredients ใส่ 3 รูปได้, Storyboard Studio 3 frames/scene + Animate แยก, Scenes export ไฟล์เดียวได้แต่**ติดเสียงเสมอ** (บอท `-an`). ไฟล์จริง 3 shot = **24.000 วิ ตัดที่ 8.0/16.0 พอดี**, 720×1280 24fps, **21.3 MB (~7.4 Mbps) เกิน Telegram 20 MB** → อัปผ่านเว็บ: Shop API route `PUT /shop/studio-inbox/<token>` → `/output/studio-inbox/` บอท poll รับ. ยังไม่ยืนยัน: STYLE header, `@tag` ผูก Asset Profile, โควตาเครดิต/เดือน
- ผู้ใช้เลือก: **เลือก Flow/Pexels ทีละการ์ด, default hook = Flow**, เปลี่ยนใจได้ (toggle = pack version ใหม่; หลัง render Flow→Pexels re-render, Pexels→Flow = single-Card pack). spec เขียนใหม่ทั้งไฟล์ตามนี้ — รอผู้ใช้รีวิวก่อน writing-plans
- **แผน Phase 1 เขียนเสร็จ** `docs/superpowers/plans/2026-10-15-storyboard-studio-pack-phase1.md` (12 task, TDD, commit `212a296` + review fixes `1dea47d`): characters.py, studio.py, render `narration=`/`hold=`, storyboard studio + script.md, Shop API `POST /shop/api/studio-inbox/<token>`, bot 🎞 + toggles + return leg, experiment exclusion, /settings ตัวละคร, หน้า `/storyboard/<id>`, ADR 0016. เทสต์รันผ่าน `shorts-factory/scripts/sf-test` (Task 1 สร้าง). ยังไม่ลงโค้ด — รอผู้ใช้เลือกวิธี execute. Live check ตอนรับงาน: อัป >20MB ผ่าน DSM RP อาจโดน 413



## 2026-10-16 Storyboard Studio Pack Phase 1: ลงโค้ด (subagent ทีละ task + รีวิวคั่น)

ผู้ใช้เลือก subagent-driven. 12 task ครบ commit บน main `d46931f`..`1a990e5` (18 commit, ไม่มี trailer) **ยังไม่ push/deploy**.
- T1 `app/characters.py` + `scripts/sf-test` (docker `shorts-factory:studio`, `--network none`). T2-3 `app/studio.py` + เทสต์ ffmpeg จริง. T4 `render.build(narration=, hold=)` + `footage_source="flow-studio"`. T5 storyboard `for_studio`/`studio_markdown`, `MIN_SCENES=1` (คลิปยาว `/storyboard` รับ 1 ฉากได้ด้วย). T6 Shop API inbox route (nginx `/shop/` 102m อยู่แล้ว ไม่แก้ compose). T7 บอท 🎞. T8 return leg. T9 experiment exclusion. T10 `/settings` ตัวละคร. T11 หน้า `/storyboard/<id>` + `script.md` + upload. T12 ADR 0016 + README + CLAUDE.md.
- แก้จากรีวิว (นอกแผน): render พูดใหม่ถ้าเสียงที่เก็บมีจำนวน start ≠ จำนวนการ์ด (`7e95ddb`); `studio.CLIP_ID` รับ id ที่ bump `-1` (`1f1365f`); restart กลางหั่น → `studio.unclaim_inbox` คืน `.taken` เป็น `.mp4` (`cb5f048`); ✂️ เก็บ Fact sheet/variant/pair; `busy` ไม่ค้าง; ปุ่ม `str:` ไม่ render ใน poll loop; 📋/🎞 แทนกันบอกในแชท + ลบไฟล์ pack เก่า; reply ที่ `script.md` ก็ route ได้; `render_studio` คืน research/style; `/settings` ไม่มี marker = ไม่แตะคลัง (แท็บเก่าไม่ล้างคลัง), แถวมีข้อความแต่ไม่มี id = error, ลบ = ล้างทั้งแถว; `by_category` ตัดคลิป Studio.
- ผลตรวจ: sf-test 518 passed (เพิ่ม `dcc41f2` เทสต์ `/static/studio.js` เสิร์ฟจริง; rebuild image เช็ค static/template อยู่ใน image + import dashboard ได้; bot กับ Shop API mount `/volume1/shorts:/output` ตัวเดียวกัน)/2 skipped/1 deselected; root `make test` 63 passed; `make check` ผ่าน.
- ข้อจำกัดที่ยอมรับ: อัปซ้ำ version เดียวกันระหว่างหั่น = ทับไฟล์ที่ ffmpeg อ่าน; 🌏 ฝั่งอังกฤษใช้ Pexels + รีวิวปกติ (timing ต่าง); `sweep_inbox` ฟิก 72 ชม. ไม่ตาม `STORYBOARD_CLIP_HOURS`; `/storyboard/<bad>` ได้ JSON 404; ลบตัวละครต้องล้าง 4 ช่อง (เสนอ checkbox ลบ ถ้าผู้ใช้อยากได้).
- **ค้าง**: deploy รอผู้ใช้สั่ง → ทดสอบ live: pack จริง 1 คลิป, STYLE/`@tag`/aspect, อัป >20MB ผ่าน DSM RP (`SHOP_PUBLIC_URL`) อาจ 413, เทียบภาพค้างเฟรม (เทสต์แยก hold กับ loop ไม่ได้), เครดิต/shot จริง.
- **Deploy 16/10** ตามคำสั่งผู้ใช้: เช็คก่อน บอท `mode=idle` ไม่มี `clip_wait`/`parked`. `deploy.sh -s shorts-factory -y` ผ่าน (29s) 5 containers ขึ้นใหม่ restart=0 ไม่มี traceback. ตรวจ: `app/studio.py`/`characters.py` อยู่ในคอนเทนเนอร์บอท, dashboard ภายใน `/static/studio.js` + `/settings` = 200, Shop `POST /shop/api/studio-inbox/<token>` ไม่มี CSRF = 403, nginx ไม่มี credential = 401, บอทกลับ idle. ยังไม่ push. ยังไม่ได้ทดสอบ pack จริง.
- **Push 16/10** ตามคำสั่งผู้ใช้: `acfbe62..99b575f` เข้า origin/main (28 commit: spec/plan + โค้ด + notes). ไม่มี `.env`/vault plaintext ใน diff.
- 16/10 เขียนคู่มือ HTML ภาษาไทย `shorts-factory/docs/studio-pack-guide.html` (ตั้งตัวละคร → 🎞 → ปุ่ม pack → หน้า pack → ทำใน Flow → ส่งกลับ → render → เปลี่ยนใจ/ข้อความที่เจอ/ข้อจำกัด/เช็คลิสต์) ลิงก์จาก README. เช็คภาพ headless desktop+mobile แล้ว.

## 2026-10-19 — Studio pack: กดปุ่มแล้วไม่รู้ว่าติด (`90773fd`, deploy แล้ว)

อาการ: กดปุ่มบน pack (เลขการ์ด/ตัวละคร) แล้วเงียบ ~1 นาที — `on_callback` ตอบ
`answerCallbackQuery` แบบไม่มี text ทันที แล้ว `publish_pack` ยิง LLM วาง shot ก่อนส่งอะไรออกมา
ข้อความเดิมยังโชว์ ✓ เก่า, กดซ้ำได้แค่ "กำลังทำ pack อยู่" เป็นข้อความแชท.

แก้: `STUDIO_PREFIXES` ข้าม answer กลางแล้วให้ `on_studio_callback(..., query)` ตอบเอง
**ครั้งเดียวทุก path** ผ่าน `toast()` (มี text ≤200). toggle/ตัวละคร → toast
"การ์ด N → 🎬 Flow · กำลังทำ pack vX (~1 นาที)" + `mark_pack_busy()` edit ข้อความที่กด
ใส่ ✓ ใหม่ + บรรทัด ⏳ **คง keyboard ไว้** (publish_pack พังหลังขั้น plan ไม่ส่งปุ่มใหม่ให้).
busy = toast ไม่ใช่แชท. กดตัวละครที่ ✓ อยู่แล้ว = ไม่ re-plan. ข้อความ pack บอก "ปุ่มเลข = การ์ด
(ประโยคพากย์) ไม่ใช่ฉาก" — ผู้ใช้เข้าใจ 6 = 6 ฉาก.
ยังเป็น 1 tap = 1 version (ADR 0016) — toggle 3 การ์ด = รอ 3 รอบ; ทางแก้ (coalesce taps ระหว่าง busy) เสนอแล้ว ยังไม่ทำ.

คำถามผู้ใช้ "ให้ตัวละครพูดเองได้ไหม": ตอนนี้ไม่ได้ — segment Flow ถูก `-an` แล้ว mux เสียง TTS ทับ,
`storyboard.validate()` ห้ามไทยใน prompt, Veo ทางการรองรับเต็มเฉพาะอังกฤษ (ไทย "may work"), lip-sync
ไม่ใช่ฟีเจอร์ที่ Google document. ตอบผู้ใช้เป็นตัวเลือก ยังไม่ลงโค้ด.

ผล: `sf-test` 522 passed/2 skipped (+4 เทสต์ใหม่ใน `test_studio_bot.py`), ruff ไม่มี finding ใหม่.
Deploy `deploy.sh -s shorts-factory -y` ตอนบอท idle (pack ค้าง busy=False รอดใน state), grep ในคอนเทนเนอร์เจอโค้ดใหม่,
5 containers Up, log ไม่มี error. ยังไม่ push.

### 2026-10-19 (ต่อ) — ผู้ใช้ขอ "ตัวละครพูดเอง" ใน Studio pack: ตัดสินใจแล้ว รอผลทดสอบใน Flow ก่อนลงโค้ด

กลับหลัก ADR 0016 (TTS = timing master) เลยยังไม่ลงโค้ด. ผู้ใช้เลือก:
- การ์ด 🖼 Pexels **คงเดิม** (TTS) — เปลี่ยนเฉพาะการ์ด 🎬 Flow ใน Studio pack = mixed mode (เสียง Veo ↔ TTS สลับกลางคลิป รับรู้แล้ว)
- 1 การ์ดพูด = 1 shot, การ์ดยาวไป ✂️ ย่อ (ไม่หั่นประโยคไทยข้าม shot)
ส่ง prompt ทดสอบ 2 shot (@IU, การ์ด 1-2 ของ pack อายุ 30-40) ให้ลองเอง ถาม 5 ข้อ: ไทยฟังรู้เรื่อง / lip-sync /
**เสียงเดียวกันข้าม shot** / พูดจบใน 8 วิ / **export รวมจาก Storyboard Studio มีเสียงไหม** (Step 0 15/10 = export ไม่มีเสียง —
ถ้าเงียบจริง ทาง "export ไฟล์เดียว" ใช้ไม่ได้ ต้องรับทีละ shot).
แผนถ้าผ่าน: toggle 🗣 ต่อ pack (default off), บทพูดไทย inject หลัง validate (แบบ `_assign_cards`) ไม่ให้โมเดลเขียน,
`studio_markdown` ~บรรทัด 411 กรองไทยทิ้ง ต้องแก้+เทสต์, render เก็บเสียง segment Flow แทน TTS ช่วงการ์ดนั้น
(ต้องดู `do_render(narration=)`/tighten/.srt), `/say`+pronunciation ไม่มีผลกับการ์ดพูด, ADR 0017.

### 2026-10-19 (3) — 🗣 ตัวละครพูดเอง ลงโค้ดแล้ว (ADR 0017)

ผลเทส export จริงของผู้ใช้ (`~/Downloads/Untitled_Scene_10-19_…mp4`, 6 shot @IU บทไทย): 48.000 วิ h264+AAC
(Scenes export มีเสียง), pitch median 195-211 Hz ทุก shot = เสียงคนเดียวกัน, Veo พูดช้ากว่า TTS 15-25%:
take 5.7/6.3 วิ จบใน 8 วิ, take 7.1-7.9 วิ ไม่มีช่วงเงียบตรงรอยต่อ = ล้น. ไม่มีพิมพ์ทับ/ซับในภาพ, มีลาย ✦ มุมขวาล่าง (Veo).
ผู้ใช้เลือก: Pexels คงเดิม (TTS), shot 10 วิ เฉพาะการ์ดยาว, prompt ทีละ shot แบบสั้น
`Speaks in Thai: "…" Natural lip movement. <camera>. No subtitles, no on-screen text, no background music.`

โค้ด: ปุ่ม `sts:` 🗣 (ต้องมีตัวละคร; 🚫 กับ 🗣 กันกัน), `wait["speak"]`. speak → shots 1/การ์ด,
`studio.speak_seconds()` 8 ถ้า take ≤ `SPEAK_MAX_TAKE` 6.3 ไม่งั้น 10, `speak_too_long()` > 7.875 เตือน ✂️.
version เก็บ `seconds` + `speak`; `fits(duration, expected)`/`lengths()` แทน `shot_length` (ลบแล้ว).
`studio.cut(..., seconds, clip_id, keep_voice)` เก็บ `segments/cNN.wav` 24k mono (ไม่มีเสียง = RuntimeError "ไม่มีเสียง"),
ตัด non-speak ลบ wav เก่า. `studio.speaking_take()` ต่อเสียง Veo แทนช่วง TTS ของการ์ด flow ที่มี wav
(เก็บหัว เล็มหาง loudnorm). **ffmpeg 7.1 `areverse…areverse,loudnorm` กราฟเดียว = `Assertion best_input >= 0`** — เจอกับเสียงจริง
ไม่เจอกับ sine ในเทสต์ → แยก 2 pass. `storyboard.STUDIO_SPEAK_RULE` (หันกล้อง/ปากชัด, motion = กล้องอย่างเดียว),
`studio_markdown(board, tag, speak=)` (STYLE/VOICE/DIALOGUE/CAMERA n seconds), `animate_prompt()`.
pack page โชว์ `animate` + "ตั้ง Ns". render_studio: มี wav → speaking_take (take หาย → prepare_narration ใหม่).

ตรวจ: sf-test 534 passed/2 skipped (+10 ข้อใหม่). render เต็มจากไฟล์จริงใน image (ไม่มีเน็ต) ได้คลิป 47.08 วิ
การ์ด flow 8.0 วิ ×5 + การ์ด 3 TTS 7.08 วิ — ไฟล์ให้ผู้ใช้ฟัง `~/Downloads/speaking-test-rendered.mp4`.
ยังไม่ verify: เครดิต shot 10 วิ, lip sync/ความชัดภาษาไทย (หูผู้ใช้), pack จริงบน NAS.
- ต่อ (advisor review): re-render คลิปทดสอบด้วย take TTS จริงจาก NAS (เดิมเป็น sine) → `~/Downloads/speaking-test-rendered.mp4` 47.08 วิ.
  VOICE ใช้ถ้อยคำที่เทสแล้ว (warm, clear, medium pitch…) เพศให้ภาพบอก, `camera_move()` ตัด "over N seconds" ออกจาก motion,
  คอมเมนต์/README: 6.3 วิ = ขอบที่สังเกต ไม่ใช่ margin, 10 วิ ยังไม่เคยวัด, คู่มือ `docs/studio-pack-guide.html` เพิ่ม 4.6 🗣.
  commit `3310e85` + `d969939`, deploy แล้ว (grep ใน bot+dashboard เจอโค้ดใหม่, 5 Up, log ไม่มี error).
  ทดลองวาง pack 🗣 จริงในคอนเทนเนอร์ (ไม่แตะ state/ไม่ส่ง Telegram): mimo 65 วิ, script.md ตรงรูปแบบ A, CAMERA สั้นไม่มีวินาทีซ้อน.
  การ์ด 1 take 6.3018 วิ → ได้ 10 วิ (เกินขอบ 6.3 นิดเดียว ทั้งที่ตอนเทสพูดจบใน 8 วิ) — ปรับ `SPEAK_MAX_TAKE_SECONDS` ได้.
  การ์ดข้อความ (scrim 50%) ทับปากตัวละคร — ยังไม่แก้ รอผู้ใช้เลือก. ยังไม่ push (`daa0e86`..`d969939`).
- ต่อ (ผู้ใช้เลือก): **ตัด scrim ทุกการ์ดที่มี footage** (`black@0.5` อ่านเป็นภาพมัว/เบลอ) → footage สว่างเต็ม ตัวหนังสือขอบดำ
  `stroke_width` = 9% ของ font (หักออกจากความกว้างตอน fit), ตัดเงา offset เดิมทิ้ง. **การ์ด 🗣 ซับลงใต้คาง**: `render.build(low=)`
  จาก `render_studio` (การ์ดที่มี `voice_path`) → ขอบล่าง 75% ของความสูง กว้าง 800 px สูงสุด 72 px — วัดจาก export จริง
  ปาก ~44% คาง ~50%, หลบแถบชื่อ Shorts + ปุ่มขวา. การ์ด Pexels/การ์ดไม่พูดยังกึ่งกลาง (ขอบดำแทน scrim).
  การ์ด 3 ใน render ทดสอบแรกเป็นพื้นเปล่า = ตั้งใจเทสเคสผสม (🖼 + TTS) และเครื่องเทสไม่มี Pexels key → fallback gradient; export จริงมี 6 shot.
  re-render ทั้ง 6 การ์ดพูด → `~/Downloads/speaking-test-rendered-v2.mp4` 48.0 วิ (การ์ด 3-5 พูดเกิน 8 วิ ถูกตัดท้าย = เหตุผลของกฎ 10 วิ).
  sf-test 538 passed/2 skipped, ruff ไม่มีของใหม่. commit `d62d26f` deploy แล้ว (grep ในคอนเทนเนอร์เจอ `LOW_BOTTOM`/`low=speaking`, 5 Up, log ไม่มี error). ยังไม่ push.
- **ปิดงาน 2026-10-20:** commit `daa0e86`..`d834521` อยู่บน origin/main แล้ว (push มาพร้อม `ed526ab` ai-deck จากอีก session), deploy ล่าสุด `d62d26f`.
  ค้าง: ผู้ใช้ฟัง `~/Downloads/speaking-test-rendered-v2.mp4` (ไทยชัด/lip-sync/DCA) + v1 (เสียงสลับ Veo↔TTS);
  ขนาดซับใต้คาง (การ์ดบรรทัดยาวเล็กลงเพราะกว้าง 800 px — ปรับ `LOW_WIDTH`/`LOW_BOTTOM` ตามจอมือถือจริง);
  ขอบดำบน Pexels ฉากวุ่นๆ ยังไม่เห็นของจริง; เครดิต shot 10 วิ; กด 🗣 กับ pack จริง; Flow มี download 1080p ไหม (export 720p ถูกขยาย).

### 2026-10-20 ปุ่มเปลี่ยนใจ หลังกด 🎨 / 📋 / 🎞 (`4b6e061` + fix `7da3a47`, deploy แล้ว ยังไม่ push)
ต้นเรื่อง: ผู้ใช้กด 🎞 กับสคริปต์ใหม่ แต่ติด "ยังมี Studio pack ค้างอยู่: อายุ 30-40 …" ไม่มีทางทิ้ง pack เดิมนอกจากรอหมด 72 ชม.
และอยากให้หลังกด 🎨 / 📋 กลับมาเลือกวิธีใหม่ได้
- **swap บนข้อความปฏิเสธ**: 🎞 / 🎨 ที่โดนปฏิเสธเพราะมีอันเดิมค้าง มีปุ่ม `wait:swap:<studio|park>:<old>:<new>` กดแล้วทิ้งอันเดิม (manifest `abandoned`)
  แล้วทำ 🎞/🎨 ให้สคริปต์ที่รีวิวอยู่ทันที. เช็คว่า review ยังเป็น clip `<new>` ก่อนทิ้งอะไร (กดข้อความเก่าทีหลัง = ไม่ทิ้ง)
- **🎨 prompt**: ปุ่ม ↩️ ยกเลิก เลือกวิธีใหม่ (unpark → สคริปต์กลับ review พร้อม research/style/pair) / 🗑 เลิกทำคลิปนี้.
  `parked` เก็บ `research` เพิ่ม (เดิมไม่มี — กลับ review แล้วแก้สคริปต์จะไม่มี Fact sheet). record เก่าไม่มี = None
- **📋**: คำถามตัวละครมีแถว ↩️ (`sbchar:cancel:<token>`), ท้าย storyboard มี ↩️ (`wait:back:board:<token>`) — board record เพิ่ม `token`+`clip_id`
  (record เก่าไม่มี = ไม่มีปุ่ม). 📋 ไม่เคยเอาสคริปต์ออกจาก review → ยกเลิก = ลบ wait + โพสต์สคริปต์ใหม่พร้อมปุ่มล่างสุด (เฉพาะถ้ายังเป็น clip เดิม)
- **🎞 pack**: แถวใหม่ ↩️ (`stb:`) = ลบไฟล์ pack + กลับ review แบบ ✂️ (refactor `shorten_cards` ใช้ `restore_review()` ร่วม), 🗑 (`stq:`) = ลบ + abandoned.
  ห้ามระหว่างหั่น/render: `clip_wait.working` (ตั้งใน `process_export` รอบ cut และ `render_studio()` wrapper) หรือ clip นั้นอยู่ใน HOLDING_MODES; render แล้ว ↩️ ถูกปฏิเสธ
- ↩️ ต้องมีช่อง review ว่าง ไม่งั้นบอกเหตุผล + เสนอ 🗑. `abandon()` เขียน `abandoned` เฉพาะ outcome `drafting`/None (ไม่ทับ `rendered`)
- ตรวจ: sf-test 549 passed/2 skipped (+12 ข้อใหม่ใน test_studio_bot.py, แก้ 2 เทสต์เก่าตาม signature/ปุ่มใหม่); root `make test` 64; ruff ไม่มี finding ใหม่
- Deploy `deploy.sh -s shorts-factory -y` ตอน mode=review (ไม่ใช่ holding) — grep ในคอนเทนเนอร์เจอโค้ดใหม่, 5 containers running restart=0, ไม่มี error.
  state หลัง restart: review คงอยู่, clip_wait = pack เดิม `20261019-133610-434` (kind studio) → ปุ่ม swap ใช้กับ pack นี้ได้
- fix `7da3a47` (advisor review): ↩️ บน pack เช็ค "render แล้ว" จาก Manifest `outcome == rendered` ไม่ใช่ `uploads` (ช่องไม่มี credential เช่น en ไม่เคยลง uploads),
  ทุก cancel คืนสคริปต์/บอก drop ก่อนแล้วค่อยแก้ข้อความเก่า, ปุ่ม pack ปลดด้วย `retire_buttons()` (editMessageReplyMarkup — pack อาจเป็นเอกสาร script.md),
  `working` ครอบ export ตั้งแต่เจอ version (ไม่ใช่แค่ตอน cut). sf-test 550 passed. redeploy แล้ว ตรวจในคอนเทนเนอร์ผ่าน
- ค้าง: ผู้ใช้กด 🎞 สคริปต์ใหม่ → กด 🗑 ทิ้ง pack เดิม แล้วทำอันนี้ (ข้อความ pack เก่าบนจอยังเป็นคีย์บอร์ดเดิม ไม่มี ↩️/🗑 — pack ใหม่ถึงมี); push

### 2026-10-20 (2) ค่าเริ่มต้น Studio pack ตั้งจาก dashboard (`d21d62a`, deploy แล้ว ยังไม่ push)
ผู้ใช้: ทุก pack ต้องกดเลือกตัวละคร/การ์ดใหม่ทุกรอบ แต่ละ tap = วาง pack ใหม่ ~1 นาที → อยากตั้ง default ได้
- ของเดิมมีอยู่แล้วแต่ซ่อน: dropdown "ตัวละครเริ่มต้นช่อง TH/EN/SHOP" + กติกา footage ท้ายการ์ดตัวละคร (live ตั้งไว้ทุกช่อง = "" = 🤖, footage hook)
- `/settings` แยกการ์ดใหม่ **ค่าเริ่มต้นของ Studio pack 🎞**: radio ⭐ ในแต่ละแถวตัวละคร (`default_th=row:<n>`, `from_form` แปลงเป็น id —
  แถวที่เพิ่มรอบเดียวกันยังไม่มี id ในหน้า), radio 🤖 แต่งใหม่ (`""`) / 🚫 ไม่มีตัวละคร (`none` ใหม่), select EN (มี 🚫 ด้วย), footage rule,
  checkbox 🗣 (`speak` ใหม่ใน characters.json). shop default ไม่มีใครอ่าน → hidden input เก็บค่าเดิม
- `validate()`: รับ `none`, ปฏิเสธ `speak` + 🚫 (th/en). `default_for()` คืน `none` ได้, `default_speak()` ใหม่. `on_studio()` ใช้ speak เฉพาะช่องที่ไม่ใช่ 🚫
- ตรวจ: sf-test 554 passed/2 skipped (+4), root 64, ruff ไม่มี finding ใหม่. Deploy ตอน mode=idle, 5 containers restart=0, `/settings` 200 มีการ์ดใหม่
- ค้าง: ผู้ใช้ตั้ง ⭐ @Minjee (หรือ 🤖) + footage + 🗣 ใน `/settings` แล้วลอง 🎞; push

## 2026-10-20 (3) — script.md ทรงสั้น + ย่อบท 🗣 ให้พูดทัน + export เงียบ (`a497967`, deploy แล้ว ยังไม่ push)
- ผู้ใช้: script.md ซับซ้อนวางใน Storyboard Studio ไม่ได้ (ส่งตัวอย่างทรงที่ต้องการ: Story Title / Characters / Scene N + Dialogue); shot 2/5/6 พูดไม่จบใน 10 วิ (ตัดที่ "น้ำจะทำให้", "ทำสม่ำเสมอ", "แล้วค่อยเพิ่ม")
- วัด pack `20261020-122900-391`: take ทุกการ์ด 9.4-13.5 วิ เกิน 7.875 (`SPEAK_FIT`) ทุกใบ — บอทแค่เตือน ⚠️. จุดตัดจริง = Veo พูดได้ ~9.5-9.8 วิของ take ใน 10 วิ → เกณฑ์ 7.875 มี margin, ไม่ขยับ
- `storyboard.studio_markdown()` ทรงใหม่: `Story Title:` (`overview.title_en` ใหม่ใน STUDIO_SCRIPT_RULE, ไทย/ไม่มี = ไม่ใส่), `Characters:` `@Tag is a …` (+ประโยคเสียงถ้า 🗣), `Scene N:` `scene_text()` ตัด lock→tag/ratio/negatives/caption space/lead-in, `Dialogue: "…"` หรือ `Dialogue: none. …`. ไม่มีความยาว shot ในไฟล์ (ข้อความ pack + หน้าเว็บบอก)
- `main.fit_speech()` (ก่อนวาง shot ใน pack 🗣): การ์ด Flow ที่ `speak_too_long` → `script.condense()` mimo ครั้งเดียว งบ `studio.speech_budget()` = units×7.875×0.92/span (ไทยนับตัวอักษรไม่นับช่องว่าง, en นับคำ), ตีกลับ 1 ครั้งถ้าเกินงบ/ตัวเลขใหม่ (`research.unsourced_numbers` เทียบต้นฉบับ)/ละติน/ขีด → `prepare_narration` วัดใหม่ ≤2 รอบ → เขียนทับ narration/spoken ใน `clip_wait.script` (ซับตาม, lines คงเดิม, pronunciation_checks กรอง). ข้อความ pack บอก "✂️ ย่อการ์ด N (x วิ): …". พัง = บทเดิม + ⚠️ เดิม
- **บั๊ก export เงียบ**: 12:36 pack v3 เขียน pack.json แล้ว `sendDocument` ConnectTimeout → token ไม่เข้า `clip_wait.versions` → หน้าเว็บโชว์ v3 ผู้ใช้อัป 55MB 13:31 ไฟล์นอนใน inbox ไม่มีใครเคลม. แก้: ลง versions ทันทีหลัง write_pack (ก่อนส่ง), ส่ง script.md พัง = log แล้วไปต่อ, startup `adopt_written_pack()`. หลัง deploy adopt v3 แล้ว claim ไฟล์ได้
- export จริงยาว 56.99 วิ (คาด 60) → บอทปฏิเสธ (uneven) เสนอปุ่ม cut evenly. scene detect: รอยต่อที่ 10 / 19.04 / 29.00 / 38.03 / 47.99 = shot 10/9/10/9/10/9 วิ (Flow "10s" ออกมา ~9 วิ ทุกใบที่สอง?) → cut evenly คลาด ~0.5 วิ 3 จุด
- ตรวจ: sf-test 565 passed/2 skipped (+11), root 64, ruff 55 = baseline. Deploy ตอน idle, 5 containers Up
- ค้าง: ผู้ใช้ตัดสินใจ export นี้ (บทถูกตัดกลางคำอยู่แล้ว แนะนำวาง pack ใหม่ให้บอทย่อ); ลองวาง script.md ใหม่ใน Storyboard Studio; ทำไม shot 10s ออกมา 9 วิ (ถ้าจริง `SPEAK_LONG_SHOT` ต้องเป็น 9 หรือรองรับตัดตามรอยต่อฉาก); push
- **ต่อ (14:00-14:20)**: credits คิดตามความยาว shot (ผู้ใช้ให้ราคา 8 วิ = 12, 10 วิ = 15 → `studio.credits(shots, seconds)` pro rata) `8090400`
- `condense()` live บน NAS: ขอ "max N ตัวอักษร" → flash เงียบ 240 วิ แล้ว 600 วิ (การ์ดเดียวก็เงียบ) ขณะที่คำขอ trivial ตอบใน 6 วิ = โมเดลวนนับตัวอักษร. เปลี่ยนเป็น `keep_percent` (กะเอา ไม่นับ) → flash 15 วิ / pro 6 วิ; 6 การ์ดจริง 210 วิ (retry 1) ทุกใบอยู่ในงบ, slack 15% (TTS วัดใหม่คือด่านจริง), budget = Script budget, timeout → ScriptError, เพิ่มกฎคงคำถาม/hook เปิดการ์ด (รอบทดสอบตัด "เคยสงสัยไหมว่า" ทิ้ง) `87ba0eb`. deploy แล้ว (idle) grep ในคอนเทนเนอร์เจอ keep_percent
- แก้ calibration: shot 10 วิที่สะอาดมีใบเดียว (shot 5 พูด ~70% ของ take 13.5 วิ แล้วเงียบ ~1.4 วิก่อนจบ); shot 2/6 ใน export ออกมา ~9 วิ ไม่รู้สาเหตุ (silencedetect: เสียงพูดชนรอยตัด 10.0/19.04/29.0 = ถูกตัด/trim)
- ผู้ใช้กด ✂️ cut evenly เอง 14:01 → หั่น + render เสร็จ 14:02:24 ส่งคลิปแล้ว (`/output/20261020-1402-หน้าเด็กไม่ต้องพึ่งครีมแพง-…mp4`) ก่อน deploy รอบสอง (restart 14:14) — รอยตัดคลาด ~0.5 วิ ที่การ์ด 1/3/5
- ผู้ใช้ตอบ: shot ที่ 9 วิ = ตัดเองใน Studio ~1 วิ/shot ตรงที่เสียงขาด (ไม่ใช่ Flow) และผล cut evenly ดูโอเค → ไม่ต้องทำตัดตามรอยต่อฉาก. สั่ง push แล้ว
- ค้าง (เดิม): ผู้ใช้ดูคลิป 14:02 (lip sync รอยต่อ + ซับยาวกว่าเสียงในการ์ดที่ถูกตัด), ลองวาง script.md ทรงใหม่, shot 10 วิ ได้ 9 วิ? (ถามว่าตั้งกี่วิ/Studio trim ไหม; ถ้าบ่อยทำตัดตามรอยต่อฉากแทน cut evenly), push. (`/settings` ผู้ใช้ตั้งแล้ว: th=kim, footage=all, 🗣 on)
- **ปิดงาน 2026-10-20 ("จบงาน")**: main = origin/main (push แล้วถึง docs commit ล่าสุด), NAS รัน `87ba0eb` (deploy 14:14, idle, 5 containers Up). sf-test 566 passed/2 skipped, root 64, ruff 55 = baseline.
  ค้างฝั่งผู้ใช้: วาง script.md ทรงใหม่ใน Storyboard Studio, 🎞 ครั้งหน้าดูบทที่บอทย่อ (การ์ดแรกยังเป็นคำถามไหม — กฎคง hook ยังไม่ได้ลองกับโมเดลจริง), ดูคลิป 14:02. ไม่มีงานโค้ดค้าง

## 2026-10-20 (4) — 🎞 Studio สำหรับคลิปสินค้า phase 1: Telegram `/shop` (`fdd5379`, `ce0eafa`, `e10661f`)
- ผู้ใช้ขอ: เอา flow Storyboard Studio ไปใช้กับโหมด shop (Shopee affiliate) บังคับ Flow ล้วน (ไม่เอา Pexels) + ตัวละครพูดเองเสมอ. เลือก: **ทำได้ทั้ง Telegram /shop และเว็บ Creator Studio**, สินค้าเข้า Flow เป็น **Ingredient**, **ไม่เอาการ์ดราคา**
- ใช้งานจริงก่อนหน้า: Creator Studio มี 1 job, /shop บอท 1 คลิป (p261014152504) — ทั้งคู่แทบไม่ได้ใช้
- spec `docs/superpowers/specs/2026-10-20-shop-studio-pack-design.md` + ADR `docs/adr/0018-shop-studio-pack.md`. แบ่ง phase: 1 = แกน + Telegram (เสร็จ), 2 = เว็บ Creator Studio (ยังไม่ทำ — ต้องอ่าน invariants ของ `shop_store` ก่อน: save_plan รับ 3-6 ฉาก แต่ beats+ปิด ได้ถึง 7, accept_scene, ≤60 วิ, fenced writes; export ต้องเข้า asset store ของ job ไม่ใช่ inbox ของบอท)
- แกน `app/shop_studio.py`: `shots()` (1 beat = 1 shot + บรรทัดปิดเป็น shot สุดท้าย), `condense_check()` (กฎ Shop: `_check_voice` + ตัวเลขใน Brief + ซับ ≤2 บรรทัด), `apply_condensed()` (สร้าง lines ใหม่ด้วย `fit_lines`), `plan()` (storyboard.plan + PRODUCT_RULE + STUDIO_SPEAK_RULE, ทุกฉากต้องมี `@Product`, `@product` แปลงให้, 🤖 บังคับผู้หญิง), `copy_refs()`, `build()` (footage+เสียงตัวละครต่อ shot ผ่าน `shop_render.video_segment`/`text_layer`, ไม่มี TTS/การ์ดท้าย, ความยาว = min(เสียงหลังเล็มหาง, footage−0.03))
- `script.condense(spoken_rule=, check=)` hook; `studio.voice_piece()` แยกจาก `speaking_take()`; `studio.CLIP_ID` รับ `p`+12 หลัก; `studio.ref_path()`/`REF_NAME`; `prepare_narration(voice=)`; `storyboard.studio_markdown(product=)` + `PRODUCT_TAG`/`product_line()`
- main: ปุ่ม 🎞 บนรีวิว Pitch → `on_shop_studio()` (อัดเสียง shop voice, ก๊อปรูป, `clip_wait` kind studio + `product`, ปิด Brief → idle, `publish_pack`); `fit_speech` ใช้กฎ Shop เมื่อมี product; `_publish_version` → `shop_studio.plan` + Products line + pack.product; `product_keyboard` (ตัวละคร + ↩️/🗑 เท่านั้น); stt/sts/stp/stx/🚫 = toast ปฏิเสธ; `cancel_product` (↩️ = `reopen_brief` ต้อง idle, 🗑 ไม่แตะ Manifest); `_render_studio` → `render_shop_studio` (render lock, ไฟล์ลง `/output/shop/<id>/` + caption + shop.json render.mode studio, ปล่อย wait+ไฟล์ pack หลังส่ง); startup เคลียร์ `working`
- dashboard: การ์ดสินค้า + รูป (route read-only `/storyboard/<id>/refs/photoN.*`), Ingredients ต่อ shot, `/settings` มี select ตัวละคร 🛍
- พลาด: เขียน tests ใหม่ทับ `tests/test_shop_studio.py` (เทสต์หน้า Creator Studio 4 ข้อ) → กู้คืนจาก HEAD~1 แล้วย้ายของใหม่ไป `tests/test_shop_studio_pack.py` (`ce0eafa`)
- ตรวจ: sf-test 584 passed/2 skipped, root 64, ruff 55 = baseline
- live dry-run บน NAS (โค้ดใหม่ใน /tmp, DATA_DIR scratch) ด้วย Brief จริง p261014152504 (ไม้เซลฟี่ขาตั้ง): narration 36 วิ 7 shot ยาว 2.8-6.1 วิ ไม่มีใบไหนต้องย่อ (8 วิทุก shot = 84 เครดิต), plan 🤖 123 วิ (มี title_en/product_en ดี), plan @Kim 248 วิ (retry 1, ไม่มี title_en/product_en → fallback "the product"). ทุกฉากมี @Product, Dialogue เป็นตัวเลขอารบิก ("270 บาท"). เจอ "Shot of @Lead" → เพิ่ม `shot` ใน LEAD
- deploy 15:19 (idle, ไม่มี Brief เปิด, ไม่มี working, คิว Creator Studio done หมด) 5 containers restart=0, dashboard `/storyboard/...` 200, grep ในคอนเทนเนอร์เจอ `on_shop_studio`. ยังไม่ push
- ค้าง: ผู้ใช้ลอง 🎞 Studio กับ /shop จริง 1 คลิป (ยังไม่ verify: 2 Asset Profile ใน scene เดียว, Veo อ่านตัวเลขราคา, ฉลากสินค้าเพี้ยน, เติมคำในบรรทัดสั้นใน shot 8 วิ); **phase 2 เว็บ Creator Studio** (เขียนแผนแยกก่อน); push

## 2026-10-20 (5) — 🎞 Studio คลิปสินค้า phase 2: เว็บ Creator Studio + อัปเดตคู่มือ (`9334deb`, `22f5ea7`, `ac5e1dd`)
- ผู้ใช้: "ลุยต่อ ทำเสร็จหมด อย่าลืม update doc guideline" (คู่มือเดิมไม่อัปเดตแล้ว)
- ก่อนเริ่ม: Creator Studio ยังไม่เคย render สักงาน (job เดียว SHARP WH-B55 สถานะ draft) แต่ n8n workflow "Shop Flow Studio" active (อ่าน n8n sqlite แบบ ro ผ่าน container ชั่วคราว)
- store: job `mode` (`scenes`/`studio`) + `character` (`CHARACTER` regex), เปลี่ยน mode = ล้าง plan+export; `save_plan` studio 3-7 ฉาก, `_studio_plan()` (worker ต้องมี `plan.studio`; หน้าเว็บแก้ได้แค่ชื่อ/caption/hashtags/badge — `STUDIO_LOCKED` + `end_narration/end_spoken` ล็อก, `plan.studio` เอาของเดิมเสมอ); asset kind `export` (mp4/mov, หลังยืนยันแผน, studio เท่านั้น; อัปทีละฉากใน studio = ปฏิเสธ); `validate_asset` export → `export.status` probed + enqueue `cut_export`; `request_even_cut()`; `set_export_result()` (fenced asset_id, ย้ายไฟล์เข้า assets เป็น `scene`+`voice` valid, set media_id/voice_id); `request_render` บังคับ voice_id + ใส่ voice ใน snapshot, fingerprint รวม mode
- worker: `generate_plan` studio → `_studio_plan` (measure → fit (พังได้ ใช้บทเดิม) → `character_for` (คลัง/🤖; /data ro เลยไม่ cache คำแปล) → `shop_studio.plan` → `studio_plan`); `cut_export` (fits ±0.5 หรือ even → `studio.cut_file` ใต้ render lock → set_export_result; error อะไรก็ตาม = failed ไม่ค้าง probed); `probe_asset` ส่ง `export=` ให้ probe
- `shop_media.probe(export=True)`: ยาวได้ 180 วิ (เดิม 60 — pack 7 shot × 10 วิ = 70 วิ จะโดน invalid), decode 300 วิ, ต้องมีเสียง
- `shop_render`: `canonical_plan` studio validate เฉพาะ beats (ฉากสุดท้ายคือบทปิด), `build_snapshot` → `_build_studio` → `shop_studio.build_shots`
- core: `studio.cut_file()` (generic, `cut()` ใช้ต่อ), `shop_studio.build_shots/measure/fit/studio_plan`
- API: `POST /shop/api/jobs/{id}/export`, `POST …/export/even`, Product/Edit มี mode/character, pack zip มี script.md; views ส่ง characters (shop API mount `/config:ro` + `CONFIG_DIR` ใน compose); ฟอร์มสินค้ามี select วิธีทำคลิป + ตัวละคร; `shop.js` กล่อง 🎞 Studio pack (สรุป shot/วิ/เครดิต, prompt ตัวละคร, รูปสินค้า, script.md + คัดลอก/zip, อัป export + สถานะ + ✂️ หั่นเท่าๆ กัน) อยู่เหนือการ์ด shot; การ์ด shot read-only + ติ๊กตรวจสินค้าเพี้ยน + รับ shot
- ตรวจ UI: seed job studio ใน image (`uvicorn` + mount /static เอง เพราะ prod เสิร์ฟ /static จาก dashboard ผ่าน nginx) แล้ว headless Chrome screenshot — แสดงถูก (เครดิต 51 = 12+12+15+12)
- คู่มือ HTML: `docs/studio-pack-guide.html` (defaults /settings, 🗣/↩️/🗑/swap, ย่อบทเอง, เครดิต 8/10 วิ, script.md ทรงใหม่, ตัดท้าย shot → cut evenly, ข้อความใหม่, ชี้ไป shop), `docs/shop-guide.html` (ส่วน `#studio` ใหม่ + ปุ่ม 🎞 ตอนรีวิว + แก้ลิงก์ `shopee-short/*` ที่ลบไปแล้ว → `/shop/revenue`), `docs/shop-flow-studio-guide.html` (ส่วน `#studio-mode` + ขั้น 5 เลือกวิธีทำคลิป)
- ตรวจ: sf-test 593 passed/2 skipped (+ เทสต์จริง ffmpeg: export 32/28/70 วิ, หั่น, render snapshot, export เงียบ = invalid, บทย่อผ่าน validate_plan), root 64, ruff 55 = baseline
- live dry-run worker จริงบน NAS (โค้ดใหม่ใน /tmp ของ shop-worker, Store scratch, Brief ขาตั้งกล้อง + รูปจริง, character kim): รอบแรก **plan พังทั้ง 2 attempt** (ไม่มี overview.title / ฉาก 1 ไม่มี @Product) → แก้ `a7d11f5`: `storyboard.plan(overview_defaults=, attempts=)`, shop ใส่ @Product ให้เองก่อน negatives แทนการตีกลับ, 3 attempt. รอบสองผ่าน: generate 265 วิ, validate ผ่าน, 7 ฉาก 56 วิ 84 เครดิต @Kim
- deploy (idle, ไม่มี Brief/working, คิว shop ว่าง) 5 containers restart=0, shop API เห็น `/config`, หน้า job เดิม (SHARP ไม่มีฟิลด์ mode) 200 + เห็น @Kim/@Minjee, dashboard เสิร์ฟ shop.js ใหม่, log ไม่มี error. ยังไม่ push
- ค้าง: ผู้ใช้ลองจริงทั้ง 2 ทาง (Telegram 🎞 บน Pitch / เว็บ mode Studio) — ยังไม่เคยมี export จริงผ่าน (2 Asset Profile ใน scene เดียว, Veo อ่านราคา, ฉลากเพี้ยน), คลิปสินค้า 7 shot อาจยาวเกิน 60 วิ (Shopee Video?), push
- เช็คเพดาน Shopee Video (web search): Seller Centre ทางการ SG/MY = **3–60 วิ** ไฟล์ ≤1GB (อัปผ่าน PC), 9:16, แท็กสินค้าได้ 6 ชิ้น; หน้าไทยแนะนำ 15–60 วิ (เป็นคำแนะนำ); วิดีโอหน้าสินค้า/API = 10–60 วิ ≤30MB (ไม่เกี่ยว). คลิป Studio สินค้า = ผลรวมเสียงที่พูดจริงต่อ shot (ไม่ใช่ความยาว export) dry-run ~25-35 วิ → ปกติไม่ชน 60 วิ; กรณี 6-7 shot บทยาวทุกใบอาจเกิน — เสนอเตือนตอน render ถ้า >60 วิ (ผู้ใช้ยังไม่ได้สั่งทำ)
- **ปิดงาน 2026-10-20 ("จบงาน")**: push ทั้งหมดขึ้น origin/main, NAS รัน `a7d11f5` (deploy 15:5x, 5 containers restart=0). ไม่มีงานโค้ดค้าง. ค้างฝั่งผู้ใช้: ลอง 🎞 Studio คลิปสินค้าจริง (Telegram/เว็บ) ด้วย export จริง, ลอง script.md ทรงใหม่ + บทที่บอทย่อเองของคลิป Shorts, ตัดสินใจเรื่องเตือนคลิป >60 วิ

## 2026-10-21 — ส่อง MoneyPrinterTurbo (harry0703, MIT, 133k★) ว่าช่วย Shopee affiliate ได้ไหม — ตอบอย่างเดียว ไม่แก้โค้ด
- MPT = topic → LLM script → stock footage (Pexels/Pixabay/Coverr) หรือ text-to-video จ่ายเงิน (Seedance/MiniMax H3/MuAPI/WaveSpeed) → TTS (edge-tts ฯลฯ) → ซับ+BGM → moviepy. **ไม่มีอะไรเฉพาะสินค้า** (grep price/product/商品 = 0), video gen เป็น text-to-video ล้วน ไม่มี image-to-video = สินค้าในคลิปไม่ใช่ของจริง
- `video_count` (≤5) = สคริปต์เดิมสุ่ม footage ใหม่ ไม่ใช่ hook variant
- `upload_post.py` = SaaS Upload-Post โพสต์ TikTok/IG/YT Shorts เท่านั้น **ไม่มี Shopee Video / Facebook**
- `twelvelabs.py` = Marengo rerank search terms + Pegasus QA คลิปว่าตรงสคริปต์ไหม (จ่ายเงิน, ต้อง public URL)
- สรุปให้ผู้ใช้: ไม่ต้อง deploy/ย้ายไปใช้ (Shop ของเราเลยจุดนั้นแล้ว + moviepy แนะนำ RAM 8GB บนเครื่องที่ OOM มา 2 ครั้ง); ไอเดียที่คุ้มขโมย = hook variant หลายเวอร์ชันต่อสินค้า ผูก Sub ID ต่อ variant แล้วให้ CSV revenue ตัดสิน; รองลงมา = QA footage อัตโนมัติ, Pixabay เป็นแหล่งสำรองของ Pexels (เส้น Shorts). ไม่แนะนำ Upload-Post (ไม่ถึง Shopee + ขัดหลักกดอัปเอง)
- ค้าง: รอผู้ใช้เลือกว่าจะทำ variant A/B ไหม

## 2026-10-21 (2) — คลิปเกิน 50 MB แล้วปุ่มอัป YouTube หาย (`7e4f6dc`, deploy + push แล้ว)
- ผู้ใช้: คลิป 08:11 (เปแอสเช vs บาร์ซ่า) ขึ้น "ส่งไฟล์เข้า Telegram ไม่ผ่าน แต่คลิปอยู่บน NAS แล้ว" แล้วไม่มีปุ่มอัป
- ต้นเหตุ: คลิป 62.2 วิ @ 7.3 Mbps = 57 MB เกินเพดาน bot API 50 MB → `sendVideo` 413 `Request Entity Too Large`; ปุ่ม `upload:<clip_id>` ผูกกับข้อความวิดีโอที่ส่งไม่ถึง. `state["uploads"]` บันทึก entry ไว้แล้วแต่ `message_id=None` = ไม่มีปุ่มบนจอ
- แก้: `main.send_video()` ส่งไม่ผ่าน = ข้อความแจ้ง (บอกขนาด MB) **พก `reply_markup` ของผู้เรียกไปด้วย** และคืนข้อความนั้นเป็น sent (message_id ไว้ retire ปุ่มหลังอัป). shop callers ไม่ส่งปุ่ม = เหมือนเดิม. เทสต์ `test_a_clip_telegram_refuses_still_gets_its_upload_button`
- คลิปเช้านี้: ส่งปุ่มให้ด้วยมือหลัง deploy (msg 4016) + เขียน message_id ลง `uploads["20261021-080635-412"]`
- ตรวจ: sf-test 595 passed/2 skipped. deploy ตอน idle, 5 containers Up, grep ในคอนเทนเนอร์เจอโค้ดใหม่
- เห็นระหว่างทาง: snapshot ช่อง en 10:00 พัง `invalid_grant` "Account has been deleted" — refresh token ช่องอังกฤษตาย (บัญชีถูกลบ) ยังไม่ได้แตะ
- ค้าง: push; คลิปยาว >~55 วิ ยังดูในแชทไม่ได้ (ถ้าอยากได้ preview ต้อง encode สำเนาเล็กส่งแทน — ยังไม่ทำ); ตัดสินใจเรื่องช่อง en
- **ปิดงาน 2026-10-21 ("จบงาน")**: commit notes + push ขึ้น origin/main, NAS รัน `7e4f6dc` (5 containers Up). sf-test 595 passed/2 skipped. ค้างฝั่งผู้ใช้: กดปุ่มอัปคลิป 08:11 (msg 4016), ตัดสินใจช่อง en (refresh token ตาย — ต้อง `scripts/youtube_auth.py` ใหม่ถ้าจะใช้), อยากได้ preview เล็กในแชทไหม

## 2026-10-30 — "render ล้มเหลว: ffmpeg … narration.mp3 No such file" 08:33: สืบสวนอย่างเดียว ยังไม่แก้โค้ด
- ต้นเหตุ: Telegram API ล่ม (Bad Gateway) 08:19–08:31 → 🎬 ที่ผู้ใช้กดซ้ำระหว่างนั้นค้างคิว แล้วมาพร้อมกันใน getUpdates เดียว 08:31:42 = 4 callback
- `on_callback` เช็ค `mode != "review"` แล้ว `spawn(do_render)` แต่ `do_render` ตั้ง `mode="rendering"` **หลัง** `await close_prompt()` (network) → ทั้ง 4 ผ่านด่านก่อนตัวไหนตั้ง mode = render ซ้ำ 4 รอบ (editMessageText fail 4 ครั้ง = หลักฐาน)
- workdir ชื่อละเอียดแค่วินาที → 2 รอบได้ `20261030-083142` ร่วมกัน. `render_slot` กันการ encode ซ้อนแต่ไม่กัน workdir: รอบ A render เสร็จ 08:32:47 แล้ว `sendVideo` ReadError (Telegram ยังแกว่ง) → "render ล้มเหลว:" ข้อความว่าง → `finally` rmtree workdir ขณะรอบ C ใช้ dir เดียวกันอยู่ → footage/narration.mp3 หาย → ffmpeg error ที่ผู้ใช้เห็น
- `st.to_idle()` ใน finally ของ A ล้าง `clip_id` ของ state ที่แชร์กัน → manifest.update ของรอบหลังๆ + do_upload เป็น no-op: manifest `20261030-081303-552` ค้าง `render_failed`/`published=False` ไม่มี video_id ทั้งที่อัปแล้ว `6EtAvFfTuCE` 08:35:35 (mtime manifest 08:33:55). history topic ว่าง
- ไฟล์บน NAS: 3 mp4 (`20261030-0832/0833/0834-ดาวโจนส์…`) render สำเร็จ 3 จาก 4
- เสนอแก้: ตั้ง mode=rendering แบบ sync ก่อน spawn (หรือก่อน await แรก), workdir ไม่ซ้ำ (mkdtemp/clip_id), ซ่อม manifest ด้วยมือ
- **ผู้ใช้สั่งทำ → แก้แล้ว (`b7c2df4`)**: `on_callback` ตั้ง `state["mode"]="rendering"` ก่อน `spawn(do_render)` (render_parked ปลอดภัยอยู่แล้ว pop `parked` ก่อน await แรก); workdir = `%Y%m%d-%H%M%S-<token_hex(3)>`. เทสต์ใหม่ 2 ข้อ (4 tap ใน batch = spawn 1, 2 render วินาทีเดียว = 2 dir) แดงก่อนแก้. sf-test 597 passed/2 skipped
- deploy (bot idle) 5 containers Up, grep ในคอนเทนเนอร์เจอโค้ดใหม่, log ไม่มี error
- ซ่อมข้อมูล (stop bot → temp container `--volumes-from` → start, backup `*.bak-20261030` ข้างไฟล์): manifest `20261030-081303-552` → `rendered`/`published=True`/`video_id=6EtAvFfTuCE`/public/08:35:35, history entry ใส่ topic, ลบ `uploads[20261030-081303-552]` (ปุ่ม msg 4338 ไม่มีอยู่แล้ว — editMessageReplyMarkup ตอบ not modified)
- ไฟล์ที่อัปจริง = `20261030-0833-…mp4` (ยืนยันจาก YouTube `fileDetails.fileSize` 17508422). `0832` กับ `0834` (+srt/txt) ผู้ใช้สั่งลบ → ลบแล้วผ่าน `docker exec rm` (ไฟล์เป็นของ root, `sudo rm` ต้องใช้รหัส)
- ผู้ใช้ถาม rotation: **ไม่มี** — โค้ดไม่ลบอะไรใน `/output` เอง (ลบแค่ workdir, pack Studio, inbox). `/volume1/shorts` 4.6 GB (mp4 ไทย 248 ไฟล์ 3.3 GB, en 927 MB, bgm 232 MB, footage 161 MB), ~100 คลิป/เดือน ≈ 1.7 GB/เดือน, volume1 ว่าง 5.5 TB. ถ้าจะทำ: ลบเฉพาะ mp4 ของคลิปที่อัปแล้วเกิน N วัน เก็บ .txt/.srt (backfill อ่าน) — รอผู้ใช้ตัดสินใจ
- ไม่ได้แก้: `to_idle()` ของรอบหนึ่งล้าง `clip_id` ที่รอบอื่นใช้ (หายไปพร้อม guard แล้ว แต่ do_render ยังอ่าน `state["clip_id"]` ตอนท้าย ไม่ได้ snapshot)

## 2026-10-30 (2) — ลบ mp4 ของคลิปที่อัปแล้วเกิน 7 วันเอง (`app/prune.py`)
- ผู้ใช้: "ทำเลย เก็บ 7 วัน". `prune.run()` วันละครั้งใน poll loop (stamp `state["last_prune"]` ก่อนลบ): mp4 (+ปก `.jpg`) ใน `/output` + `/output/en` แบบ non-recursive, mtime > `CLIP_KEEP_DAYS` (7), title บรรทัดแรก `.txt` อยู่ใน `history.json`, ไม่อยู่ใน `prune.held(state)` (uploads ที่ `message_id` ยังอยู่ + `last_clip` เมื่อ `upload_message_id`). `.txt`/`.srt` เก็บ (backfill)
- เทสต์ `tests/test_prune.py` 7 ข้อ. sf-test 604 passed/2 skipped, root 68, `make check` ผ่าน
- dry-run บน NAS ก่อน deploy (stub unlink): 313 ไฟล์เกิน 7 วัน → ลบ 261 (3.23 GB), เก็บ 52 ที่ไม่อยู่ใน history (คลิปแรกๆ 26/08 ที่อัปก่อนมี history + ที่ไม่ได้อัป), held 8. history 281 uploads/279 title, ไฟล์ที่ title ตรง 283 = re-render ชื่อซ้ำโดนด้วยแค่ ~4
- deploy (idle) → รอบแรกตอน startup 12:17:57 "ลบ … 261 ไฟล์", `/volume1/shorts` 4.6 → 1.6 GB, เหลือ mp4 63 ใน root, `.txt` 248 ครบ, 5 containers Up
- **ปิดงาน 2026-10-30 ("จบงาน")**: main = origin/main, NAS รัน `96e7c4f` (fix render ซ้ำ `b7c2df4` + prune) 5 containers Up. sf-test 604 passed/2 skipped, root 68, `make check` ผ่าน. ไม่มีงานโค้ดค้าง
  ค้าง/ข้อสังเกต: mp4 เก่า 52 ไฟล์ที่ไม่อยู่ใน history ไม่ถูก prune (ผู้ใช้ลบเองได้); `do_render` ยังอ่าน `state["clip_id"]` ตอนท้ายแทน snapshot (ไม่มีผลแล้วหลัง guard); ช่อง en token ตาย (เดิม); backup `*.bak-20261030` ใน `/data` ลบได้เมื่อมั่นใจ

## 2026-11-03 — ไอเดีย Browser Use / Mobile Use กับ `/shop`: ตอบอย่างเดียว ไม่มีโค้ด
- รายละเอียดที่ `shopee-analyst/.notes/daily_log.md` 03/11. ส่วนที่แตะ stack นี้ (ข้อเสนอ ยังไม่ทำ): ให้ shopee-analyst ส่งคำแนะนำผ่าน bot shorts-factory (sendMessage ไม่ชน getUpdates) + callback เปิด Brief `/shop` prefill ชื่อสินค้า/มุมคลิป; บรรทัดเตือนเปิดป้าย AI ใน caption คลิป 🎞 Studio สินค้า. ไม่ automate Flow/การโพสต์ (เหมือนเดิม). ไม่มี commit/deploy

## 2026-11-23 — บอทค้าง "กำลังเขียนสคริปต์" 27 ชม. + คนดูบอกช่องเล่าข้อมูลเก่า (`44a61f6`, deploy + push แล้ว)
- อาการ: ทั้งวันไม่ได้คลิป พิมพ์หัวข้อ (E20 vs 91/95) 15:31 ได้ "⏳ กำลังเขียนสคริปต์อยู่"
- ต้นเหตุ: 22/11 12:04 รอบอัตโนมัติ (ราหูย้ายราศี) เขียนสคริปต์เสร็จ แต่ `say()` ส่งสคริปต์เข้า Telegram โดน `httpx.ConnectTimeout` → exception หลุดจาก `make_script()` (try ครอบแค่ `write()`) → `mode=writing` ค้าง ไม่มี task รัน → ทุกหัวข้อตอบ busy, รอบ /trends อัตโนมัติไม่ยิง (รอ idle)
- ปลดทันที: `docker restart shorts-factory` 15:40 (startup คืน BUSY_MODES เป็น idle) → รอบ 12:00 ที่ค้างยิงทันที → ผู้ใช้ทำคลิปได้ อัป `qLelO58dnBA` 15:49
- แก้ (`44a61f6`):
  - `main.reap_orphan()` ใน poll loop: mode อยู่ใน BUSY_MODES แต่ `_running` ไม่มี task ที่ยังรัน = งานตายไม่คืนสถานะ → `to_idle`, pop `pair`, manifest ที่ยัง `drafting` → `generate_failed`/`render_failed`, `drop_orphan()` บอกในแชท. ตรวจแล้วทุกที่ที่ตั้ง writing/rendering อยู่ใน task ที่ spawn (หรือตั้งแบบ sync ก่อน spawn ใน on_callback) — task อื่นที่รันอยู่ทำให้ช้าได้เท่านั้น ไม่ปลดก่อนเวลา
  - `shared/telegram.py` `Bot.api` retry `ConnectError`/`ConnectTimeout` 3 ครั้ง (5/10 วิ) — คำขอไม่ถึง Telegram ส่งซ้ำไม่ซ้ำข้อความ; `ReadTimeout` ไม่ retry (อาจส่งถึงแล้ว). sync-shared แล้ว
  - `manifest.covered(locale)` = title + `trend.from` ของคลิปที่ rendered/published ใน 90 วัน (cap 150 ≈ 50 วัน, ~14k ตัวอักษร) → `suggest_topics(covered=)` ต่อท้าย user message ให้ข้ามกระแสที่ทำไปแล้ว. เดิมตัวเลือกหัวข้อไม่รู้ประวัติเลย (`recent_titles` 30 อันไปแค่ตอนเขียนสคริปต์)
- เรื่อง "ข้อมูลเก่า" (ตรวจ manifest): Skibidi Toilet "คืออะไร" ทำ 3 รอบ (13/09, 10/10, 01/11) ทุกรอบมาจากกระแสตอนใหม่ (`skibidi toilet 81/82/83`); วัดอรุณ 08/11 จากกระแส `วัดอรุณราชวรารามราชวรมหาวิหาร` ได้คลิปสถาปัตยกรรมทั่วไป research ได้ wiki/บทความเก่า. 97 คลิปจาก trends ตั้งแต่ 20/10: evergreen 88 (91%) spike 9; ซ้ำ: Dune 3, GTA 6 3, โครงสร้างราคาน้ำมัน 4, PM2.5 2, ฝนใต้ 2, สลากออมสิน 2, iPad mini 2
  - ต้นเหตุเชิงออกแบบ: `TRENDS_PROMPT_TH` สั่ง "หัวข้อที่อธิบายได้ด้วยข้อเท็จจริงที่อยู่ตัวแล้ว" + "ถ้ากระแสมาจากหนัง/ซีรีส์/เกม ให้เล่าตัวงาน (จักรวาลนี้เล่าเรื่องอะไรมาบ้าง)" = ทุกกระแสกลายเป็นคลิปพื้นหลัง ทิ้งเหตุที่มันเป็นกระแส. กฎนี้มีไว้กันบอทแต่งข่าวคนจริง — **ยังไม่แก้ รอผู้ใช้ตัดสินใจ** (ทางเลือก: มุม "ทำไมกำลังเป็นกระแส/มีอะไรใหม่" บังคับ research ค้นด้วย `from` + จำกัดความใหม่ เหมือนด่าน RESULT_TOPIC)
- ตรวจ: sf-test บน NAS (Docker local ไม่รัน → tar app/tests ไป `/tmp/sf-test` แล้ว `docker run --network none` image `shorts-factory-shorts-factory:latest`) 609 passed/2 skipped; root 79 passed (`uv run --no-project --with pytest --with pyyaml --with jsonschema`); ruff = baseline 10. root `.venv` ไม่มี pytest/yaml แล้ว (`make test`/`make check` พัง ต้องใช้ uv)
- deploy (bot idle) 5 containers Up, grep ในคอนเทนเนอร์เจอโค้ดใหม่, log ไม่มี error. push แล้ว
- dry-run picker จริงหลัง deploy (`trends.collect('th')` + `suggest_topics(covered=)` ไม่แตะ state): ยังเสนอ "GTA 6 vs GTA 5" ทั้งที่อยู่ใน list — คลิป 15:49 (`qLelO58dnBA`) ก็คือ GTA 6 vs 5 ครั้งที่ 4. แก้ `9982ecc`: list ขึ้นก่อน กระแสตามหลัง กฎย้ำท้าย "ห้ามเรื่องเดียวกัน (เกม/หนัง/สินค้า/คำศัพท์) แม้เปลี่ยนมุม". dry-run ซ้ำ (container ชั่วคราว `--env-file` + `--volumes-from :ro`): 5 หัวข้อ ไม่มีเรื่องที่ทำแล้ว แต่ยังทรง "X คืออะไร" ทั้ง 5 (LPGA/OECD/Travel Ban/…) = ยืนยันว่าความเก่าอยู่ที่กฎ prompt. deploy + push แล้ว
- ผลข้างเคียงที่ตั้งใจ: กระแสวนซ้ำ (ราคาน้ำมัน, PM2.5, ดาวโจนส์) จะถูกข้าม ~50 วัน
- ข้อสังเกต: `Bot.api` timeout=60 ครอบ connect ด้วย → outage จริง say() หนึ่งครั้งอาจรอ ~3 นาที (ยังไม่แก้ — `httpx.Timeout(60, connect=10)` ถ้าจะแก้)
- E20 vs 91/95 ที่ผู้ใช้พิมพ์ 15:31 โดนปฏิเสธตอนค้าง ยังไม่ได้ทำ
- ค้าง: ผู้ใช้ตัดสินใจเรื่องกฎ freshness ของ trends prompt

## 2026-11-23 (2) — หัวข้อจาก trends = มุม "มีอะไรใหม่" เขียนจากข่าว 7 วัน (`b58eca5`, deploy + push แล้ว)
- ผู้ใช้: "ทางที่เสนอ จัดมาให้ผมเลย"
- probe Tavily ก่อน: `topic=general`+`time_range=week` ไม่กรองจริง (ได้บทความ Mubarak, สแปมโป๊กับคำ `สลึง`); `topic=news`+`days=7` ได้แถวมีวันที่ (GTA 6 ยอดขาย 20/11, ราหูย้าย 22/11, ไต้ฝุ่น 20/11). แต่ match แบบความหมาย: `คนโง่รักเขลา` ได้ข่าว BBC คนละเรื่อง → กรองให้ title/content มีคำค้น (คำ ≥3 ตัวอักษร)
- โค้ด: `TRENDS_PROMPT_TH/EN` ใหม่ (ต้องบอกว่าทำไมเป็นกระแสตอนนี้, ห้ามปูพื้นล้วน "X คืออะไร"/"จักรวาลนี้เล่าอะไรมาบ้าง", field `search` 1-4 คำ, ขอ 7, ยังห้ามการเมือง/คดี/ผลแข่ง/เรื่องส่วนตัวคนจริง); `research._search()` + `recent(queries)` (dated + mentions); `main.with_news()` ค้นทีละหัวข้อ 1 query (`search`→`from`→topic) โชว์ ≤5 ที่เจอข่าว + บรรทัด 📰 วันที่/หัวข่าว, ข่าวติดไปใน `suggested[].news` → `trend_origin` คืน → `make_script` pop ออกก่อนเขียน manifest `trend` แล้วใช้เป็น Fact sheet ไม่ค้นซ้ำ; ไม่มีข่าว = ปฏิเสธ (`no_recent_news`, `STALE_REFUSAL`), `!` ข้าม, ไม่มี key = แบบเดิม; `make_script` คืน False ตอนปฏิเสธ → `auto_pick` สุ่มลำดับแล้วลองหัวข้อถัดไป (หยุดถ้าคนเริ่มงานอื่น); `generate(fresh=)` + `FRESH_NOTES` hook ต้องเป็นเรื่องที่เพิ่งเกิด, `state["fresh"]` (อยู่ใน IDLE_FIELDS) ใช้ตอนแก้สคริปต์; fact sheet ใส่วันที่ข่าว
- หัวข้อที่พิมพ์เอง (ไม่ได้มาจากลิสต์) ไม่โดนด่านนี้ ใช้ research แบบเดิม
- dry-run จริง (container ชั่วคราว): picker 7 หัวข้อทรงข่าวแล้ว (เช่น "คนโง่รักเขลา EP.15 ไปถึงไหนแล้ว", "สายการบินเทผู้โดยสาร สิทธิอะไรบ้าง" 📰 22 Nov), 4/7 เจอข่าว ก่อนเพิ่ม relevance filter; หลังเพิ่ม `คนโง่รักเขลา` = NONE (ถูก), GTA/ราหู/skibidi ยังเจอ
- Tavily plan Researcher 1000/เดือน ใช้ไป 71 (23/11) — ใหม่ ~7/รอบ × 3 รอบ/วัน ≈ 630/เดือน + หัวข้อพิมพ์เอง. เช็คได้ `GET https://api.tavily.com/usage`
- ตรวจ: sf-test บน NAS 618 passed/2 skipped, root 79 passed, ruff ไม่เพิ่มจาก baseline. README stack + CLAUDE.md อัปเดต. deploy (idle) 5 containers Up, grep เจอโค้ด, log ไม่มี error
- ค้าง/ดูต่อ: รอบ /trends ถัดไปจริงเหลือกี่หัวข้อ (ถ้าบ่อยครั้งเหลือ 0-1 = ขอเพิ่ม/ผ่อน days); ใช้ Tavily จริงต่อเดือน; คุณภาพสคริปต์ที่เปิดด้วยข่าว (ตัวเลขต้องมาจากข่าว — validate เดิม)
- **ปิดงาน 2026-11-23 ("จบงาน")**: main = origin/main (`891bf6b`), NAS รัน `b58eca5` (5 containers Up). sf-test 618 passed/2 skipped, root 79 passed. ไม่มีงานโค้ดค้าง. แตะนอก stack: `shared/telegram.py` (connect retry, sync แล้ว) + root `CLAUDE.md` (แถว shorts-factory)
  ค้าง/ดูต่อ: รอบ /trends จริงเหลือกี่หัวข้อหลังกรองข่าว (0-1 บ่อย = ขยาย days/ขอเพิ่ม), Tavily ใช้ต่อเดือน (`GET /usage`), คุณภาพสคริปต์ที่เปิดด้วยข่าว, ผู้ใช้ยังไม่ได้ส่งหัวข้อ E20 vs 91/95 ใหม่. ข้อสังเกตไม่แก้: `Bot.api` timeout=60 ครอบ connect (outage จริง say() รอได้ ~3 นาที), root `.venv` ไม่มี pytest/yaml (`make test`/`make check` พัง → ใช้ `uv run --no-project --with …`), Docker local ไม่รัน → เทสต์บน NAS

## 2026-11-30 — ถอด `/shop` ทั้งหมด (ผู้ใช้ย้ายไปทำคลิป Shopee ด้วย hermes-agent ล้วน)

- ลบ: `app/shop*.py` (10 ไฟล์), static/templates shop, tests `test_shop*` (13), docs shop 3 ไฟล์, `n8n/workflows/Shop_Flow_Studio.json` + `n8n/docs/shop-flow-studio.md`, container `shorts-factory-shop` + `-shop-worker`, Telegram `/shop` + 🎞 Studio สินค้า (product branch ใน main.py studio code: `product_keyboard`/`cancel_product`/`render_shop_studio`/condense rules/shop voice), `/storyboard/<id>/refs/*`, nav Shop, ตัวละคร default ช่อง `shop` (`characters.CHANNELS` = th/en; key `shop` เก่าใน characters.json ถูกเมิน), `studio.CLIP_ID` ไม่รับ `p`+12 แล้ว, `condense(spoken_rule=, check=)` ออก
- เก็บไว้: 🎞 Studio pack ของคลิปปกติ (ADR 0016/0017) — upload เว็บ >20MB เดิมวิ่งผ่าน Shop API → แยกเป็น service ใหม่ `shorts-factory-inbox` (`app/inbox_api.py`, 128m, mount `/output` อย่างเดียว ไม่มี env_file) `GET /inbox/session` + `POST /inbox/<token>` (CSRF cookie `inbox_csrf`, ftyp, 100 MiB) → `/output/studio-inbox`; nginx `/inbox/`; `static/studio.js` ชี้ใหม่. env `SHOP_PUBLIC_URL` → `DASHBOARD_PUBLIC_URL` (vault path เดิม `stacks.shorts_factory.shop.public_url`), `SHOP_AUTOMATION_TOKEN` ออกจาก manifest (ค่าใน vault ยังอยู่ ไม่ได้ลบ)
- startup `state.drop_shop_leftovers()`: mode `shop`/key `shop`/clip_wait ที่มี `product` → ล้าง (state จริงตอนนี้ไม่มี: mode=review)
- ข้อมูลบน NAS **ไม่ได้ลบ**: `/volume1/shorts/shop` 3.9M, `shop-studio` 368K, volume `shorts_factory_shop` (shop.sqlite3 180K) — `backfill`/`prune` ยังข้าม `shop/`
- ADR 0015/0018 ใส่ Superseded, README stack/root, CLAUDE.md (แถว + ลบ section Shop Flow Studio), n8n README อัปเดต
- ตรวจ: sf-test บน NAS 473 passed (เดิม 618 − เทสต์ shop + inbox 3 + leftovers 2), root 82 passed/1 skipped, `render_env --check` ทั้ง vault+test-vault ผ่าน, ruff F ไม่เพิ่ม (3 อันเดิม)
- คำถาม self-learning (ตอบอย่างเดียว ไม่มีโค้ด): loop มีแล้วแต่แคบ — `analytics.winning_examples()` ป้อน title 3 อันดับแรก (เรียงตาม average view % ไม่ใช่ยอดวิว, 50 คลิปล่าสุด/90 วัน) เข้า prompt ตอน**เขียนสคริปต์**เท่านั้น (ผ่าน Gate แล้ว: th 295 คลิป ≥30); `/trends` picker ไม่เห็นผลงานเลย เห็นแค่ `covered` (กันซ้ำ = ตรงข้ามกับ "ทำแบบที่แมส"). day-7 views th 266 คลิป: median 994, p90 1537, max 91,733 (วอลเลย์บอลหญิง) — top 6 เป็นวอลเลย์ 5 แต่ trends ตัดหมวดกีฬา (17). เสนอ (รอผู้ใช้): ป้อน "สิ่งที่แมส" เข้า picker เป็นมุม/รูปแบบ (ไม่ใช่หัวข้อเดิม) + วัดด้วย views เทียบ median ช่อง ไม่ใช่ % ดูจบอย่างเดียว
- **สถานะ commit/deploy 30/11**: ไฟล์ที่ `git rm` ไว้ถูก commit ของ session อื่นกวาดไปด้วย (`e2bc4a9` docs(maid-tracker), index ร่วมกัน) → origin/main shorts-factory พังช่วง `e2bc4a9`..`5b76a8a` (main.py ยัง import shop); ส่วนที่เหลือ `5b76a8a` push แล้ว. **deploy แล้ว** (bot idle ตอนนั้น): `git archive 5b76a8a shorts-factory` + `.env` ขึ้น NAS, ลบไฟล์ shop ค้างใน `/volume2/docker/shorts-factory`, `--restart-only -s shorts-factory -y` (`--remove-orphans` เอา shop/shop-worker ออก). ตรวจ live: 4 containers Up (bot, dashboard, inbox, nginx), `DASHBOARD_PUBLIC_URL` มีค่าใน container, ผ่าน nginx+basic auth: `/` `/settings` `/now` 200, `/shop` 404, `/inbox/session` 200 + cookie `inbox_csrf`, POST `/inbox/<bad>` ไม่มี CSRF 403. บอทไม่มี log ตอนทำงานปกติ (docker logs ว่าง) — PID 1 `app.main` + TCP established 2 เส้น
- ก่อน deploy: n8n live `Shop Flow Studio` (id `4uYGddwteUuqsb6j`) **active อยู่** → deactivate ผ่าน API แล้ว (ไม่ได้ลบ). Uptime Kuma ไม่มี monitor shop (มีแค่ id 32 `shorts-factory`). homepage/ops-bot/hermes skills ไม่อ้าง shop
- ค้าง/รอผู้ใช้: ลบข้อมูล shop บน NAS ไหม (`/volume1/shorts/shop` 3.9M, `shop-studio` 368K, volume `shorts_factory_shop`), ลบ workflow n8n ที่ปิดไว้ไหม, vault `stacks.shorts_factory.shop.automation_token` ไม่มีใครใช้แล้ว, ยังใช้ 🎞 Studio pack คลิปปกติไหม (ไม่ใช้ = ถอด inbox ได้), ขยาย self-learning loop ไหม

## 2026-11-30 (2) — เรียนจากคลิปที่แมส (`1e39d4e`, ADR 0019, push + deploy แล้ว)
- ผู้ใช้สั่ง "จัดมาได้เลย". `app/learning.py`: อ่าน day-7 snapshot ใน Manifest ทุกคลิป (ไม่ยิง API) แมส = วิว ≥2× ค่ากลางช่อง และ `percent` ≥80% ของค่ากลาง (กัน bait), สูงสุด 8 คลิป ≤3 ต่อหมวด; หมวด ≥5 คลิป: ดี ≥1.3× / แย่ ≤0.6× ของค่ากลาง
- ป้อน: picker `/trends` (`suggest_topics(learned=learning.picker_note())` ต่อท้าย listing — จัดลำดับ + วางโครงหัวข้อแบบคลิปแมส ไม่ใช่หัวข้อเดิม, กติกาห้ามซ้ำ/ข่าว 7 วันคงเดิม) + writer (`generate(winners=learning.winning_lines())` title+หมวด ไม่ส่ง hook เพราะ hook = factor ของ Experiment). Gate 30 คลิปต่อช่องเหมือนเดิม. ลบ `analytics.winning_examples()` (เห็นแค่ 50 คลิปล่าสุด ตั้งแต่ 13/11 = ไม่เคยเห็น top 10). คำสั่งใหม่ `/learn` + /help
- ผลจริง th: 256 คลิป ค่ากลาง 1,011 วิว ดูจบ 47%, ดี: กีฬา ×1.7; แย่: การเงิน ×0.4, สุขภาพ ×0.4, เทค ×0.2; คลิปแมส 8 (วอลเลย์ 3, LISA vs JISOO, น้ำแข็งละลาย, น้ำท่วมฉับพลัน, AGT, GTA 6). en: 67 คลิป ค่ากลาง 127, ดี gaming ×2.4
- ตรวจ: sf-test NAS 481 passed (`tests/test_learning.py` 9 ข้อ), รันกับ manifest จริงผ่าน, deploy แล้ว 4 containers Up, `learning.report` ใน container ทำงาน
- ดูต่อ: รอบ /trends ถัดไปหัวข้อเอียงไปหมวดดีไหม/ยังหลากหลายไหม (ระวังวนกีฬา — YouTube chart ตัดหมวด 17 แต่ Google Trends ยังมีกีฬา), median day-7 ของคลิปหลังวันนี้เทียบก่อน (~1,000) หลังผ่าน ~2 สัปดาห์
- **ปิดงาน 2026-11-30 ("จบงาน")**: main = origin/main (`1e39d4e` code + `a471ca2` notes), NAS รัน `1e39d4e` (bot/dashboard/inbox/nginx Up). sf-test 481 passed, root 82 passed. แตะนอก stack: root `CLAUDE.md`/`README.md`, ADR 0015/0018 (superseded) + 0019 ใหม่, `n8n/` (workflow+doc ลบ, README, notes; live workflow deactivate). ไม่มีงานโค้ดค้าง
  รอผู้ใช้: ลบข้อมูล shop บน NAS / n8n workflow inactive / vault shop automation_token, ยังใช้ 🎞 pack ปกติไหม. ดูต่อ: หัวข้อ /trends หลังมี learning, median day-7 ใน ~2 สัปดาห์. ข้อสังเกต: index git ร่วมกับ session อื่น — commit ด้วย explicit paths (`git commit -- <paths>`) เสมอ

## 2026-11-30 (3) — ลบของ shop ที่เหลือทั้งหมด + ถอดช่องอัปเว็บ Studio pack (`29068e3`, push + deploy)
- ผู้ใช้: "รอคุณตัดสินใจ 1-4 จัดการเอาออกหมดได้เลย เลิกใช้หมดแล้ว"
- โค้ด: ลบ `app/inbox_api.py` + เทสต์, `app/static/studio.js`, ฟอร์มอัปในหน้า `/storyboard/<id>` (เหลือบอกให้ reply ใน Telegram), service `shorts-factory-inbox` + nginx `/inbox/` + map. ข้อความบอท: pack = "หน้า copy prompt", ไฟล์ >20MB = ส่งใหม่แบบวิดีโอธรรมดา (เดิมชี้ไปหน้าเว็บ). `/output/studio-inbox` ยังเป็นที่พักไฟล์ reply ระหว่างหั่น (`studio.claim/unclaim/sweep_inbox` คงไว้). README/คู่มือ HTML (banner + ตัดทาง B)/CLAUDE.md อัปเดต
- vault: `sops unset` `stacks.shorts_factory.shop.automation_token`, `sync_test_vault.py` (test vault re-encrypt ทั้งไฟล์), `render_env --check` ทั้งสองผ่าน. `shop.public_url` เก็บไว้ (ใช้เป็น `DASHBOARD_PUBLIC_URL`)
- n8n live: ลบ workflow `Shop Flow Studio` (`4uYGddwteUuqsb6j`, GET หลังลบ = 404) + credential httpCustomAuth `WiB5mnu7xgCtFCR0` (ไม่มี workflow อื่นใช้)
- NAS ลบถาวร (ไม่มี backup): `/volume1/shorts/shop` 3.9M, `/volume1/shorts/shop-studio` 368K, docker volume `shorts-factory_shorts_factory_shop` (ไม่มี container ใช้), `~/backups/shorts-factory-shop/` (sqlite 15/10). `/data/studio/p*` ไม่มีอยู่แล้ว
- ตรวจ: sf-test 476 passed, deploy → 3 containers Up (bot/dashboard/nginx, inbox removed), `/` `/settings` `/now` 200, `/inbox/session` 404, bot PID 1 `app.main`
- ค้าง: ไม่มี. เสนอได้ถ้าผู้ใช้ต้องการ: ถอด 🎞 Studio pack ทั้งระบบ (ADR 0016/0017) ถ้าไม่ใช้ Telegram reply ด้วย

## 2026-11-30 (4) — ถอดงาน Google Flow ทั้งหมด (`7607739`, push + deploy)
- ผู้ใช้: Studio pack ไม่ใช้แล้ว ทำคลิปจาก hermes-agent เท่านั้น → AskUserQuestion เลือก "ถอดงาน Flow ทั้งหมด" (🎞 + 🎨 + 📋 + คลังตัวละคร; เก็บ /trends → สคริปต์ → Pexels render → อัป YouTube + learning)
- main.py: ลบ ~50 ฟังก์ชันด้วย ast (on_flow/on_footage/render_parked, storyboard + sbchar + clip wait, cancel/swap, Studio pack ทั้งหมด), ปุ่มรีวิวเหลือ 🎬 render / 🗑 ทิ้ง, HELP ตัด 🎨/📋/🎞//storyboard, `make_script(supplied=)`/`do_render(supplied/narration/hold/low)` ออก, `continue_pair` ไม่ส่ง footage แล้ว (อังกฤษรีวิวเสมอ), /redo ไม่มีทาง Studio, handle(): video/document/photo → ตอบ "บอทไม่รับไฟล์แล้ว", main loop ไม่มี parked/clip_wait/inbox
- state.py: ลบ PARK/CLIP_WAIT lifetime + `parked_expired`/`clip_wait_expired`, `claim_auto_pick` ไม่ดู parked, `drop_shop_leftovers` → `drop_removed_leftovers` (`REMOVED_WAITS`)
- render.py: ลบ supplied/narration/hold/low/LOW_*/voice override, `footage_source` = `pexels`/None. script.py: ลบ FLOW prompt + `flow_prompt` + condense ทั้งชุด. dashboard: ลบ `/storyboard/*`, คลังตัวละครใน `/settings` (POST เขียนแค่ schedule+models), waiting_jobs ไม่มี parked/clip_wait, clip.html ไม่โชว์ storyboard. ลบโมดูล studio/storyboard/characters + template + guide HTML + เทสต์ 6 ไฟล์ + เทสต์ Flow ใน test_shorts_factory/test_dashboard
- secrets: manifest ตัด `DASHBOARD_PUBLIC_URL`, vault `sops unset stacks.shorts_factory.shop` (public_url), sync test vault, `render_env --check` ผ่าน, `.env` re-render (ไม่มี SHOP_/PUBLIC_URL)
- docs: README (ส่วน Flow รวมเป็น "Google Flow features — removed"), CLAUDE.md แถว shorts-factory, ADR 0005/0006/0016/0017 ใส่ Superseded
- NAS: state ตอน deploy idle ไม่มี wait ค้าง. ลบถาวร `/output/footage` 161M, `/data/studio`, `/output/studio-inbox`, `/data/character_tags.json`, `/config/characters.json` (ผ่าน dashboard container เพราะบอท mount `/config:ro`)
- ตรวจ: sf-test NAS 304 passed (เทสต์ Flow ~170 ข้อลบไป), root 82 passed/1 skipped, ruff F ไม่เพิ่ม. deploy: bot/dashboard/nginx Up, ไม่มีไฟล์ studio/storyboard/characters ใน container, `/` `/settings` `/now` `/experiment` 200, `/storyboard/<id>` 404, `/settings` ไม่มีส่วนตัวละคร
- ค้าง: ไม่มี. ดูต่อเหมือนเดิม: หัวข้อ /trends หลัง learning, median day-7 ใน ~2 สัปดาห์
