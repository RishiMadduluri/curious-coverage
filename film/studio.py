"""White-studio path-traced shot with the ink map on the table.
blender -b -P film/studio.py -- <motion.npz> <ink dir or -> <out prefix> <shot> <first> <last> <step> [samples] [percent]"""
import sys, math, os, glob
import bpy, numpy as np
from mathutils import Quaternion, Vector
a = sys.argv[sys.argv.index("--") + 1:]; D = np.load(a[0]); ink = sorted(glob.glob(os.path.join(a[1], "ink_*.png"))) if a[1] != "-" else []; out, shot = os.path.abspath(a[2]), a[3]; lo, hi, step = map(int, a[4:7]); spp = int(a[7]) if len(a) > 7 else 64; pct = int(a[8]) if len(a) > 8 else 100
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; C = S.cycles; C.samples = spp; C.use_denoising = True; C.adaptive_threshold = .03; C.max_bounces = 6; C.caustics_reflective = C.caustics_refractive = False
pr = bpy.context.preferences.addons["cycles"].preferences; kind = "METAL" if sys.platform == "darwin" else "OPTIX"; pr.compute_device_type = kind; pr.get_devices(); [setattr(x, "use", x.type == kind) for x in pr.devices]; C.device = "GPU"
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1920, 1080, pct; S.render.fps = 30; S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"; S.view_settings.exposure = .2
def mat(name, col, rough, coat=0., spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .06; b.inputs["Specular IOR Level"].default_value = spec; return m
M = dict(body=mat("body", (.50, .50, .51), .45), servo=mat("servo", (.018, .018, .022), .32), red=mat("red", (.62, .012, .012), .14, 1.), green=mat("green", (.005, .30, .12), .24, .4), table=mat("table", (.80, .80, .785), .38))
objs = []
for i, (nm, mt) in enumerate(zip(D["names"], D["mats"])):
    me = bpy.data.meshes.new(str(nm)); me.from_pydata(D[f"v{i}"].tolist(), [], D[f"f{i}"].tolist()); me.validate(); o = bpy.data.objects.new(str(nm), me); S.collection.objects.link(o); o.rotation_mode = "QUATERNION"
    me.materials.append(M["red" if mt == "red" else "green" if mt == "green" else "servo" if "sts3215" in str(nm) else "body"]); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_auto_smooth(angle=math.radians(30)); o.select_set(False)
    if "sts" not in str(nm): b = o.modifiers.new("b", "BEVEL"); b.width = .0004; b.segments = 2; b.limit_method = "ANGLE"; b.angle_limit = math.radians(50)
    objs.append(o)
n = len(D["pos"]); T = lambda t: min(t, n - 1); hi = min(hi, n - 1); I, N = int(os.environ.get("PART", 0)), int(os.environ.get("PARTS", 1)); frames = range(lo + I * step, hi + 1, step * N)                                                                      # noqa: E731
tb = float(D["table"]); L, H = D["lo"], D["hi"]
bpy.ops.mesh.primitive_plane_add(size=1, location=(.2, 0, tb)); t0 = bpy.context.object; t0.scale = (60, 60, 1); t0.data.materials.append(M["table"])
if ink:
    me = bpy.data.meshes.new("ink"); z = tb + .0005; me.from_pydata([(L[0], L[1], z), (H[0], L[1], z), (H[0], H[1], z), (L[0], H[1], z)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", c) for i, c in enumerate([(0, 1), (0, 0), (1, 0), (1, 1)])]; o = bpy.data.objects.new("ink", me); S.collection.objects.link(o)
    m = mat("ink", (1, 1, 1), .34, .25); nt = m.node_tree; im = nt.nodes.new("ShaderNodeTexImage"); im.extension = "CLIP"; b = nt.nodes["Principled BSDF"]; nt.links.new(im.outputs["Color"], b.inputs["Base Color"]); nt.links.new(im.outputs["Alpha"], b.inputs["Alpha"]); me.materials.append(m)
W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (.86, .88, .92, 1); W.node_tree.nodes["Background"].inputs[1].default_value = .55
def area(loc, look, size, power, col, sy=None): d = bpy.data.lights.new("a", "AREA"); d.energy = power; d.color = col; d.shape = "RECTANGLE"; d.size = size; d.size_y = sy or size; o = bpy.data.objects.new("a", d); S.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False
c = (.2, -.05, .05); area((-.5, -1., 1.3), c, .5, 38, (1, .95, .88)); area((1.2, .7, 1.1), c, 1.2, 12, (.80, .88, 1.)); area((.1, .2, 1.8), c, 1.6, 9, (1, 1, 1))
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); S.collection.objects.link(cam); S.camera = cam; cd.sensor_width = 36
def aim(loc, look, lens, fs): cam.location = loc; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y"); cd.lens = lens; cd.dof.use_dof = True; cd.dof.aperture_fstop = fs; cd.dof.focus_distance = (Vector(look) - Vector(loc)).length
S.render.image_settings.file_format = "PNG"; last = None
for t in frames:
    f = f"{out}_{t:04d}.png"
    if os.path.exists(f): continue
    for i, o in enumerate(objs): o.location = D["pos"][T(t), i]; o.rotation_quaternion = Quaternion(D["quat"][T(t), i])
    if ink:
        k = ink[min(len(ink) - 1, int(len(ink) * (t - lo) / max(1, hi - lo + 1)))]
        if k != last:
            if im.image: bpy.data.images.remove(im.image)
            im.image = bpy.data.images.load(os.path.abspath(k)); last = k
    u = (t - lo) / max(1, hi - lo)
    if shot == "hero": th = math.radians(28 + 14 * u); r = .98; aim((.17 + r * math.cos(th), -.03 + r * math.sin(th), .56 - .03 * u), (.155, -.045, .095), 48, 9.)
    elif shot == "top": aim((.36, -.045, 1.05 - .06 * u), (.262, -.045, 0), 50, 16.)
    elif shot == "low": th = math.radians(-20 + 16 * u); aim((.20 + .74 * math.cos(th), -.05 + .74 * math.sin(th), .24), (.16, -.045, .125), 35, 6.3)
    elif shot == "quad": aim((.17 + .92 * math.cos(math.radians(24)), -.03 + .92 * math.sin(math.radians(24)), .62), (.18, -.045, .055), 46, 11.)
    S.render.filepath = f; bpy.ops.render.render(write_still=True)
