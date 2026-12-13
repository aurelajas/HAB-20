
import bpy, bmesh, math, time, os
sc = bpy.context.scene
OUT = r"C:\Users\PC\Downloads\HAB20\web-test\blender\live"
def select_only(ob):
    for x in bpy.context.view_layer.objects: x.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
def unwrap(name, margin):
    ob = bpy.data.objects[name]; select_only(ob)
    if "bake" not in ob.data.uv_layers: ob.data.uv_layers.new(name="bake")
    ob.data.uv_layers.active = ob.data.uv_layers["bake"]; ob.data.uv_layers["bake"].active_render = True
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == 'VIEW_3D'); region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=win, area=area, region=region, active_object=ob, object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    me = ob.data; uvl = me.uv_layers["bake"].data; a = 0.0
    for p in me.polygons:
        pts = [uvl[i].uv for i in p.loop_indices]
        a += abs(sum(pts[i].x * pts[(i+1) % len(pts)].y - pts[(i+1) % len(pts)].x * pts[i].y for i in range(len(pts)))) / 2
    return round(a, 3)
def get_img(nm, w, h):
    img = bpy.data.images.get(nm)
    if img and (img.size[0] != w or img.size[1] != h): bpy.data.images.remove(img); img = None
    return img or bpy.data.images.new(nm, w, h, alpha=False, float_buffer=True)
def prep(ob, img):
    for m in ob.data.materials:
        nt = m.node_tree; n = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage"); n.name = "BakeTarget"; n.image = img
        for x in nt.nodes: x.select = False
        n.select = True; nt.nodes.active = n
def bake(name, w, h, samples, margin=8):
    ob = bpy.data.objects[name]; select_only(ob); ob.data.uv_layers.active = ob.data.uv_layers["bake"]
    sc.render.engine = 'CYCLES'; sc.cycles.use_adaptive_sampling = False
    times = {}
    for kind, filt, spp in (("light", {'DIRECT', 'INDIRECT'}, samples), ("color", {'COLOR'}, 4)):
        img = get_img("bake_%s_%s" % (name, kind), w, h); prep(ob, img); sc.cycles.samples = spp
        t = time.time(); bpy.ops.object.bake(type='DIFFUSE', pass_filter=filt, margin=margin, use_clear=True, uv_layer="bake"); times[kind] = round(time.time() - t, 1)
    return times
def compose(name, quality=90):
    li = bpy.data.images["bake_%s_light" % name]; ci = bpy.data.images["bake_%s_color" % name]
    ng = bpy.data.node_groups.get("BakeCompose") or bpy.data.node_groups.new("BakeCompose", "CompositorNodeTree")
    ng.nodes.clear()
    if not any(s.name == "Image" for s in ng.interface.items_tree): ng.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    nl = ng.nodes.new("CompositorNodeImage"); nl.image = li; nc = ng.nodes.new("CompositorNodeImage"); nc.image = ci
    nd = ng.nodes.new("CompositorNodeDenoise"); mx = ng.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    no = ng.nodes.new("NodeGroupOutput")
    ng.links.new(nl.outputs[0], nd.inputs[0]); ng.links.new(nd.outputs[0], mx.inputs["A"]); ng.links.new(nc.outputs[0], mx.inputs["B"]); ng.links.new(mx.outputs["Result"], no.inputs[0])
    sc.compositing_node_group = ng; sc.render.use_compositing = True
    sc.render.resolution_x, sc.render.resolution_y = li.size[0], li.size[1]; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = quality
    os.makedirs(OUT, exist_ok=True); sc.render.filepath = os.path.join(OUT, "atlas_%s.jpg" % name)
    bpy.ops.render.render(write_still=True)
    sc.compositing_node_group = None
    return sc.render.filepath
