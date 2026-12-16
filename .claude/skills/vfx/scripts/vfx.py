#!/usr/bin/env python3
"""AIVFX studio CLI: brief -> build -> evidence handoff -> independent review -> verify.

    python3 vfx.py install        <unity-project> [--mode embed|link]
    python3 vfx.py brief-new      <unity-project> <ID>
    python3 vfx.py brief-validate <unity-project> <ID>
    python3 vfx.py build          <unity-project> [--ids A,B]
    python3 vfx.py handoff        <unity-project> <ID>
    python3 vfx.py review-submit  <unity-project> <report.json> --reviewer <name>
    python3 vfx.py verify         <unity-project> <ID>

<ID> is the recipe "name" (e.g. IceShatter). Files in the Unity project:
    Assets/AIVFX/Recipes/NN_<ID>.json      recipe (author writes)
    Assets/AIVFX/Briefs/<ID>.brief.json    brief  (author writes before the recipe)
    AIVFX_Filmstrips/<ID>.png              7-frame strip (build)
    AIVFX_Clips/<ID>/f_0000.png ...        30 fps frames (build)
    AIVFX_Work/handoff/<evidence>/         what the reviewer may read, nothing else
    AIVFX_Work/reviews/<ID>/<evidence>.json  accepted review reports

Needs Python 3.9+, numpy, pillow. Observations only: exit code 0 = OK/VERIFIED,
1 = problem found, 2 = could not assess (missing input).
"""
import argparse, datetime, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
STUDIO = os.path.abspath(os.path.join(SKILL, "..", "..", ".."))
PACKAGE = os.path.join(STUDIO, "packages", "com.aivfx")
RUBRIC = json.load(open(os.path.join(SKILL, "references", "rubric.json"), encoding="utf-8"))
CRITERIA = list(RUBRIC["criteria"].keys())
BG = (0.07, 0.08, 0.12)       # AIVFXBuilder.ConfigureCamera background
STRIP_TIMES = [0.05, 0.15, 0.3, 0.5, 0.8, 1.2, 1.8]
CATEGORIES = ["hit", "explosion", "projectile", "charge", "heal", "buff", "shield", "aura",
              "pickup", "reward", "ui", "ambient", "environment", "trail", "other"]
ROLES = ["flash", "core", "body", "shockwave", "sparks", "debris", "smoke", "embers",
         "glow", "trail", "accent", "decal", "other"]


def die(msg, code=2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def proj_paths(project, vid=None):
    p = os.path.abspath(os.path.expanduser(project))
    if not os.path.isdir(os.path.join(p, "Assets")):
        die(f"NOT ASSESSED: {p} is not a Unity project (no Assets/).")
    d = {
        "root": p,
        "recipes": os.path.join(p, "Assets", "AIVFX", "Recipes"),
        "briefs": os.path.join(p, "Assets", "AIVFX", "Briefs"),
        "textures": os.path.join(p, "Assets", "AIVFX", "Textures"),
        "strips": os.path.join(p, "AIVFX_Filmstrips"),
        "clips": os.path.join(p, "AIVFX_Clips"),
        "work": os.path.join(p, "AIVFX_Work"),
    }
    if vid:
        d["brief"] = os.path.join(d["briefs"], f"{vid}.brief.json")
        d["strip"] = os.path.join(d["strips"], f"{vid}.png")
        d["clip"] = os.path.join(d["clips"], vid)
        d["recipe"] = find_recipe(d["recipes"], vid)
        d["reviews"] = os.path.join(d["work"], "reviews", vid)
    return d


def find_recipe(recipe_dir, vid):
    for f in sorted(glob.glob(os.path.join(recipe_dir, "*.json"))):
        try:
            if json.load(open(f, encoding="utf-8")).get("name") == vid:
                return f
        except Exception:
            continue
    return None


def sha_files(paths):
    h = hashlib.sha256()
    for p in paths:
        h.update(os.path.basename(p).encode())
        with open(p, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()


def evidence_id(d):
    """Ties a review to exactly this recipe + these captures. Changes on any rebuild or edit."""
    frames = sorted(glob.glob(os.path.join(d["clip"], "f_*.png")))
    missing = [n for n, p in (("recipe", d["recipe"]), ("filmstrip", d["strip"])) if not p or not os.path.exists(p)]
    if not frames:
        missing.append("clip frames")
    if missing:
        return None, missing
    return sha_files([d["recipe"], d["strip"]] + frames)[:12], []


# ------------------------------------------------------------------ install

def cmd_install(a):
    d = proj_paths(a.project)
    manifest = os.path.join(d["root"], "Packages", "manifest.json")
    if not os.path.exists(manifest):
        die(f"NOT ASSESSED: {manifest} missing.")
    m = json.load(open(manifest, encoding="utf-8"))
    deps = m.setdefault("dependencies", {})
    if a.mode == "embed":
        dst = os.path.join(d["root"], "Packages", "com.aivfx")
        if os.path.exists(dst):
            die(f"{dst} already exists; remove it first to re-embed (it may hold local changes).", 1)
        shutil.copytree(PACKAGE, dst)
        deps.pop("com.aivfx", None)   # embedded packages need no manifest entry
        where = dst
    else:
        rel = os.path.relpath(PACKAGE, os.path.join(d["root"], "Packages"))
        deps["com.aivfx"] = "file:" + rel
        where = deps["com.aivfx"]
    deps.setdefault("com.unity.nuget.newtonsoft-json", "3.2.1")
    json.dump(m, open(manifest, "w", encoding="utf-8"), indent=2)
    for k in ("recipes", "briefs", "textures"):
        os.makedirs(d[k], exist_ok=True)
    print(f"[vfx] com.aivfx installed ({a.mode}): {where}")
    print("[vfx] URP 17+ (Unity 6) required. Built-in RP and HDRP are not supported yet.")
    print("[vfx] Add to the game's .gitignore: AIVFX_Clips/  AIVFX_Work/handoff/")


# ------------------------------------------------------------------ brief

def cmd_brief_new(a):
    d = proj_paths(a.project, a.id)
    if os.path.exists(d["brief"]):
        die(f"{d['brief']} exists.", 1)
    t = json.load(open(os.path.join(SKILL, "references", "brief-template.json"), encoding="utf-8"))
    t["id"] = a.id
    os.makedirs(d["briefs"], exist_ok=True)
    json.dump(t, open(d["brief"], "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(d["brief"])


def validate_brief(d, vid):
    errs, warns = [], []
    if not os.path.exists(d["brief"]):
        return None, [f"brief missing: {d['brief']}"], []
    try:
        b = json.load(open(d["brief"], encoding="utf-8"))
    except Exception as e:
        return None, [f"brief is not valid JSON: {e}"], []
    req = ["id", "category", "element", "loop", "duration", "one_liner", "keyframes", "palette",
           "beats", "layers", "budget", "acceptance", "avoid", "replaces_existing"]
    for k in req:
        if k not in b:
            errs.append(f"missing field: {k}")
    if errs:
        return b, errs, warns
    if b["id"] != vid:
        errs.append(f"id '{b['id']}' does not match '{vid}'")
    if b["category"] not in CATEGORIES:
        errs.append(f"category must be one of {CATEGORIES}")
    dur = b["duration"]
    if not isinstance(dur, (int, float)) or dur <= 0:
        errs.append("duration must be > 0 seconds")
        dur = 0
    kf = b["keyframes"]
    if not isinstance(kf, list) or len(kf) < 3:
        errs.append("keyframes: at least 3 ({t, describe})")
    else:
        ts = [k.get("t") for k in kf]
        if any(not isinstance(t, (int, float)) for t in ts) or ts != sorted(ts):
            errs.append("keyframes: t must be numbers in increasing order")
        if any(not str(k.get("describe", "")).strip() for k in kf):
            errs.append("keyframes: every keyframe needs 'describe'")
    for role, col in (b["palette"] or {}).items():
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(col)):
            errs.append(f"palette.{role}: '{col}' is not #RRGGBB")
    for need in ("core", "body"):
        if need not in (b["palette"] or {}):
            errs.append(f"palette.{need} missing (value layering needs core and body)")
    beats = b["beats"] or {}
    for k in ("impact", "body", "dissipation"):
        if k not in beats:
            errs.append(f"beats.{k} missing")
    if not b["loop"] and dur and isinstance(beats.get("dissipation"), list) and beats["dissipation"][-1] > dur + 1e-6:
        errs.append("beats.dissipation ends after duration")
    layers = b["layers"]
    if not isinstance(layers, list) or not layers:
        errs.append("layers: plan at least one layer")
    else:
        known = {os.path.splitext(os.path.basename(p))[0] for p in
                 glob.glob(os.path.join(PACKAGE, "Textures", "*.png")) + glob.glob(os.path.join(d["textures"], "*.png"))}
        planned = set(b.get("new_textures", []) or [])
        for i, L in enumerate(layers):
            if L.get("role") not in ROLES:
                errs.append(f"layers[{i}].role must be one of {ROLES}")
            if L.get("blend") not in ("additive", "alpha"):
                errs.append(f"layers[{i}].blend must be additive or alpha")
            t = L.get("texture")
            if t not in known and t not in planned:
                errs.append(f"layers[{i}].texture '{t}' does not exist; add it to new_textures if it will be generated")
        if len(layers) > 7:
            warns.append(f"{len(layers)} layers: mobile effects rarely need more than 6")
    mp = (b["budget"] or {}).get("maxParticles")
    if not isinstance(mp, int) or mp <= 0:
        errs.append("budget.maxParticles must be a positive integer")
    elif mp > 150:
        warns.append("budget.maxParticles > 150 (studio mobile limit); needs the user's OK")
    if not b["acceptance"]:
        errs.append("acceptance: at least one checkable criterion")
    if b["replaces_existing"]:
        warns.append("replaces_existing: true -> design_values, ask the user before building it into the game")
    if b.get("new_textures"):
        warns.append(f"new_textures {b['new_textures']}: math shapes -> Tools/gen_textures.py; painted shapes -> gen_image.py (external_calls, ask first)")
    return b, errs, warns


def cmd_brief_validate(a):
    d = proj_paths(a.project, a.id)
    b, errs, warns = validate_brief(d, a.id)
    for w in warns:
        print("WARN ", w)
    for e in errs:
        print("ERROR", e)
    if b is None:
        sys.exit(2)
    print("BRIEF OK" if not errs else f"BRIEF INVALID ({len(errs)} errors)")
    sys.exit(0 if not errs else 1)


# ------------------------------------------------------------------ build

def unity_binary(root):
    if os.environ.get("UNITY_PATH"):
        return os.environ["UNITY_PATH"]
    pv = os.path.join(root, "ProjectSettings", "ProjectVersion.txt")
    ver = re.search(r"m_EditorVersion:\s*(\S+)", open(pv).read()).group(1)
    for cand in (f"/Applications/Unity/Hub/Editor/{ver}/Unity.app/Contents/MacOS/Unity",
                 f"C:/Program Files/Unity/Hub/Editor/{ver}/Editor/Unity.exe"):
        if os.path.exists(cand):
            return cand
    die(f"NOT ASSESSED: Unity {ver} not found; set UNITY_PATH.")


def editor_open(root):
    if not os.path.exists(os.path.join(root, "Temp", "UnityLockfile")):
        return False
    try:
        out = subprocess.run(["pgrep", "-fl", "Unity"], capture_output=True, text=True).stdout.lower()
        return root.lower() in out
    except Exception:
        return True   # cannot tell: treat as open, the clone path is always safe


def _run_unity(cmd, log, grace=60, timeout=1800):
    """Run Unity; if the log says batchmode quit but the process lingers past `grace`, terminate it."""
    import time
    if os.path.exists(log):
        os.remove(log)
    p = subprocess.Popen(cmd)
    t0, quit_seen = time.time(), None
    while p.poll() is None:
        time.sleep(2)
        if quit_seen is None and os.path.exists(log):
            with open(log, errors="replace") as fh:
                if "Batchmode quit successfully invoked" in fh.read():
                    quit_seen = time.time()
        if (quit_seen and time.time() - quit_seen > grace) or time.time() - t0 > timeout:
            p.terminate()
            try:
                p.wait(15)
            except subprocess.TimeoutExpired:
                p.kill()
            return p.returncode, bool(quit_seen)
    return p.returncode, False


def cmd_build(a):
    d = proj_paths(a.project)
    unity = unity_binary(d["root"])
    run_root, tmp = d["root"], None
    if editor_open(d["root"]):
        tmp = tempfile.mkdtemp(prefix="aivfx-build-")
        run_root = os.path.join(tmp, "p")
        os.makedirs(run_root)
        print(f"[vfx] Editor has the project open; building an APFS clone in {run_root}")
        for sub in ("Assets", "Packages", "ProjectSettings", "Library"):
            src = os.path.join(d["root"], sub)
            if os.path.exists(src):
                subprocess.run(["cp", "-cR", src, run_root + "/"], check=True)
        lock = os.path.join(run_root, "Temp", "UnityLockfile")
        if os.path.exists(lock):
            os.remove(lock)
    os.makedirs(d["work"], exist_ok=True)
    log = os.path.join(d["work"], "unity-build.log")
    cmd = [unity, "-batchmode", "-projectPath", run_root, "-executeMethod",
           "AIVFX.EditorTools.AIVFXRecorder.RecordBatch", "-aivfxBuild", "-quit", "-logFile", log]
    if a.ids:
        cmd[6:6] = ["-aivfxClips", a.ids]
    started = datetime.datetime.now().timestamp()
    rc, hung = _run_unity(cmd, log)
    if hung:
        print("[vfx] Unity finished the work but hung while shutting down (seen with editor plugins that keep "
              "network threads alive); it was terminated 60 s after 'Batchmode quit'. Captures are complete.")
    if tmp:
        for sub in ("AIVFX_Filmstrips", "AIVFX_Clips"):
            src = os.path.join(run_root, sub)
            if os.path.isdir(src):
                dst = os.path.join(d["root"], sub)
                for name in os.listdir(src):
                    s, t = os.path.join(src, name), os.path.join(dst, name)
                    os.makedirs(dst, exist_ok=True)
                    if os.path.isdir(t):
                        shutil.rmtree(t)
                    (shutil.copytree if os.path.isdir(s) else shutil.copy2)(s, t)
        shutil.rmtree(tmp, ignore_errors=True)
        print("[vfx] Captures copied back. Prefabs were built in the clone only: "
              "run AIVFX > Build All in the open Editor to refresh Generated/ prefabs.")
    errors = [l.strip() for l in open(log, errors="replace") if "[AIVFX]" in l and ("failed" in l or "Error" in l)]
    fresh = [p for p in glob.glob(os.path.join(d["strips"], "*.png")) if os.path.getmtime(p) >= started - 1]
    for e in errors:
        print("ERROR", e)
    print(f"[vfx] Unity exit {rc}{' (terminated after hang)' if hung else ''}; {len(fresh)} filmstrip(s) written this run; log: {log}")
    if (rc != 0 and not hung) or errors:
        sys.exit(1)
    if not fresh:
        die("NOT ASSESSED: build reported success but wrote no filmstrip.")


# ------------------------------------------------------------------ handoff

def _img_stats(path):
    import numpy as np
    from PIL import Image
    im = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255.0
    dev = np.abs(im - np.array(BG, np.float32)).max(axis=2)
    lum = im.max(axis=2)
    content = dev > 0.06
    border = np.concatenate([content[0], content[-1], content[:, 0], content[:, -1]])
    return {"content": float(content.mean()), "white": float((lum > 0.97).mean()),
            "edge": float(border.mean()), "max_dev": float(dev.max())}


def _labelled_sheet(paths, labels, out, cols, cell_w):
    from PIL import Image, ImageDraw
    ims = [Image.open(p).convert("RGB") for p in paths]
    w, h = ims[0].size
    cw, ch = cell_w, int(cell_w * h / w)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cw, rows * (ch + 18)), (0, 0, 0))
    dr = ImageDraw.Draw(sheet)
    for i, (im, lab) in enumerate(zip(ims, labels)):
        x, y = (i % cols) * cw, (i // cols) * (ch + 18)
        sheet.paste(im.resize((cw, ch)), (x, y + 18))
        dr.text((x + 4, y + 3), lab, fill=(230, 230, 230))
    sheet.save(out)


def cmd_handoff(a):
    d = proj_paths(a.project, a.id)
    ev, missing = evidence_id(d)
    if not ev:
        die(f"NOT ASSESSED: cannot build a handoff, missing {', '.join(missing)}. Run build first.")
    recipe = json.load(open(d["recipe"], encoding="utf-8"))
    brief = json.load(open(d["brief"], encoding="utf-8")) if os.path.exists(d["brief"]) else {}
    out = os.path.join(d["work"], "handoff", ev)
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    frames = sorted(glob.glob(os.path.join(d["clip"], "f_*.png")))
    fps = 30
    # strip: the 7 fixed times, labelled
    from PIL import Image
    strip = Image.open(d["strip"]).convert("RGB")
    cell = strip.size[1]
    tiles = []
    for i, t in enumerate(STRIP_TIMES):
        p = os.path.join(out, f"_s{i}.png")
        strip.crop((i * cell, 0, (i + 1) * cell, cell)).save(p)
        tiles.append(p)
    _labelled_sheet(tiles, [f"t={t:.2f}s" for t in STRIP_TIMES], os.path.join(out, "strip.png"), 7, 256)
    for p in tiles:
        os.remove(p)
    # timeline sheet: every 3rd frame (10 per second)
    pick = frames[::3]
    _labelled_sheet(pick, [f"f{int(os.path.basename(p)[2:6])} t={int(os.path.basename(p)[2:6]) / fps:.2f}s" for p in pick],
                    os.path.join(out, "timeline.png"), 6, 320)
    # automated observations (hints, not verdicts)
    stats = [(_img_stats(p), p) for p in frames]
    peak = max(stats, key=lambda s: s[0]["content"])
    flags = []
    visible = [s for s, _ in stats if s["max_dev"] > 0.08]
    if not visible:
        flags.append("ALL_FRAMES_EMPTY: every captured frame is background only (black/empty capture)")
    if peak[0]["white"] > 0.04:
        flags.append(f"WHITE_BLOWOUT: {peak[0]['white']:.1%} of the peak frame is near-white ({os.path.basename(peak[1])})")
    edge = [os.path.basename(p) for s, p in stats if s["edge"] > 0.02]
    if edge:
        flags.append(f"TOUCHES_FRAME_EDGE in {len(edge)} frame(s), first {edge[0]}")
    if not recipe.get("loop") and stats and stats[-1][0]["content"] > 0.01:
        flags.append("NOT_DISSIPATED: last captured frame still has visible content")
    # Frame 0 is t=0 (nothing spawned yet) for every effect; judge the first half second instead.
    head = [s["content"] for s, _ in stats[: fps // 2 + 1]]
    if recipe.get("loop") and head and max(head) < 0.2 * peak[0]["content"]:
        flags.append("LOOP_EMPTY_START: the first 0.5 s stays nearly empty")
    budget = sum(int(L.get("maxParticles", 50)) for L in recipe.get("layers", []))
    limit = (brief.get("budget") or {}).get("maxParticles", 150)
    if budget > limit:
        flags.append(f"OVER_BUDGET: maxParticles total {budget} > {limit}")
    manifest = {
        "id": a.id, "evidence_id": ev,
        "category": brief.get("category", "unknown"), "element": brief.get("element", "unknown"),
        "loop": bool(recipe.get("loop")), "duration": recipe.get("duration"),
        "description": recipe.get("description", ""),
        "layers": len(recipe.get("layers", [])), "maxParticles_total": budget, "budget": limit,
        "capture": {"fps": fps, "frames": len(frames), "strip_times": STRIP_TIMES,
                    "camera": "perspective, 40 deg FOV, at (0,1.6,-7.5) looking at (0,1,0); character height 1.8"},
        "assessable": bool(visible),
        "flags": flags,
    }
    json.dump(manifest, open(os.path.join(out, "manifest.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    report = os.path.join(out, "report.json")
    rub = json.dumps(RUBRIC, indent=2, ensure_ascii=False)
    md = f"""# VFX review: {a.id} (evidence {ev})

You are an independent VFX reviewer. Judge only what the images show.

## You may read only these files
- `{os.path.join(out, 'strip.png')}` — 7 key moments, labelled with time
- `{os.path.join(out, 'timeline.png')}` — every 3rd frame at 30 fps (10 per second), labelled
- `{os.path.join(out, 'manifest.json')}` — id, category, element, loop, duration, budget, automated flags
- individual frames if you need detail: `{d['clip']}/f_NNNN.png`

Do **not** read the recipe, the brief, source code, other effects or earlier reviews.
The manifest description is context, not evidence. Flags are hints: confirm them
in the images before they affect a score. If an image is missing, unreadable, or
every frame is empty/black, return verdict `NOT_ASSESSED` with the reason and no scores.

## Rubric
```json
{rub}
```

## Output
Write exactly one JSON object to `{report}`:
```json
{{"id": "{a.id}", "evidence_id": "{ev}", "reviewer": "<your agent name>",
  "scores": {{{", ".join(f'"{c}": 0' for c in CRITERIA)}}},
  "worst": "<lowest-scoring criterion>",
  "fix": "<ONE concrete change, in effect terms, naming the frames/times it fixes>",
  "verdict": "ship | iterate | NOT_ASSESSED",
  "not_assessed_reason": "",
  "observed_frames": ["t=0.30s", "f0009"],
  "files_read": ["<every path you opened>"]}}
```
`iterate` if any score is 0 or 1, `ship` if all are 2 or 3. Then reply with the verdict and the fix in one line.
"""
    open(os.path.join(out, "REVIEW.md"), "w", encoding="utf-8").write(md)
    print(f"[vfx] evidence {ev}")
    print(f"[vfx] reviewer brief: {os.path.join(out, 'REVIEW.md')}")
    print(f"[vfx] report file:    {report}")
    for f in flags:
        print("FLAG ", f)
    if not visible:
        sys.exit(2)


# ------------------------------------------------------------------ review-submit

def cmd_review_submit(a):
    r = json.load(open(a.report, encoding="utf-8"))
    vid = r.get("id")
    if not vid:
        die("report has no id.", 1)
    d = proj_paths(a.project, vid)
    errs = []
    reviewer = (a.reviewer or "").strip().lower()
    if reviewer in ("", "author", "self", "me", "claude"):
        errs.append("reviewer must name the independent reviewer agent, not the author")
    hand = os.path.join(d["work"], "handoff", str(r.get("evidence_id")))
    if not os.path.isdir(hand):
        errs.append(f"evidence_id {r.get('evidence_id')} has no handoff folder")
    cur, _ = evidence_id(d)
    if cur != r.get("evidence_id"):
        errs.append(f"stale: current evidence is {cur}, report reviewed {r.get('evidence_id')}; rebuild changed it")
    v = r.get("verdict")
    if v == "NOT_ASSESSED":
        if not str(r.get("not_assessed_reason", "")).strip():
            errs.append("NOT_ASSESSED needs not_assessed_reason")
    else:
        sc = r.get("scores") or {}
        bad = [c for c in CRITERIA if not isinstance(sc.get(c), int) or not 0 <= sc[c] <= 3]
        if bad:
            errs.append(f"scores must be integers 0-3 for {bad}")
        else:
            expect = "iterate" if min(sc[c] for c in CRITERIA) < 2 else "ship"
            if v != expect:
                errs.append(f"verdict '{v}' inconsistent with scores (expected '{expect}')")
            if r.get("worst") not in CRITERIA:
                errs.append("worst must be a rubric criterion")
            if v == "iterate" and not str(r.get("fix", "")).strip():
                errs.append("iterate needs one concrete fix")
    allowed = (os.path.realpath(hand), os.path.realpath(d["clip"]))
    outside = [p for p in r.get("files_read", []) if not os.path.realpath(p).startswith(allowed)]
    if outside:
        errs.append(f"reviewer read files outside the evidence: {outside}")
    if not r.get("files_read"):
        errs.append("files_read is empty: a review that opened nothing cannot be accepted")
    for e in errs:
        print("ERROR", e)
    if errs:
        sys.exit(1)
    r["reviewer"] = a.reviewer
    r["submitted"] = datetime.datetime.now().isoformat(timespec="seconds")
    os.makedirs(d["reviews"], exist_ok=True)
    json.dump(r, open(os.path.join(d["reviews"], f"{r['evidence_id']}.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    with open(os.path.join(d["reviews"], "log.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({k: r.get(k) for k in ("submitted", "evidence_id", "reviewer", "verdict", "worst", "fix", "scores")}, ensure_ascii=False) + "\n")
    print(f"[vfx] review accepted: {v} (evidence {r['evidence_id']})")
    if v == "iterate":
        print(f"[vfx] next round fixes ONE thing: {r.get('worst')} -> {r.get('fix')}")


# ------------------------------------------------------------------ verify

def cmd_verify(a):
    d = proj_paths(a.project, a.id)
    out = {"id": a.id, "verified": False, "reasons": []}
    b, berrs, _ = validate_brief(d, a.id)
    if b is None or berrs:
        out["reasons"].append("brief missing or invalid")
    ev, missing = evidence_id(d)
    if not ev:
        out["reasons"].append(f"NOT ASSESSED: missing {', '.join(missing)}")
    else:
        rp = os.path.join(d["reviews"], f"{ev}.json")
        if not os.path.exists(rp):
            out["reasons"].append(f"NOT ASSESSED: no accepted independent review for current evidence {ev}")
        else:
            r = json.load(open(rp, encoding="utf-8"))
            out["review"] = {k: r.get(k) for k in ("reviewer", "verdict", "worst", "scores")}
            if r.get("verdict") != "ship":
                out["reasons"].append(f"review verdict is {r.get('verdict')}")
        recipe = json.load(open(d["recipe"], encoding="utf-8"))
        total = sum(int(L.get("maxParticles", 50)) for L in recipe.get("layers", []))
        limit = ((b or {}).get("budget") or {}).get("maxParticles", 150)
        if total > limit:
            out["reasons"].append(f"particle budget {total} > {limit}")
    out["verified"] = not out["reasons"]
    out["evidence_id"] = ev
    print(json.dumps(out, indent=2, ensure_ascii=False))
    sys.exit(0 if out["verified"] else (2 if any(r.startswith("NOT ASSESSED") for r in out["reasons"]) else 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("install"); s.add_argument("project"); s.add_argument("--mode", choices=["embed", "link"], default="embed"); s.set_defaults(f=cmd_install)
    s = sp.add_parser("brief-new"); s.add_argument("project"); s.add_argument("id"); s.set_defaults(f=cmd_brief_new)
    s = sp.add_parser("brief-validate"); s.add_argument("project"); s.add_argument("id"); s.set_defaults(f=cmd_brief_validate)
    s = sp.add_parser("build"); s.add_argument("project"); s.add_argument("--ids"); s.set_defaults(f=cmd_build)
    s = sp.add_parser("handoff"); s.add_argument("project"); s.add_argument("id"); s.set_defaults(f=cmd_handoff)
    s = sp.add_parser("review-submit"); s.add_argument("project"); s.add_argument("report"); s.add_argument("--reviewer", required=True); s.set_defaults(f=cmd_review_submit)
    s = sp.add_parser("verify"); s.add_argument("project"); s.add_argument("id"); s.set_defaults(f=cmd_verify)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
