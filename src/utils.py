from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.IFSelect import IFSelect_RetDone
from OCC.Core.gp import gp_Trsf, gp_Ax1, gp_Pnt, gp_Dir
from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_Transform

import numpy as np

def load_step(filepath):
    """Load a STEP file and return the root shape."""
    reader = STEPControl_Reader()
    status = reader.ReadFile(filepath)
    if status != IFSelect_RetDone:
        raise RuntimeError(f"❌ Failed to load STEP file: {filepath}")
    reader.TransferRoots()
    return reader.OneShape()

def get_accessible_mesh(result):
    accessible_indices = np.where( result['accessible'] > 0.5)[0]
    accessible_mesh = result.extract_points(accessible_indices, adjacent_cells=True)    
    accessible_mesh = accessible_mesh.extract_surface(algorithm='dataset_surface')
    return accessible_mesh

def generate_triangle_samples(A, B, C, n=10):
    """
    Generate uniformly distributed sample points
    inside a triangle using barycentric coordinates.

    n controls the sampling density along each edge.

    Number of samples = (n+1)*(n+2)/2
    """

    samples = []

    for i in range(n + 1):
        for j in range(n + 1 - i):

            u = i / n if n > 0 else 0
            v = j / n if n > 0 else 0
            w = 1.0 - u - v

            P = u * A + v * B + w * C

            samples.append(P)

    return np.asarray(samples)

def generate_adaptive_triangle_samples(A, B, C, max_spacing):
    """
    Generate barycentric samples with approximately
    max_spacing distance between neighboring samples.

    max_spacing and coordinates must use the same units.
    """

    edge_lengths = [
        np.linalg.norm(B - A),
        np.linalg.norm(C - B),
        np.linalg.norm(A - C)
    ]

    max_edge = max(edge_lengths)

    n = max(1, int(np.ceil(max_edge / max_spacing)))

    return generate_triangle_samples(A, B, C, n)

def calc_mesh(mesh):
    areas = mesh.compute_cell_sizes(
        length=False,
        area=True,
        volume=False
    )

    accessible_area = areas.cell_data['Area'][
        mesh.cell_data['accessible'] == 1
    ].sum()

    total_area = areas.cell_data['Area'].sum()

    print("Accessible area:", accessible_area)
    print("Total area:", total_area)
    print("Accessible percentage:",
        100 * accessible_area / total_area)  

def rotate_step_shape(shape, angles, rotation_order, center_point=None):
    """Rotate STEP shape to match PyVista rotation."""
    from OCC.Core.gp import gp_Trsf, gp_Ax1, gp_Pnt, gp_Dir, gp_Vec
    from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_Transform
    
    # Use provided center or default to origin
    if center_point is None:
        center = gp_Pnt(0, 0, 0)
    else:
        center = gp_Pnt(center_point[0], center_point[1], center_point[2])
    
    # Initialize transformations
    final_transform = gp_Trsf()  # Identity by default
    
    for axis in rotation_order:
        angle_rad = angles[axis] * 3.14159 / 180.0
        
        # Translation to origin
        to_origin = gp_Trsf()
        # to_origin.SetTranslation(gp_Vec(-center.X(), -center.Y(), -center.Z()))
        to_origin.SetTranslation(gp_Vec(-center.X(), -center.Y(), -center.Z()))
        
        # Rotation
        rotation = gp_Trsf()
        if axis == 'X':
            rotation.SetRotation(gp_Ax1(gp_Pnt(0,0,0), gp_Dir(1,0,0)), angle_rad)
        elif axis == 'Y':
            rotation.SetRotation(gp_Ax1(gp_Pnt(0,0,0), gp_Dir(0,1,0)), angle_rad)
        elif axis == 'Z':
            rotation.SetRotation(gp_Ax1(gp_Pnt(0,0,0), gp_Dir(0,0,1)), angle_rad)
        
        # Translation back
        from_origin = gp_Trsf()
        from_origin.SetTranslation(gp_Vec(center.X(), center.Y(), center.Z()))
        
        # Combine: final_transform = from_origin * rotation * to_origin * final_transform
        # Note: Order of multiplication matters!
        temp = gp_Trsf()
        temp.Multiply(to_origin)
        temp.Multiply(rotation)
        temp.Multiply(from_origin)
        
        # Apply to final transform
        final_transform = temp.Multiplied(final_transform)
    
    # Apply transformation
    transformer = BRepBuilderAPI_Transform(shape, final_transform, True)
    transformer.Build()
    return transformer.Shape()

def check_model_units(mesh_path):
    mesh = o3d.io.read_triangle_mesh(mesh_path)

    vertices = np.asarray(mesh.vertices)

    min_bounds = vertices.min(axis=0)
    max_bounds = vertices.max(axis=0)

    dimensions = max_bounds - min_bounds

    print("Bounding box dimensions:", dimensions)
    print("Maximum dimension:", dimensions.max())

def check_normals_orientation(mesh_path):
    mesh = o3d.io.read_triangle_mesh(mesh_path)

    mesh.compute_triangle_normals()

    centers = np.asarray(mesh.triangles).mean(axis=1)
    normals = np.asarray(mesh.triangle_normals)

    lines = []

    for i in range(0, len(centers), 100):
        lines.append([centers[i], centers[i] + normals[i] * 100])

    line_points = np.array(lines).reshape(-1, 3)

    line_set = o3d.geometry.LineSet()
    line_set.points = o3d.utility.Vector3dVector(line_points)

    line_set.lines = o3d.utility.Vector2iVector(
        [[2*i, 2*i+1] for i in range(len(lines))]
    )

    o3d.visualization.draw_geometries([mesh, line_set])

if __name__ == "__main__":
    mesh_path = "D:/Projects/light/objects/T.obj"
    check_model_units(mesh_path)
    check_normals_orientation(mesh_path)