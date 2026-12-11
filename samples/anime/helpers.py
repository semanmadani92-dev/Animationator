"""Split a final render across helper cloud sessions, then gather their frames back.

  python helpers.py prep  SCRIPT MODELS JOB           (here, once) build the scene, save it as one file, upload it as JOB/scene.blend
  python helpers.py split SCRIPT END N                prints N frame ranges with about the same number of frames to render
  python helpers.py part  SCRIPT MODELS A-B JOB       (on a helper) render frames A-B, upload them to the scratch dataset
  python helpers.py gather JOB OUTDIR                 download every part of JOB into OUTDIR (then run the final step to fill holds)
  python helpers.py clean JOB                         delete JOB's parts from the scratch dataset

The scratch dataset is private on Hugging Face; the network proxy adds the token, so HF_TOKEN only needs a dummy value.
Run with ~/blendervenv/bin/python (it has bpy and huggingface_hub; the environment's setup script installs both).
"""
import os, re, subprocess, sys, tarfile, tempfile

REPO = os.environ.get("HELPER_REPO", "Ssrgas/render-scratch")
os.environ.setdefault("HF_TOKEN", "hf_dummy0000000000000000000000000000")
HERE = os.path.dirname(os.path.abspath(__file__))


def shots_of(script):
    """First frames of the camera shots, read from the script's SHOTS list without running it."""
    src = open(script).read()
    m = re.search(r"^SHOTS\s*=\s*\[(.*?)^\]", src, re.S | re.M)
    return sorted({int(x) for x in re.findall(r"\(\s*(\d+)\s*,", m.group(1))}) if m else [0]


def split(script, end, n):
    sys.path.insert(0, HERE)
    keys = key_frames_only(shots_of(script), end)
    per = -(-len(keys) // n)
    out = []
    for i in range(n):
        part = keys[i * per:(i + 1) * per]
        if not part: break
        hi = end if i == n - 1 or (i + 1) * per >= len(keys) else keys[(i + 1) * per] - 1
        lo = 0 if i == 0 else part[0]
        out.append(f"{lo}-{hi}")
    print(" ".join(out))


def key_frames_only(shots, end):
    """Same rule as vslib.key_frames with twos on: every other frame, restarting at each shot."""
    starts = sorted({s for s in shots if 0 <= s <= end} | {0})
    keys = []
    for i, s in enumerate(starts):
        e = starts[i + 1] - 1 if i + 1 < len(starts) else end
        keys += list(range(s, e + 1, 2))
    return keys


def fetch_assets(models):
    """models the fight needs that the public download doesn't have (e.g. scp939.glb) live under assets/ in the scratch dataset"""
    from huggingface_hub import HfApi, hf_hub_download
    import shutil
    for n in HfApi().list_repo_files(REPO, repo_type="dataset"):
        if n.startswith("assets/") and not os.path.exists(os.path.join(models, os.path.basename(n))):
            os.makedirs(models, exist_ok=True)
            shutil.copy(hf_hub_download(REPO, n, repo_type="dataset"), os.path.join(models, os.path.basename(n))); print("fetched", n)


def prep(script, models, job):
    """Build the scene once (models, spacing, baking) and upload it, so helpers skip the ~6 min build."""
    from huggingface_hub import HfApi
    blend = os.path.join(tempfile.gettempdir(), f"{job}_scene.blend")
    env = dict(os.environ, VS_SAVE_BLEND=blend)
    subprocess.run([sys.executable, script, "--", "final", tempfile.mkdtemp(), models], env=env, check=True,
                   stdout=subprocess.DEVNULL)
    HfApi().upload_file(path_or_fileobj=blend, path_in_repo=f"{job}/scene.blend", repo_id=REPO, repo_type="dataset")
    print(f"PREP DONE: {job}/scene.blend ({os.path.getsize(blend) >> 20} MB)")


def part(script, models, rng, job):
    from huggingface_hub import HfApi, hf_hub_download
    out = os.path.expanduser(f"~/helper_{job}_{rng}")
    env = dict(os.environ, VS_TWOS="1")
    log = open(out + ".log", "a")
    if f"{job}/scene.blend" in HfApi().list_repo_files(REPO, repo_type="dataset"):     # built once: just open and render
        blend = hf_hub_download(REPO, f"{job}/scene.blend", repo_type="dataset")
        cmd = [sys.executable, os.path.join(HERE, "render_blend.py"), blend, "final", out, rng]
    else:                                                                              # old way: build the scene here
        fetch_assets(models)
        cmd = [sys.executable, script, "--", "final", out, models, rng]
    subprocess.run(cmd, env=env, stdout=log, stderr=log, check=True)
    pngs = [f for f in os.listdir(out) if f.endswith(".png")]
    tar = os.path.join(tempfile.gettempdir(), f"{job}_{rng}.tar")
    with tarfile.open(tar, "w") as t:
        for f in pngs + [".cuts_done"] * os.path.exists(os.path.join(out, ".cuts_done")):
            t.add(os.path.join(out, f), arcname=f)
    HfApi().upload_file(path_or_fileobj=tar, path_in_repo=f"{job}/{rng}.tar", repo_id=REPO, repo_type="dataset")
    print(f"PART DONE {rng}: {len(pngs)} frames uploaded")


def gather(job, outdir):
    from huggingface_hub import HfApi, hf_hub_download
    os.makedirs(outdir, exist_ok=True)
    names = [f for f in HfApi().list_repo_files(REPO, repo_type="dataset") if f.startswith(job + "/") and f.endswith(".tar")]
    cuts = set()
    for n in names:
        p = hf_hub_download(REPO, n, repo_type="dataset", local_dir=tempfile.mkdtemp())
        with tarfile.open(p) as t:
            for m in t.getmembers():
                if m.name == ".cuts_done":
                    cuts |= set(t.extractfile(m).read().decode().split())
                elif re.fullmatch(r"[\w]+_\d{4}\.png", m.name):
                    t.extract(m, outdir, filter="data")
        os.remove(p)
        print("got", n)
    with open(os.path.join(outdir, ".cuts_done"), "a") as fh:
        fh.writelines(c + "\n" for c in sorted(cuts, key=int))
    print(f"GATHERED {len(names)} parts, {len([f for f in os.listdir(outdir) if f.endswith('.png')])} frames")


def clean(job):
    from huggingface_hub import HfApi
    HfApi().delete_folder(job, repo_id=REPO, repo_type="dataset")
    print("deleted", job)


if __name__ == "__main__":
    cmd, a = sys.argv[1], sys.argv[2:]
    if cmd == "prep": prep(os.path.abspath(a[0]), os.path.abspath(a[1]), a[2])
    elif cmd == "split": split(a[0], int(a[1]), int(a[2]))
    elif cmd == "part": part(os.path.abspath(a[0]), os.path.abspath(a[1]), a[2], a[3])
    elif cmd == "gather": gather(a[0], a[1])
    elif cmd == "clean": clean(a[0])
    else: sys.exit(__doc__)
