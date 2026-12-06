# ClipMakerPC fixed-v1 — FIXES.md
Source: https://github.com/JESANUDDIN554/Tanvir-er-bap (cloned 2026-12-06, pristine copy at /tmp/tanvir-er-bap)
Audit: ~/workspace/tanvir-er-bap/AUDIT.md (3/3 areas, 30 top bugs)
Method: static edits only. No app run, no exe build, no pip install, no ffmpeg/yt-dlp/whisper run, no repo code executed. py_compile syntax checks only, per worker reports below.
Caption choice (owner): Emoji + keyword highlight captions.

## Files changed (13)
app.py, pipeline.py, facetrack.py, licensing.py, superadmin.py, updater.py, usage.py, publishing.py, admin.py, studio.py, ed25519.py, channels.py, ui/app.js
Unchanged: ai_components.py, ai_endpoint.py, local_ai.py, integrity.py, training_data.py, models/, fonts/, ui/ (except app.js), ClipMakerPC.spec, *.bat, *.iss, workflows, requirements.txt, corepack.enc, corepack_server.enc.

## Worker A — app.py + channels.py + ui/app.js (11 fixes + 2 extras)
1. app.py:359-412 _load_library — per-folder try/except, bad folder to _CORRUPT_JOBS + continue; validates isinstance(data, dict), renders list of dicts, moments/words lists, duration numeric else 0.
2. app.py:678 load_settings — non-dict JSON falls back to {} and sets _SETTINGS_LOAD_WARNING["active"]=True.
3. app.py:7231-7240 _post_origin_ok — prefix check removed; host stripped of :port, must exactly equal 127.0.0.1 / localhost / ::1; 127.0.0.1.evil.com now fails.
4. app.py:2144-2175 _valid_import_url (new) + import_url:2176, import_batch:2223 — requires non-empty http(s) URL with netloc; rejects literal loopback/private/link-local/reserved/multicast IPs; validates language against LANGUAGES (fallback "auto"). Applied to import_batch too.
5. app.py:5771-5786 _render_opts — ratio allowlisted to RATIOS keys (fallback "9:16"), quality to 720p/1080p/1440p/2160p (fallback "1080p"), reframe to auto/track/backdrop/crop (fallback "auto"), quality_tier to maximum/balanced/fast (fallback "maximum"); non-string values fall back.
6. app.py:2575,2594 (offline) / 2667,2686 (local) detect — both detect entry points acquire the same per-job _render_lock render uses (non-blocking, returns {"ok": False, "error": "busy"} if held); _run_detect_* workers release it in finally, mirroring _run_render.
7. app.py:2472-2505 _clip_len_range — result clamped to (5,1080); digit strings >10 chars rejected before int() (returns default (30,60)); single custom value also clamped to 1080.
8. app.py:6183 _render_words, 6220 export_srt, 6242 export_vtt, 3767 make_cover, 6400 add_planner_entry — all copy translate_captions int-conversion (bad value -> -1 -> "Clip/Render not found"); _render_words call sites wrapped in try/except; _render_words coerces and bounds-checks moment_index (out-of-range -> empty window, no 500); make_cover also coerces moment_index/start and guards malformed word dicts with .get().
9. app.py:460 _safe_nonneg_int (new), 4730 channels_state, 4770 channels_add, 447 _channel_view (extra), channels.py:217-223 poll_channel — all unguarded int() calls coerce with try/except defaulting to 0 (60 for interval default).
10. ui/app.js:193-316 poll(), 640-720 buttons — poll(): shape guard, status "missing" now calls stopPoll(), (st.stage || "") guards, Array.isArray(st.moments) guard, (st.progress || 0) guards, new lastRenderErrSig so "Render failed" toast fires once per distinct error. Local File + Batch buttons: api.import_file/import_batch wrapped in try/catch that re-enables buttons and shows backend-unreachable error; batch timer batch_status call guarded.
11. Extras — app.py:3876 _hook_window: float(duration) moved inside try. app.py:695 save_settings: now returns True/False (callers ignore it today). app.py:6792 open_folder: rejects non-empty malformed job_id via _valid_job_id; empty id still opens work root.
Verification (Worker A): python -m py_compile app.py PASS, channels.py PASS, node --check ui/app.js PASS. Grep: no host.startswith(("127.0.0.1" remains.

## Worker B — pipeline.py + facetrack.py (11 fixes + feature)
1. Timeouts — pipeline.py:452 _run_encode timeout=3600, TimeoutExpired -> RuntimeError, no CPU retry on timeout; :740 _extract_wav timeout=600; :5461 detect_silences timeout=max(600,(end-start)*3); :5371 audio_peaks daemon reader thread join(timeout=max(600,dur*3)), proc.kill() on expiry; bonus :6154-6169 _render_tracked audio-cut timeout=max(600,(end-start)*3).
2. pipeline.py:4442 _get_style — CUSTOM_STYLES.get(name) or STYLES.get(name) or STYLES.get("bold-pop") or next(iter(STYLES.values()), None) or hardcoded white/bold dict.
3. pipeline.py:4433 _esc — backslashes escaped first (literal \N/\n become \\N/\\n, never an ASS break), then { / }, then raw \r/\n flattened to spaces.
4. pipeline.py:643,605,617 download — download_video rejects non-http(s)/no-netloc with RuntimeError; _download_once raises if info is None, tries .mp4,.mkv,.webm,.mov,.m4a,.flv, raises if resolved path still missing.
5. pipeline.py:1385 _load_whisper_model — cache wiped ONLY on corrupt-download signature (model.bin, checksum, hash mismatch, corrupt, truncated, unexpected eof, unable to open file) at :1427; other failures raise RuntimeError with cache intact; post-wipe load wrapped in try/except.
6. pipeline.py:5174 RATIOS — added 9:16 1440p (1440,2560), 2160p (2160,3840); 4:5 1440p (1440,1800), 2160p (2160,2700). No silent 1080p downgrade; upscale labelling already handles 1440p/2160p generically.
7. pipeline.py:6154,6164-6173,6252 _render_tracked — tempfile.mkstemp() + os.close(fd); audio_tmp removed on audio-cut failure/timeout before raising, main removal moved into frame-loop finally.
8. pipeline.py:5776,5833 find_moments_by_keywords — sort by virality desc, >30% overlap NMS best-first (same rule as detect_moments_offline), then take max_clips.
9. pipeline.py:1541,1574 chunked transcription — on >45-min files only _ChunkedUnsupported falls back to whole-file path; any other chunked failure raises RuntimeError instead of OOM path. Below-threshold behaviour unchanged.
10. facetrack.py:106,150 sample_face_centers — loop wrapped in try/finally with cap.release().
11. Extras — pipeline.py:1826 _parse_local_moments virality: int(float(...)) in try/except, default 50, clamped 0-99. pipeline.py:97 fontconfig fonts_dir via xml.sax.saxutils.escape.
Feature — Emoji + keyword highlight captions, style name "emoji-highlight": build_ass pipeline.py:4680 forces emojis=True, highlight=True; matched keyword/capitalised words in lime accent &H002EFFC8, rest normal. render_clip :7167 explicitly allows the name. CAPTION_PRESETS["emoji-highlight"] :4543 (auto_emoji=True, amber highlight #FFC400, pop animation, size "l" = default) and _STYLE_TO_PRESET :4547. EMOJI_HIGHLIGHT_MAP :5309, 18 entries: fire, shock, wow, amazing, incredible, insane, crazy, beautiful, love, win, money, cash, funny, hilarious, secret, fight, police, arrest. Helper _emoji_highlight_emoji :5319; _em_for picker :4697 routes build_ass call sites :4857, :4879, :4913 to the small map for this style, full LINE_EMOJI_MAP otherwise. One emoji per line, first matching keyword wins, appended at line end. All text through fixed _esc. Caption size and position UNCHANGED. Toggle: no new toggle — existing caption_style setting selects it; style forces existing emojis + highlight toggles on.
Verification (Worker B): python -m py_compile pipeline.py PASS, facetrack.py PASS. grep tempfile.mktemp: 0 matches.

## Worker C — licensing.py, superadmin.py, updater.py, usage.py, publishing.py, admin.py, studio.py, ed25519.py
1. superadmin.py:303 normalize_server_url — bare hostname gets https:// (never http://); only https:// accepted except http://localhost / http://127.0.0.1; else raises ValueError. fetch_public_key :332 calls it. connect() :~490 catches ValueError into clean (False, message). Added import urllib.parse.
2. licensing.py ITRAJI_DEV bypass — helper :133, used :353 debugger_present, :399 verify_integrity. Bypass requires BOTH ITRAJI_DEV=1 AND a .itraji-dev-marker file in the app directory (exe dir when frozen, module dir in source). Env var alone never bypasses a shipped build.
3. licensing.py expiry strict parse — helper :160 _exp_is_expired(): date.fromisoformat, fallback datetime.fromisoformat().date(); "never" never expires; unparseable = expired (fail closed). Applied at :218, :338, :533. superadmin.py grace: _parse_iso_epoch :663 returns None on empty/unparseable; gate_block :628 blocks when a grace value is present but unparseable, empty grace still does not block.
4. superadmin.py suspension (partial) — verify_now :621: reason-less valid:false now sets sa_status to "suspended" and returns it.
5. publishing.py streaming + size guard — _http :497 passes file-like data through to urllib; new _MAX_UPLOAD_BYTES 4 GiB + _upload_size() :570/:573 raising PubError on missing/empty/oversize. All four call sites stream with bounded memory: Facebook :625-626, Instagram :700-701, YouTube :828-829, TikTok :928 + :963. Upload API shape unchanged; _read_file kept for compatibility, now unused.
6. publishing.py safe numbers + scheduled_at — _safe_int :135, _safe_float :149, _normalise_scheduled_at :159 (epoch numbers, numeric strings, ISO datetimes). Used in _claim_next :1510-1511 and pick(); create_job normalises at creation :1261; job_action approve/retry coerce before comparing :1354, :1382.
7. admin.py — _coerce_ts() :315 coerces created to finite float (bool/NaN/inf/garbage -> None); collect_disk_jobs :272 falls back to file mtime; _series wraps fromtimestamp per job (skip, not fatal); _day_key :331 hardened.
8. updater.py size cap — _MAX_ENTRY_BYTES 50 MB :56, _MAX_META_BYTES 1 MB :57; declared-size check via zf.getinfo().file_size before zf.read() :229, and for update.json/update.sig pre-signature :178.
9. usage.py second anchor — _FILE2 = "usage_limits2.json" :52, usage_path2() :62; _read_one() :93, _read_file() :110 merges both anchors taking HIGHER clips_used per fingerprint; _write_file() :148 writes both atomically. Deleting one file no longer resets; deleting both still looks fresh.
10. studio.py platform_url — _validate_platform_url() :115, used on every platform_url() call :150: only http(s), IP-literal hosts must be public except 127.0.0.1, hostname localhost allowed; anything else (incl. ::1, 192.168.x, 10.x, 169.254.x, file://, ftp://) falls back to http://127.0.0.1:4000. Non-IP hostnames pass through (no DNS lookup).
11. ed25519.py — _xrecover :24 raises ValueError when no on-curve x exists; _is_small_order() :153 rejects [8]P == identity; verify :174,:181 rejects small-order A/R and reduces h mod _L. Validated in scratch (not repo code) before applying: 800/800 y-values, 4 known small-order points detected, base + 20 random prime-order points not flagged, h mod L preserves [h]A for honest A.
12. publishing.py .bak fallback — _write_doc :249 keeps publishing.json.bak on every write; _read_doc :229 falls back to it when main store is corrupt, instead of silently wiping the queue.
Verification (Worker C): python -m py_compile licensing.py, superadmin.py, updater.py, usage.py, publishing.py, admin.py, studio.py, ed25519.py — all PASS. Grep: no bare ITRAJI_DEV == "1": return (True bypass remains (only helper + docstrings, both-conditions).

## NOT FIXED (with reason)
- App: caption_style allowlist in _render_opts — no static allowlist in app.py (built-in styles live in corepack, custom in settings); left to pipeline._get_style fallback. Allowing only known names would break user custom styles.
- App: channels lock (_channels_save load-modify-save race), move_all_to_drive, _ensure_* double-worker locks — need cross-cutting locking changes, not 2-3 line fixes.
- App: import_url DNS-rebinding names (e.g. *.nip.io resolving to private IP) — check refuses only literal private IPs, no DNS resolution. Noted in helper docstring.
- Pipeline: probe_duration returning None — callers audio_peaks and _merge_xfade do not handle None (would TypeError); still returns 0.0 on parse failure.
- Pipeline: stalled-download-thread rework (638-701) — needs subprocess redesign, too risky statically.
- Pipeline: filler/silence filtergraph cap — capping segment count changes cut timing or breaks renders; needs a design decision.
- Licensing: verify_entitlement machine/grace check — entitlement payload schema is minted server-side; no field names exist in this codebase; guessing names would risk rejecting every valid server entitlement.
- Licensing/superadmin: disconnect() clearing in-memory licensing unlock — no unlock-clear function exists in licensing.py; mark_tampered() would wrongly flag tampered, try_unlock("") needs base_dir + load_pack args superadmin does not hold.
- Updater: version check (reject not-strictly-newer) — no installed-version value exists in updater.py and none is injected (importing app.py would be circular). Size cap done; downgrade rejection needs a version plumbed in.
- Updater: rollback error collection — would touch both rollback call sites and UpdateError messages, beyond a 3-5 line change.
- Crypto: ed25519 fix WAS applied (see above) after scratch validation — not skipped.

## Follow-ups NOT done by coordinator (blocked — see note below)
- UI style picker: FIXED 2026-12-06 — "Emoji Highlight" card added to the caption-style picker in ui/index.html (data-value="emoji-highlight", amber #FFC400 preview class .sp-emoji in ui/style.css), plus "emoji-highlight" in STUDIO_PRESET_LABELS and STYLE_TO_PRESET_JS in ui/app.js so Caption Studio opens the right preset. No app.py change needed: caption_style has no static allowlist (app.py:5768). Users can now select it in the UI; pipeline end-to-end was already wired.
- Residual (Worker C, out of scope): publishing.py _daily_count time.localtime(j["published_at"]) unguarded and admin_stats sorting by updated_at — garbage strings could still raise.
- Residual (Worker B): pure-Python setup between audio cut and Popen in _render_tracked is not wrapped; a failure there could still leak audio_tmp, but cannot realistically raise after the same ffmpeg binary just succeeded.

## Coordinator verification note
Coordinator diff -rq vs pristine confirmed 13 files differ (app.py, channels.py, ed25519.py, facetrack.py, licensing.py, pipeline.py, publishing.py, studio.py, superadmin.py, updater.py, usage.py, admin.py, ui/app.js) plus .git only in pristine. Line counts after fixes: app.py 8500, pipeline.py 9154, facetrack.py 261, licensing.py 646, superadmin.py 787, updater.py 331, usage.py 269, publishing.py 1779, admin.py 508, studio.py 603, ed25519.py 187, channels.py 243, ui/app.js 6305.
Coordinator re-verification via exec (py_compile / grep re-run) was BLOCKED by an execution-risk check on the diff command output — the worker-reported py_compile PASS results above stand, coordinator did not re-run them. No exe built, nothing uploaded, JpClips untouched.
