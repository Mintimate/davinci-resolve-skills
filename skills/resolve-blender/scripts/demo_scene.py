"""A self-contained, editable switch with a spring driven by key travel."""

import math
import tempfile
from fractions import Fraction
from pathlib import Path

import bpy
from frame_store import frame_rate, publish
from mathutils import Vector


def material(name, color, metal=0.0, rough=0.32):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    node = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for key, value in (("Base Color", (*color, 1)), ("Metallic", metal), ("Roughness", rough)):
        next(i for i in node.inputs if i.identifier == key).default_value = value
    return mat


def finish(obj, name, mat, parent, bevel=0):
    obj.name, obj.parent = name, parent
    obj.data.materials.append(mat)
    if bevel:
        edge = obj.modifiers.new("Rolled edge", "BEVEL")
        edge.width, edge.segments, edge.harden_normals = bevel, 5, True
        obj.modifiers.new("Machined normals", "WEIGHTED_NORMAL")
    return obj


def block(parent, name, mat, size, at, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    obj = bpy.context.object
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat, parent, bevel)


def disc(parent, name, mat, radius, height, z, bevel=0.02, x=0, y=0, sides=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=height, location=(x, y, z))
    return finish(bpy.context.object, name, mat, parent, bevel)


def sleeve(parent, mat, outer, bottom, top):
    # Leave room for the moving stem inside the sleeve.
    sides = 64
    rings = [(outer, bottom), (outer, top), (0.238, top), (0.238, bottom)]
    vertices = [
        (r * math.cos(i * math.tau / sides), r * math.sin(i * math.tau / sides), z)
        for r, z in rings
        for i in range(sides)
    ]
    faces = []
    for j in range(4):
        a, b = j * sides, (j + 1) % 4 * sides
        for i in range(sides):
            k = (i + 1) % sides
            faces.append((a + i, a + k, b + k, b + i))
    mesh = bpy.data.meshes.new("Guide")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Sleeve", mesh)
    bpy.context.collection.objects.link(obj)
    finish(obj, "Sleeve", mat, parent, 0.009)


def spring(parent, mat, rest, travel):
    path = bpy.data.curves.new("Coil", "CURVE")
    path.dimensions, path.bevel_depth, path.bevel_resolution = "3D", 0.059, 5
    path.use_fill_caps = True
    points = path.splines.new("POLY").points
    points.add(360)
    for i, point in enumerate(points):
        u = i / 360
        a = 2 * math.pi * (4.5 * u + 0.25)
        point.co = (0.54 * math.cos(a), 0.54 * math.sin(a), 0.87 + rest * u, 1)
    obj = bpy.data.objects.new("Spring", path)
    bpy.context.collection.objects.link(obj)
    finish(obj, "Spring", mat, parent)
    obj.shape_key_add(name="Rest")
    key = obj.shape_key_add(name="Compression")
    key.slider_min = -0.5
    for i, point in enumerate(key.data):
        point.co.z -= travel * i / 360
    return key


def pose(obj, location, target):
    obj.location = location
    obj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()


def light(name, location, power, size, color):
    bpy.ops.object.light_add(type="AREA")
    o = bpy.context.object
    o.name, o.data.energy, o.data.size, o.data.color = name, power, size, color
    pose(o, location, (0, 0, 1.25))


def ease(value):
    u = min(1, max(0, value))
    return u * u * (3 - 2 * u)


def create(opts):
    path = Path(opts["project"])
    width, height = map(int, opts["size"].lower().split("x"))
    rate = Fraction(opts["fps"])
    frames = opts["frames"]
    if not bpy.app.background or bpy.data.filepath:
        raise ValueError("Create the demo in an empty background session")
    if min(width, height) < 16 or not 1 <= rate <= 120 or frames < 2:
        raise ValueError("Use dimensions of at least 16 pixels, 1–120 fps and at least two frames")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Spring switch"
    scene.frame_start, scene.frame_end = 1, frames
    r = scene.render
    r.engine = "CYCLES"
    r.fps, r.fps_base = round(rate), float(round(rate) / rate)
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    if (
        frame_rate(r.fps, r.fps_base) != rate
        or (r.resolution_x, r.resolution_y) != (width, height)
        or scene.frame_end != frames
    ):
        raise ValueError("Blender could not represent the requested time base or dimensions")
    r.film_transparent, r.filepath = True, "//renders/"
    scene.cycles.samples, scene.cycles.max_bounces = 16, 5
    scene.cycles.use_denoising = True
    scene.world = bpy.data.worlds.new("Studio")
    if not scene.world.node_tree:
        scene.world.use_nodes = True
    background = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs[0].default_value = (0.065, 0.085, 0.135, 1)
    ink = material("Midnight enamel", (0.015, 0.054, 0.075), 0.35)
    face = material("Marine satin", (0.028, 0.158, 0.191), 0.48, 0.26)
    copper = material("Amber brass", (0.90, 0.42, 0.10), 0.76, 0.23)
    alloy = material("Brushed metal", (0.52, 0.63, 0.69), 0.85, 0.24)
    orange = material("Vermilion", (0.88, 0.047, 0.008), 0.13, 0.21)
    ivory = material("Warm white", (0.99, 0.90, 0.70), 0.14)
    bpy.ops.object.empty_add()
    turn = bpy.context.object
    turn.name = "Turntable"
    block(turn, "Base", ink, (3.0, 2.65, 0.52), (0, 0, 0.28), 0.19)
    block(turn, "Reveal", copper, (2.88, 2.53, 0.07), (0, 0, 0.54), 0.034)
    block(turn, "Deck", face, (2.93, 2.58, 0.16), (0, 0, 0.63), 0.078)
    for x in (-1.14, 1.14):
        for y in (-0.98, 0.98):
            disc(turn, "Fastener", alloy, 0.128, 0.048, 0.726, 0.015, x, y)
            disc(turn, "Socket", ink, 0.068, 0.009, 0.751, 0.003, x, y, 6)
    for i in range(5):
        block(turn, "Vent", face, (0.15, 0.024, 0.066), (0.24 + 0.207 * i, -1.325, 0.274), 0.011)
    disc(turn, "Gasket", ink, 0.94, 0.078, 0.745)
    disc(turn, "Seat", alloy, 0.84, 0.064, 0.792)
    sleeve(turn, ink, 0.31, 0.824, 1.205)
    sleeve(turn, alloy, 0.322, 1.205, 1.257)
    rest, travel = 1.04, 0.34
    compression = spring(turn, copper, rest, travel)
    bpy.ops.object.empty_add()
    cap = bpy.context.object
    cap.name, cap.parent = "Plunger", turn
    disc(cap, "Stem", alloy, 0.226, 0.8, -0.334)
    disc(cap, "Upper seat", ink, 0.83, 0.14, 0.126, 0.047)
    disc(cap, "Trim", copper, 0.987, 0.064, 0.225)
    disc(cap, "Cap", orange, 1.07, 0.47, 0.474, 0.145)
    disc(cap, "Top inset", orange, 0.862, 0.028, 0.708, 0.013)
    mark = disc(cap, "Play", ivory, 0.51, 0.052, 0.738, 0.025, 0, 0, 3)
    mark.rotation_euler.z = math.radians(62)
    for f in range(1, frames + 1):
        u = (f - 1) / (frames - 1)
        amount = ease((u - 0.33) / 0.19)
        if u > 0.6:
            phase = u - 0.6
            amount = math.exp(-14 * phase) * (math.cos(31 * phase) + 14 / 31 * math.sin(31 * phase))
        compression.value = amount
        compression.keyframe_insert(data_path="value", frame=f)
        cap.location.z = 0.87 + rest - travel * amount + 0.50 * (1 - ease(u / 0.29))
        cap.keyframe_insert(data_path="location", index=2, frame=f)
        turn.rotation_euler.z = math.radians(-8 + 17 * ease(u))
        turn.keyframe_insert(data_path="rotation_euler", index=2, frame=f)
    for at, name in ((0.29, "Seat"), (0.52, "Press"), (0.60, "Release")):
        scene.timeline_markers.new(name, frame=1 + round((frames - 1) * at))
    bpy.ops.object.camera_add()
    scene.camera = cam = bpy.context.object
    pose(cam, (5.3, -8.5, 7.8), (0, 0, 1.40))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 4.6 * max(width / height, 1)
    light("Softbox", (-3, -4, 7), 765, 4.8, (1, 0.91, 0.79))
    light("Cool edge", (3, 3, 4), 1200, 3.2, (0.67, 0.85, 1))
    light("Fill", (4, -4, 1.75), 320, 3, (0.8, 0.9, 1))
    scene.frame_set(1)
    with tempfile.TemporaryDirectory(dir=path.parent) as td:
        out = Path(td) / "demo.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(out), copy=True, compress=True)
        publish(out, path)
    return {"state": "created", "size": [width, height], "fps": str(rate), "frames": frames}
