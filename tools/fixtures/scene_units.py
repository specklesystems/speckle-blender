"""Real size survives publish when the scene does not display metres (ENG-12493).

The scene displays feet and one Blender unit is a centimetre, so a wrong unit
label and a dropped ``scale_length`` each give a different wrong size. One
receive goes into a scene in metres, the other back into the source scale.
"""

import bmesh
import bpy


def _box(name):
    mesh = bpy.data.meshes.new(f"{name}Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=100.0)
    bm.to_mesh(mesh)
    bm.free()
    return bpy.data.objects.new(name, mesh)


def _wire(name):
    curve = bpy.data.curves.new(f"{name}Curve", type="CURVE")
    curve.dimensions = "3D"
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(1)
    for point, x in zip(spline.bezier_points, (0.0, 100.0)):
        point.co = (x, 0.0, 0.0)
        point.handle_left_type = point.handle_right_type = "VECTOR"
    return bpy.data.objects.new(name, curve)


def build():
    scene = bpy.context.scene
    scene.unit_settings.system = "IMPERIAL"
    scene.unit_settings.length_unit = "FEET"
    scene.unit_settings.scale_length = 0.01

    box, wire = _box("Box"), _wire("Wire")
    library = bpy.data.collections.new("Library")
    scene.collection.children.link(library)
    library.objects.link(_box("Member"))
    placement = bpy.data.objects.new("Placement", None)
    placement.instance_type = "COLLECTION"
    placement.instance_collection = library
    placement.location = (300.0, 0.0, 0.0)

    for obj in (box, wire, placement):
        scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return [box, wire, placement]


EXPECT = {"instance_translations": {"Placement": [3.0, 0.0, 0.0]}}

EXPECT_RECEIVE = {
    "INSTANCE_PROXIES": {
        "dimensions": {"Box": [1.0, 1.0, 1.0], "Wire": [1.0, 0.0, 0.0]},
        "translations": {"Placement": [3.0, 0.0, 0.0]},
    },
    "LINKED_DUPLICATES": {
        "scale_length": 0.01,
        "dimensions": {
            "Box": [100.0, 100.0, 100.0],
            "Wire": [100.0, 0.0, 0.0],
            "Library.001": [100.0, 100.0, 100.0],
        },
        "translations": {"Library.001": [300.0, 0.0, 0.0]},
    },
}
