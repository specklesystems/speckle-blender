from typing import Dict, List, Optional, cast

import bpy
from bpy.types import Mesh as BMesh
from bpy.types import MeshPolygon, Object
from mathutils import Matrix as MMatrix
from mathutils import Vector as MVector

from specklepy.objects.base import Base
from specklepy.objects.geometry.mesh import Mesh
from .utils import get_submesh_id, apply_cached_properties, extract_custom_properties


def mesh_to_speckle(
    blender_object: Object, data: bpy.types.Mesh, units_scale: float, units: str
) -> Base:
    """
    convert a Blender mesh object
    """
    meshes = mesh_to_speckle_meshes(blender_object, data, units_scale, units)
    return meshes


def _loop_colors(data: BMesh) -> Optional[List[int]]:
    """
    the mesh's render colour attribute as one packed ARGB int per face corner,
    or None when the mesh has no colour attribute
    """
    attributes = data.color_attributes
    index = attributes.render_color_index
    attribute = (
        attributes[index] if 0 <= index < len(attributes) else attributes.active_color
    )
    if attribute is None or attribute.domain not in ("POINT", "CORNER"):
        return None
    if len(attribute.data) == 0:
        return None

    import numpy as np

    rgba = np.empty(len(attribute.data) * 4, dtype=np.float32)
    attribute.data.foreach_get("color_srgb", rgba)
    channels = np.clip(np.rint(rgba.reshape(-1, 4) * 255.0), 0, 255).astype(np.uint32)
    packed = (
        (channels[:, 3] << 24)
        | (channels[:, 0] << 16)
        | (channels[:, 1] << 8)
        | channels[:, 2]
    ).view(np.int32)

    if attribute.domain == "POINT":
        vertex_of_loop = np.empty(len(data.loops), dtype=np.int32)
        data.loops.foreach_get("vertex_index", vertex_of_loop)
        packed = packed[vertex_of_loop]
    return packed.tolist()


def mesh_to_speckle_meshes(
    blender_object: Object, data: bpy.types.Mesh, units_scale: float, units: str
) -> List[Mesh]:
    """
    convert a Blender mesh to a list of Speckle meshes
    each face corner (loop) gets its own vertex
    """
    assert isinstance(data, BMesh), "Data must be a Blender mesh"
    assert units_scale > 0, "Units scale must be positive"

    submesh_data: Dict[int, List[MeshPolygon]] = {}
    for p in data.polygons:
        if p.material_index not in submesh_data:
            submesh_data[p.material_index] = []
        submesh_data[p.material_index].append(p)

    transform = cast(MMatrix, blender_object.matrix_world)
    normal_transform = transform.to_3x3().inverted().transposed()

    submeshes = []

    # extract custom properties once for all submeshes (shared mesh data)
    mesh_properties = extract_custom_properties(data)
    loop_colors = _loop_colors(data)

    # sort material indices to ensure consistent ordering
    for material_index in sorted(submesh_data.keys()):
        mesh_area = 0
        m_verts: List[float] = []
        m_faces: List[int] = []
        m_texcoords: List[float] = []
        m_normals: List[float] = []
        m_colors: List[int] = []

        vertex_counter = 0

        for face in submesh_data[material_index]:
            mesh_area += face.area

            loop_indices = face.loop_indices
            m_faces.append(len(loop_indices))

            for loop_index in loop_indices:
                loop = data.loops[loop_index]

                vertex = data.vertices[loop.vertex_index]
                transformed_vertex = transform @ vertex.co * units_scale

                m_verts.extend(
                    [transformed_vertex.x, transformed_vertex.y, transformed_vertex.z]
                )

                # get and transform the loop normal
                # try to get split normal, fallback to face normal if not available
                try:
                    if hasattr(loop, "normal") and len(loop.normal) > 0:
                        # Use split normal from loop
                        loop_normal = normal_transform @ loop.normal
                    else:
                        # Fallback to face normal
                        loop_normal = normal_transform @ face.normal
                except:  # noqa: E722
                    # Final fallback: use face normal
                    loop_normal = normal_transform @ face.normal

                loop_normal.normalize()
                m_normals.extend([loop_normal.x, loop_normal.y, loop_normal.z])

                # add UV coordinates if available
                if data.uv_layers.active:
                    uv_data = data.uv_layers.active.data[loop_index]
                    uv = cast(MVector, uv_data.uv)
                    m_texcoords.extend([uv.x, uv.y])

                if loop_colors is not None:
                    m_colors.append(loop_colors[loop_index])

                m_faces.append(vertex_counter)
                vertex_counter += 1

        speckle_mesh = Mesh(
            vertices=m_verts,
            faces=m_faces,
            colors=m_colors,
            textureCoordinates=m_texcoords,
            vertexNormals=m_normals,
            units=units,
        )

        if len(m_verts) > 0:
            speckle_mesh.area = mesh_area

        speckle_mesh.applicationId = get_submesh_id(blender_object, material_index)

        apply_cached_properties(speckle_mesh, mesh_properties)

        submeshes.append(speckle_mesh)

    return submeshes
