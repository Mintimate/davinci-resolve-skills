"""Runs in a disposable Blender process, never imported by the normal Python client."""

import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from frame_store import digest, frame_rate, render_frames


def devices(scene, requested):
    if scene.render.engine != "CYCLES":
        if requested != "auto":
            raise ValueError("Select a Cycles engine to choose a compute device")
        return "engine default"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    kinds = [k[0] for k in prefs.get_device_types(bpy.context) if k[0] != "NONE"]
    if requested != "cpu":
        for backend in kinds:
            if requested not in ("auto", backend.lower()):
                continue
            try:
                prefs.compute_device_type = backend
                prefs.refresh_devices()
            except (RuntimeError, TypeError):
                continue
            if not any(d.type == backend for d in prefs.devices):
                continue
            for d in prefs.devices:
                d.use = d.type == backend
            scene.cycles.device = "GPU"
            return backend
    if requested not in ("auto", "cpu"):
        raise ValueError(f"Cycles device {requested} unavailable")
    scene.cycles.device = "CPU"
    return "CPU"


def dependency_stamp():
    paths = set(bpy.utils.blend_paths(absolute=True, packed=False, local=False))
    stamp, unresolved = hashlib.sha256(), []
    for name in sorted(paths):
        path = Path(name)
        try:
            st = path.stat()
            stamp.update(json.dumps([name, st.st_size, st.st_mtime_ns]).encode())
        except OSError:
            unresolved.append(name)
    return stamp.hexdigest(), unresolved


def mute_outputs():
    # File Output nodes can write to unrelated absolute paths even on a single still.
    groups = list(bpy.data.node_groups)
    for scene in bpy.data.scenes:
        effects = getattr(scene, "compositor_effects", None)
        if effects is not None:
            groups.extend(effect.node_group for effect in effects if getattr(effect, "node_group", None))
        else:
            tree = getattr(scene, "node_tree", None) or getattr(scene, "compositing_node_group", None)
            if tree:
                groups.append(tree)
    for tree in groups:
        for node in tree.nodes:
            if node.type == "OUTPUT_FILE" and not node.mute:
                node.mute = True
                if not node.mute:
                    raise ValueError("Could not mute an external compositor File Output node")


def set_engine(scene, engine):
    if not engine:
        return
    choices = ["BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"] if engine.lower() == "eevee" else [engine.upper()]
    for choice in choices:
        try:
            scene.render.engine = choice
            return
        except TypeError:
            continue
    raise ValueError(f"Renderer unavailable: {engine}")


def job_settings(scene, opts):
    r = scene.render
    preview = opts["command"] == "preview"
    first = scene.frame_start if opts["start"] is None else opts["start"]
    last = scene.frame_end if opts["end"] is None else opts["end"]
    bounds = scene.bl_rna.properties["frame_current"]
    if not bounds.hard_min <= first <= last <= bounds.hard_max:
        raise ValueError(f"Expected an ordered frame range within {bounds.hard_min}..{bounds.hard_max}")
    selected = []
    if preview:
        selected = sorted(set(opts["frames"] or [first, (first + last) // 2, last]))
        if selected[0] < first or selected[-1] > last:
            raise ValueError("Preview frame outside requested scene range")
    set_engine(scene, opts["engine"])
    device = devices(scene, opts["device"])
    sampling = None
    if r.engine == "CYCLES":
        sampling = (scene.cycles, "samples")
    elif r.engine.startswith("BLENDER_EEVEE") and hasattr(scene.eevee, "taa_render_samples"):
        sampling = (scene.eevee, "taa_render_samples")
    samples = opts["samples"]
    if samples and not sampling:
        raise ValueError("No sample override for this renderer")
    if sampling:
        obj, prop = sampling
        if samples or preview:
            setattr(obj, prop, samples or min(8, getattr(obj, prop) or 8))
        if samples and getattr(obj, prop) != samples:
            raise ValueError("Sample count refused by Blender")
        samples = getattr(obj, prop)
    if opts["scale"] or preview:
        r.resolution_percentage = opts["scale"] or 25
    if opts["alpha"] is not None:
        r.film_transparent = opts["alpha"]
    alpha = r.film_transparent
    width, height = (n * r.resolution_percentage // 100 for n in (r.resolution_x, r.resolution_y))
    fps = frame_rate(r.fps, r.fps_base)
    if opts["expect_fps"] and fps != Fraction(opts["expect_fps"]):
        raise ValueError(f"Scene has {fps} fps. Check timing against the target timeline.")
    scene.frame_set(first)
    asset_hash, missing = dependency_stamp()
    markers = sorted((m.frame, m.name) for m in scene.timeline_markers if first <= m.frame <= last)
    return {
        "blender": bpy.app.version_string,
        "project": digest(Path(bpy.data.filepath)),
        "assets": asset_hash,
        "scene": scene.name,
        "camera": scene.camera.name if scene.camera else None,
        "engine": r.engine,
        "device": device,
        "samples": samples,
        "first": first,
        "last": last,
        "marker_count": len(markers),
        "markers": [{"frame": f, "name": n} for f, n in markers[:8]],
        "preview": selected,
        "fps": str(fps),
        "size": [width, height],
        "alpha": alpha,
        "depth": 8 if preview else 16,
        "view": scene.view_settings.view_transform,
        "display": scene.display_settings.display_device,
    }, missing


def run(opts):
    if opts["command"] == "demo":
        from demo_scene import create

        return create(opts)
    scene = bpy.data.scenes.get(opts["scene"]) if opts["scene"] else bpy.context.scene
    if not scene:
        raise ValueError("Scene not found")
    job, missing = job_settings(scene, opts)
    r = scene.render
    if opts["command"] == "inspect":
        result = {k: v for k, v in job.items() if k not in ("project", "assets", "preview", "depth")}
        editor = scene.sequence_editor
        strips = getattr(editor, "strips", None) or getattr(editor, "sequences", ())
        result.update(
            missing_assets=len(missing),
            missing_names=[Path(n).name for n in missing[:5]],
            frame_step=scene.frame_step,
            multi_view=r.use_multiview,
            sequencer=bool(strips and r.use_sequencer),
            border=r.use_border,
        )
        return result
    if missing:
        raise ValueError(f"{len(missing)} unresolved external paths. Inspect the scene first.")
    if not scene.camera or r.use_multiview or (r.use_border and r.use_crop_to_border):
        raise ValueError("Expected a camera, single view and full output raster")
    if r.pixel_aspect_x != r.pixel_aspect_y:
        raise ValueError("Prepare square pixels for Resolve before rendering")
    mute_outputs()
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA" if job["alpha"] else "RGB"
    r.image_settings.color_depth = str(job["depth"])
    r.use_file_extension = True
    r.use_overwrite = False
    if r.engine == "CYCLES":
        r.use_persistent_data = True

    def draw(number, path):
        scene.frame_set(number)
        if scene.frame_current != number:
            raise ValueError(f"Blender did not select scene frame {number}")
        r.filepath = str(path)
        if "FINISHED" not in bpy.ops.render.render(scene=scene.name, write_still=True):
            raise ValueError(f"Render cancelled at frame {number}")

    return render_frames(
        Path(opts["folder"]), job, draw, resume=opts["resume"], limit=opts["limit"], reserve=opts["reserve"]
    )


if __name__ == "__main__":
    request, response = sys.argv[sys.argv.index("--") + 1 :]
    result = run(json.loads(Path(request).read_text(encoding="utf-8")))
    Path(response).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
