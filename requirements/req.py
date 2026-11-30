import open3d as o3d
import numpy as np

def validate_aircraft_mesh(mesh_path):

    mesh = o3d.io.read_triangle_mesh(mesh_path)

    if mesh.is_empty():
        raise ValueError("Mesh is empty or failed to load")

    vertices = np.asarray(mesh.vertices)
    triangles = np.asarray(mesh.triangles)

    # Basic geometry
    dimensions = vertices.max(axis=0) - vertices.min(axis=0)

    # Triangle geometry
    tri = vertices[triangles]

    A = tri[:, 0]
    B = tri[:, 1]
    C = tri[:, 2]

    edge_lengths = np.stack([
        np.linalg.norm(B - A, axis=1),
        np.linalg.norm(C - B, axis=1),
        np.linalg.norm(A - C, axis=1)
    ], axis=1)

    cross = np.cross(B - A, C - A)

    areas = 0.5 * np.linalg.norm(cross, axis=1)

    # Degenerate triangles
    degenerate = areas < 1e-12

    # Triangle aspect ratio
    aspect = (
        edge_lengths.max(axis=1) /
        np.maximum(edge_lengths.min(axis=1), 1e-12)
    )

    # Topology
    watertight = mesh.is_watertight()
    edge_manifold = mesh.is_edge_manifold()
    vertex_manifold = mesh.is_vertex_manifold()
    orientable = mesh.is_orientable()
    self_intersecting = mesh.is_self_intersecting()

    # Connected components
    triangle_clusters, cluster_n_triangles, _ = (
        mesh.cluster_connected_triangles()
    )

    # Report
    report = {
        "vertices": len(vertices),
        "triangles": len(triangles),

        "dimensions": dimensions,

        "max_edge": edge_lengths.max(),
        "mean_edge": edge_lengths.mean(),
        "p95_edge": np.percentile(edge_lengths, 95),

        "max_aspect_ratio": aspect.max(),
        "p95_aspect_ratio": np.percentile(aspect, 95),

        "degenerate_triangles": int(np.sum(degenerate)),

        "watertight": watertight,
        "edge_manifold": edge_manifold,
        "vertex_manifold": vertex_manifold,
        "orientable": orientable,
        "self_intersecting": self_intersecting,

        "connected_components": len(cluster_n_triangles),
        "component_triangle_counts": np.asarray(
            cluster_n_triangles
        )
    }

    print("\n===== AIRCRAFT MESH VALIDATION =====")

    for key, value in report.items():
        print(f"{key}: {value}")

    return mesh, report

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
    mesh, report = validate_aircraft_mesh(mesh_path)
    check_model_units(mesh_path)
    check_normals_orientation(mesh_path)    