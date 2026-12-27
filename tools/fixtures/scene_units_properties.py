"""Lengths published as properties are in metres, like the geometry (ENG-12493).

``scale_length`` is 0.25 because the properties compare exactly and a binary
fraction survives the multiplication unrounded.
"""

import bpy


def build():
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.unit_settings.scale_length = 0.25

    text = bpy.data.curves.new("LabelText", type="FONT")
    text.body = "A"
    text.size = 8.0
    text.extrude = 2.0
    text.bevel_depth = 0.5
    label = bpy.data.objects.new("Label", text)

    ball = bpy.data.metaballs.new("BlobData")
    ball.elements.new().radius = 2.0
    ball.resolution = 0.5
    ball.render_resolution = 0.25
    blob = bpy.data.objects.new("Blob", ball)
    blob.location = (12.0, 0.0, 0.0)

    for obj in (label, blob):
        scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return [label, blob]


EXPECT = {
    "objects": 2,
    "properties": {
        "Label": {
            "units": "m",
            "properties.text.size": 2.0,
            "properties.text.extrude": 0.5,
            "properties.text.bevelDepth": 0.125,
        },
        "Blob": {
            "units": "m",
            "properties.metaball.location.x": 3.0,
            "properties.metaball.resolution": 0.125,
            "properties.metaball.renderResolution": 0.0625,
        },
    },
}
