#!/usr/bin/env python3
"""Generate a painted VFX texture with an image API (optional; Claude cannot draw images).

Category `external_calls` (paid API): the agent asks the user before every real call.

Setup once (the key never goes in a repo or a chat):
    python3 gen_image.py --setup
      -> creates ~/.config/aivfx/.env (chmod 600). Open it yourself and fill one of:
         OPENAI_API_KEY=...      (provider openai, default model gpt-image-1)
         GEMINI_API_KEY=...      (provider gemini, default model gemini-2.5-flash-image)
      Environment variables with the same names win over the file.
      Optional: OPENAI_BASE_URL for an OpenAI-compatible endpoint, AIVFX_IMAGE_MODEL.

Generate:
    python3 gen_image.py --project <unity> --name T_Bolt --prompt "jagged lightning bolt" [--provider openai|gemini] --yes
Without a key (or --provider manual): prints the full prompt to use in any image tool, then
    python3 gen_image.py --project <unity> --name T_Bolt --from-file ~/Downloads/bolt.png
Dry run (no network, no key needed): add --dry-run.

Post-processing: element on pure black -> alpha from brightness, square resize, soft edge so
clamped particles never show a border. --mono makes RGB white so the particle colour tints it.
Writes Assets/AIVFX/Textures/<name>.png, keeps the original in AIVFX_Work/textures/generated/,
and appends a receipt (prompt, provider, model, hashes) to Assets/AIVFX/Textures/texture_prompts.json.
"""
import argparse, base64, datetime, hashlib, io, json, os, stat, sys, urllib.error, urllib.request

KEY_FILE = os.path.expanduser("~/.config/aivfx/.env")
DEFAULT_MODEL = {"openai": "gpt-image-1", "gemini": "gemini-2.5-flash-image"}
KEY_NAME = {"openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}
STYLE = ("Single isolated game VFX texture element, centred, filling about 80% of the frame, "
         "glowing, high contrast, on a pure black background (#000000). No text, no border, "
         "no frame, no ground, no shadow, no scene, no character.")


def setup():
    os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
    if not os.path.exists(KEY_FILE):
        with open(KEY_FILE, "w") as fh:
            fh.write("# AIVFX image API keys. Fill one line, keep this file private.\n"
                     "OPENAI_API_KEY=\nGEMINI_API_KEY=\n# OPENAI_BASE_URL=https://api.openai.com/v1\n# AIVFX_IMAGE_MODEL=\n")
    os.chmod(KEY_FILE, stat.S_IRUSR | stat.S_IWUSR)
    print(f"Key file: {KEY_FILE} (permissions 600). Open it in your editor and paste your key.")


def load_env():
    vals = {}
    if os.path.exists(KEY_FILE):
        if os.stat(KEY_FILE).st_mode & 0o077:
            print(f"WARN {KEY_FILE} is readable by other users; run: chmod 600 {KEY_FILE}", file=sys.stderr)
        for line in open(KEY_FILE, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if v.strip():
                    vals[k.strip()] = v.strip()
    for k in ("OPENAI_API_KEY", "GEMINI_API_KEY", "OPENAI_BASE_URL", "AIVFX_IMAGE_MODEL"):
        if os.environ.get(k):
            vals[k] = os.environ[k]
    return vals


def pick_provider(arg, env):
    if arg:
        return arg
    for p in ("openai", "gemini"):
        if env.get(KEY_NAME[p]):
            return p
    return "manual"


def http_json(url, body, headers):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:600]
        sys.exit(f"API error {e.code}: {detail}")


def call_openai(prompt, model, env):
    base = env.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    body = {"model": model, "prompt": prompt, "size": "1024x1024", "n": 1}
    if model.startswith("dall-e"):
        body["response_format"] = "b64_json"
    r = http_json(f"{base}/images/generations", body, {"Authorization": f"Bearer {env['OPENAI_API_KEY']}"})
    item = (r.get("data") or [{}])[0]
    if item.get("b64_json"):
        return base64.b64decode(item["b64_json"])
    if item.get("url"):
        with urllib.request.urlopen(item["url"], timeout=120) as resp:
            return resp.read()
    sys.exit(f"No image in response: {json.dumps(r)[:400]}")


def call_gemini(prompt, model, env):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}}
    r = http_json(url, body, {"x-goog-api-key": env["GEMINI_API_KEY"]})  # header, never the URL
    for c in r.get("candidates", []):
        for part in c.get("content", {}).get("parts", []):
            data = (part.get("inlineData") or part.get("inline_data") or {}).get("data")
            if data:
                return base64.b64decode(data)
    sys.exit(f"No image in response: {json.dumps(r)[:400]}")


def process(raw, size, mono, edge):
    import numpy as np
    from PIL import Image
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    w, h = im.size
    s = min(w, h)
    im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)).resize((size, size), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255.0
    rgb, src_a = a[..., :3], a[..., 3]
    lum = rgb.max(axis=2)
    alpha = np.minimum(src_a, lum) if src_a.min() > 0.99 else src_a   # opaque on black -> brightness alpha
    color = np.ones_like(rgb) if mono else np.clip(rgb / np.maximum(lum[..., None], 1e-4), 0, 1)
    if edge > 0:
        y, x = np.mgrid[0:size, 0:size].astype(np.float32)
        d = np.minimum.reduce([x, y, size - 1 - x, size - 1 - y]) / (size * edge)
        alpha *= np.clip(d, 0, 1) ** 1.5
    out = np.dstack([color, alpha])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--setup", action="store_true")
    ap.add_argument("--project"); ap.add_argument("--name"); ap.add_argument("--prompt", default="")
    ap.add_argument("--provider", choices=["openai", "gemini", "manual"])
    ap.add_argument("--model"); ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--mono", action="store_true", help="white RGB, shape in alpha (tint with particle colour)")
    ap.add_argument("--edge", type=float, default=0.08, help="soft border width as a fraction of size (0 = off)")
    ap.add_argument("--from-file", help="process an image made elsewhere instead of calling an API")
    ap.add_argument("--yes", action="store_true", help="confirm the paid API call (the user approved it)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.setup:
        return setup()
    if not a.project or not a.name:
        ap.error("--project and --name are required")
    if not a.name.startswith("T_"):
        ap.error("texture names start with T_ (e.g. T_Bolt)")
    root = os.path.abspath(os.path.expanduser(a.project))
    tex_dir = os.path.join(root, "Assets", "AIVFX", "Textures")
    gen_dir = os.path.join(root, "AIVFX_Work", "textures", "generated")
    env = load_env()
    full_prompt = f"{a.prompt.strip()}. {STYLE}".strip(". ")
    provider, model = "manual", None
    if a.from_file:
        raw = open(os.path.expanduser(a.from_file), "rb").read()
        provider, model = "manual", "external file"
    else:
        provider = pick_provider(a.provider, env)
        model = a.model or env.get("AIVFX_IMAGE_MODEL") or DEFAULT_MODEL.get(provider)
        if provider == "manual":
            print("No image API key configured (or --provider manual). Make the image in any tool with this prompt,\n"
                  f"square, PNG, then run again with --from-file <path>:\n\n{full_prompt}\n\n"
                  f"To enable API generation: python3 {os.path.basename(__file__)} --setup")
            return 2
        if not env.get(KEY_NAME[provider]):
            sys.exit(f"{KEY_NAME[provider]} not set (env or {KEY_FILE}). Run --setup.")
        plan = f"{provider} / {model}: 1 image 1024x1024 -> {a.name} ({a.size}px)\nprompt: {full_prompt}"
        if a.dry_run:
            print("[dry-run] would call", plan)
            return 0
        if not a.yes:
            print("Paid API call (external_calls). Ask the user, then re-run with --yes:\n" + plan)
            return 2
        raw = call_openai(full_prompt, model, env) if provider == "openai" else call_gemini(full_prompt, model, env)
    img = process(raw, a.size, a.mono, a.edge)
    os.makedirs(tex_dir, exist_ok=True); os.makedirs(gen_dir, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    orig = os.path.join(gen_dir, f"{a.name}-{stamp}.png")
    open(orig, "wb").write(raw)
    out = os.path.join(tex_dir, f"{a.name}.png")
    img.save(out)
    rec_path = os.path.join(tex_dir, "texture_prompts.json")
    recs = json.load(open(rec_path, encoding="utf-8")) if os.path.exists(rec_path) else []
    recs.append({"name": a.name, "created": stamp, "provider": provider, "model": model,
                 "prompt": full_prompt if not a.from_file else a.prompt or "(made outside; prompt not recorded)",
                 "params": {"size": a.size, "mono": a.mono, "edge": a.edge},
                 "source": os.path.relpath(orig, root),
                 "source_sha256": hashlib.sha256(raw).hexdigest(),
                 "output_sha256": hashlib.sha256(open(out, "rb").read()).hexdigest()})
    json.dump(recs, open(rec_path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"[gen_image] {out}\n[gen_image] original kept: {orig}\n[gen_image] receipt: {rec_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
