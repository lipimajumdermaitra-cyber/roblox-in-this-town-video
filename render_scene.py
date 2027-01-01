import bpy
import json
import math
import os
from mathutils import Vector

ASSETS = os.path.abspath("assets")
BUILD = os.path.abspath("build")
FRAMES_DIR = os.path.join(BUILD, "frames")
os.makedirs(FRAMES_DIR, exist_ok=True)

with open(os.path.join(BUILD, "meta.json")) as f:
    meta = json.load(f)
DURATION = min(max(float(meta["duration"]), 18.0), 32.0)
FPS = 18
TOTAL_FRAMES = int(DURATION * FPS)

# Reset scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = TOTAL_FRAMES

# Use BLENDER_WORKBENCH with REAL embedded textures + crisp shadows + cavity + object outlines!
# Renders super fast on headless CPU GitHub runners and matches classic Roblox Studio daylight!
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = 720
scene.render.resolution_y = 1280
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")

sh = scene.display.shading
sh.light = 'STUDIO'
sh.studio_light = 'Default'
sh.color_type = 'TEXTURE'
sh.show_shadows = True
sh.shadow_intensity = 0.24
sh.show_cavity = True
sh.cavity_type = 'WORLD'
sh.cavity_ridge_factor = 0.65
sh.cavity_valley_factor = 0.60
sh.show_object_outline = True
sh.object_outline_color = (0.06, 0.06, 0.08)
sh.background_type = 'WORLD'

# Bright classic Roblox daylight sky matching ref1.jpg & vid_1.png
world = bpy.data.worlds.new("RobloxSky")
scene.world = world
world.color = (0.36, 0.68, 0.99)

def make_tex_mat(name, img_path, tile=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (tile, tile, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

def make_color_mat(name, rgba):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    mat.use_nodes = False
    return mat

def world_bbox(objs):
    mins = Vector((1e18, 1e18, 1e18))
    maxs = Vector((-1e18, -1e18, -1e18))
    found = False
    for obj in objs:
        if obj.type != 'MESH':
            continue
        found = True
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            mins.x = min(mins.x, wc.x); mins.y = min(mins.y, wc.y); mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x); maxs.y = max(maxs.y, wc.y); maxs.z = max(maxs.z, wc.z)
    if not found:
        return Vector((-0.5, -0.5, 0.0)), Vector((0.5, 0.5, 1.0))
    return mins, maxs

def import_fitted_glb(rel_path, target_pos, target_height, rot_z_deg=0.0, rot_x_deg=0.0, name="Prop"):
    full = os.path.join(ASSETS, rel_path)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=full)
    new_objs = [o for o in bpy.data.objects if o not in before]
    parent = bpy.data.objects.new(name, None)
    scene.collection.objects.link(parent)
    roots = [o for o in new_objs if o.parent is None]
    for r in roots:
        r.parent = parent
    bpy.context.view_layer.update()

    if abs(rot_x_deg) > 0.01:
        parent.rotation_euler.x = math.radians(rot_x_deg)
    if abs(rot_z_deg) > 0.01:
        parent.rotation_euler.z = math.radians(rot_z_deg)
    bpy.context.view_layer.update()

    mn, mx = world_bbox(new_objs)
    h = max(mx.z - mn.z, 0.001)
    sc = target_height / h
    parent.scale = (sc, sc, sc)
    bpy.context.view_layer.update()

    mn, mx = world_bbox(new_objs)
    cx = (mn.x + mx.x) * 0.5
    cy = (mn.y + mx.y) * 0.5
    parent.location = (
        target_pos[0] - cx,
        target_pos[1] - cy,
        target_pos[2] - mn.z,
    )
    bpy.context.view_layer.update()
    return parent

# --- Build Sunny Classic Roblox Town (matching ref1.jpg, ref2.jpg, vid_1.png!) ---
mat_grass = make_tex_mat("Grass", os.path.join(BUILD, "stud_grass.png"), tile=28.0)
mat_plaza = make_tex_mat("Plaza", os.path.join(BUILD, "stud_plaza.png"), tile=10.0)
mat_road  = make_tex_mat("Road",  os.path.join(BUILD, "stud_road.png"),  tile=14.0)
mat_sign  = make_tex_mat("TownLawSign", os.path.join(BUILD, "town_law_sign.png"), tile=1.0)
mat_wood  = make_color_mat("DarkWood", (0.28, 0.16, 0.08, 1.0))
mat_white = make_color_mat("WhiteLine", (0.96, 0.96, 0.96, 1.0))
mat_leaf  = make_color_mat("Leaf", (0.18, 0.62, 0.22, 1.0))
mat_trunk = make_color_mat("Trunk", (0.45, 0.28, 0.14, 1.0))

# Baseplate grass
bpy.ops.mesh.primitive_plane_add(size=180.0, location=(0, 0, 0))
ground = bpy.context.active_object
ground.data.materials.append(mat_grass)

# Main town square plaza
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.05))
plaza = bpy.context.active_object
plaza.scale = (28.0, 22.0, 0.10)
plaza.data.materials.append(mat_plaza)

# Wide cross roads
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 18.0, 0.06))
road_x = bpy.context.active_object
road_x.scale = (140.0, 12.0, 0.12)
road_x.data.materials.append(mat_road)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 18.0, 0.06))
road_y = bpy.context.active_object
road_y.scale = (12.0, 120.0, 0.12)
road_y.data.materials.append(mat_road)

# White zebra crosswalk stripes (exact ref1.jpg feel!)
for k in range(-2, 3):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(k * 2.1, 13.5, 0.13))
    st = bpy.context.active_object
    st.scale = (1.1, 2.8, 0.03)
    st.data.materials.append(mat_white)

# BIG Wooden "TOWN LAW No. 1" Billboard behind hero (matching vid_1.png!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-4.6, 5.2, 4.0))
post_l = bpy.context.active_object
post_l.scale = (0.45, 0.45, 8.0)
post_l.data.materials.append(mat_wood)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(4.6, 5.2, 4.0))
post_r = bpy.context.active_object
post_r.scale = (0.45, 0.45, 8.0)
post_r.data.materials.append(mat_wood)

bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 4.9, 5.4), rotation=(math.radians(90), 0, 0))
board = bpy.context.active_object
board.scale = (8.8, 8.2, 1.0)
board.data.materials.append(mat_sign)

# Classic Roblox blocky trees
for tx, ty in [(-12.5, 6.0), (12.5, 6.0), (-15.0, -7.0), (15.0, -7.0), (-24.0, 26.0), (24.0, 26.0)]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tx, ty, 1.8))
    tr = bpy.context.active_object
    tr.scale = (0.9, 0.9, 3.6)
    tr.data.materials.append(mat_trunk)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tx, ty, 4.4))
    lf = bpy.context.active_object
    lf.scale = (3.4, 3.4, 2.6)
    lf.data.materials.append(mat_leaf)

# --- Import REAL GLB Buildings (classic houses, luxury villas, city skyscrapers!) ---
import_fitted_glb("buildings/classic-roblox-house.glb", (-18.0, 32.0, 0.0), 10.5, rot_z_deg=180, name="House1")
import_fitted_glb("buildings/classic-roblox-house.glb", ( 18.0, 32.0, 0.0), 10.5, rot_z_deg=180, name="House2")
import_fitted_glb("buildings/classic-roblox-house.glb", (-36.0, 32.0, 0.0), 11.0, rot_z_deg=180, name="House3")
import_fitted_glb("buildings/roblox_house.glb",         ( 36.0, 32.0, 0.0), 13.5, rot_z_deg=180, name="Villa1")
import_fitted_glb("buildings/roblox_classic_city_building.glb", (-18.0, 56.0, 0.0), 26.0, rot_z_deg=0, name="Tower1")
import_fitted_glb("buildings/roblox_classic_city_building.glb", ( 18.0, 56.0, 0.0), 28.0, rot_z_deg=180, name="Tower2")
import_fitted_glb("buildings/roblox_classic_city_building.glb", (  0.0, 68.0, 0.0), 34.0, rot_z_deg=0, name="TowerCenter")

# --- Import REAL Roblox Character GLBs (all facing camera -Y!) ---
hero   = import_fitted_glb("characters/epic_jaguara_my_roblox_avatar.glb", ( 0.0, -1.2, 0.10), 4.0, rot_z_deg=180, name="Hero")
bacon  = import_fitted_glb("characters/roblox-bacon-hair.glb",             (-4.4,  0.8, 0.10), 4.0, rot_z_deg=0,   name="Bacon")
r6     = import_fitted_glb("characters/roblox_r6_rigged.glb",              ( 4.4,  0.8, 0.10), 4.0, rot_z_deg=0,   name="R6Friend")
mask_p = import_fitted_glb("props/face_mask_roblox.glb",                   ( 4.4,  0.35, 3.0), 1.0, rot_z_deg=0,   name="Mask")

# Floating iconic Man Face & Rizz Face props above town square
man_f  = import_fitted_glb("props/man_face_3d_model.glb",                  (-9.0, 12.0, 9.5),  3.2, rot_z_deg=0, name="ManFace")
rizz_f = import_fitted_glb("props/rizz_face_from_roblox_3d_model.glb",     ( 9.0, 12.0, 9.5),  3.2, rot_z_deg=0, name="RizzFace")

# Animate hero, friends, and faces!
for f in range(1, TOTAL_FRAMES + 1, 3):
    t = f / FPS
    # Hero subtle bounce -> BIG excited jump when he smiles around 70% of video!
    if t > DURATION * 0.66:
        hero.location.z = 0.10 + abs(math.sin(t * 7.5)) * 1.15
        hero.rotation_euler.z = math.radians(180 + math.sin(t * 4.0) * 18.0)
        bacon.location.z = 0.10 + abs(math.sin(t * 6.8 + 1.0)) * 0.90
        r6.location.z    = 0.10 + abs(math.sin(t * 7.2 + 2.0)) * 0.90
    else:
        hero.location.z = 0.10 + abs(math.sin(t * 2.4)) * 0.08
        hero.rotation_euler.z = math.radians(180 + math.sin(t * 0.9) * 8.0)
        bacon.location.z = 0.10 + abs(math.sin(t * 2.8 + 0.5)) * 0.10
        r6.location.z    = 0.10 + abs(math.sin(t * 2.6 + 1.2)) * 0.10
    hero.keyframe_insert("location", frame=f)
    hero.keyframe_insert("rotation_euler", frame=f)
    bacon.keyframe_insert("location", frame=f)
    r6.keyframe_insert("location", frame=f)

    # Mask follows R6
    mask_p.location.z = r6.location.z + 2.95
    mask_p.keyframe_insert("location", frame=f)

    # Floating Man Face & Rizz Face bob gently
    man_f.location.z  = 9.5 + math.sin(t * 2.2) * 0.7
    rizz_f.location.z = 9.5 - math.sin(t * 2.2) * 0.7
    man_f.keyframe_insert("location", frame=f)
    rizz_f.keyframe_insert("location", frame=f)

# --- Camera Rig with 5 Viral Shorts Shots (matching vid_1.png & ref1.jpg!) ---
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 28.0
cam_data.clip_end = 500.0
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

target = bpy.data.objects.new("CamTarget", None)
scene.collection.objects.link(target)
trk = cam.constraints.new(type='TRACK_TO')
trk.target = target
trk.track_axis = 'TRACK_NEGATIVE_Z'
trk.up_axis = 'UP_Y'

def key_cam(frame, cpos, tpos):
    cam.location = cpos
    target.location = tpos
    cam.keyframe_insert("location", frame=frame)
    target.keyframe_insert("location", frame=frame)

F = lambda frac: max(1, min(TOTAL_FRAMES, int(frac * TOTAL_FRAMES)))

# Shot 1 (0-25%): ICONIC vid_1.png shot! Hero BIG + TOWN LAW No. 1 billboard right behind!
key_cam(F(0.00), ( 0.0, -9.8, 3.6), (0.0, 3.8, 4.4))
key_cam(F(0.24), (-0.8, -11.8, 4.2), (0.0, 3.8, 4.6))
# Shot 2 (25-48%): Sweeping bright daylight town street (ref1.jpg classic houses + crosswalk!)
key_cam(F(0.25), (-18.0, 12.0, 12.0), (14.0, 34.0, 6.0))
key_cam(F(0.47), ( 16.0, 14.0, 13.5), (-14.0, 34.0, 6.0))
# Shot 3 (48-68%): Crowd close-up with all 3 real avatars + Man Face / Rizz Face behind!
key_cam(F(0.48), (-8.0, -8.5, 4.2), (0.0, 2.0, 2.5))
key_cam(F(0.67), ( 7.2, -7.8, 3.8), (0.0, 2.0, 2.6))
# Shot 4 (68-84%): Twist zoom on Hero jumping + celebrating!
key_cam(F(0.68), ( 0.0, -7.2, 2.8), (0.0, -0.5, 2.8))
key_cam(F(0.83), ( 1.8, -8.8, 3.5), (0.0, 0.0, 3.0))
# Shot 5 (84-100%): Epic crane pullback showing the whole sunny classic Roblox Town!
key_cam(F(0.84), ( 0.0, -14.0, 8.0), (0.0, 24.0, 6.0))
key_cam(F(1.00), (-8.0, -24.0, 18.0), (0.0, 28.0, 6.0))

print(f"Rendering {TOTAL_FRAMES} frames ({DURATION:.1f}s @ {FPS}fps) via Blender Workbench...")
bpy.ops.render.render(animation=True)
print("Blender render COMPLETE!")
