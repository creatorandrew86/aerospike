import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

from .altitude_performance import (
    generate_altitude_performance_graph,
    generate_altitude_performance_table,
)
from .performance_comparison import (
    generate_performance_comparison_graph,
    generate_performance_comparison_table,
)
from .graph_contour import graph_output
from .write_results_file import write_results


# Errors
def show_errors(ui):
    messagebox.showerror("Errors", "\n".join(ui.case["errors"]))



# Files
def save_results_file(ui):
    if not ui.case["results"].get("x"):
        messagebox.showerror("Error", "Run the program before saving the results.")
        return
    try:
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt", initialfile="Results.txt", filetypes=[("Text files", "*.txt")]
        )
        if not file_path:
            return
        write_results(ui.case, file_path)
        messagebox.showinfo("File Saved", "Results file successfully saved.")
    except Exception as error:
        messagebox.showerror("Error", f"An error occurred while saving the file: {error}")


def save_cfd_case_definition(ui):
    if not ui.case["results"].get("x"):
        messagebox.showerror("Error", "Run the program before saving the case definition.")
        return
    try:
        from cfd.write_cfd_case_definition_file import format_cfd_case_definition

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt", initialfile="cfd_case_definition.txt", filetypes=[("Text files", "*.txt")]
        )
        if not file_path:
            return
        Path(file_path).write_text(format_cfd_case_definition(ui.case), encoding="utf-8")
        messagebox.showinfo("File Saved", "CFD case definition file successfully saved.")
    except Exception as error:
        messagebox.showerror("Error", f"An error occurred while saving the case definition: {error}")


def save_mesh_file(ui):
    if not ui.case["results"].get("aerospike_type"):
        messagebox.showerror("Error", "Run a sized aerospike case before saving a CFD file.")
        return
    ui.get_inputs_on_gmsh_geometry()
    mesh_type = tk.StringVar()
    mesh_path = filedialog.asksaveasfilename(
        initialfile="mesh",
        filetypes=[(".msh", "*.msh"), (".su2", "*.su2"), (".cgns", "*.cgns"), (".vtk", "*.vtk")],
        typevariable=mesh_type,
    )
    if not mesh_path:
        return
    mesh_format = (Path(mesh_path).suffix or mesh_type.get()).lower()
    if mesh_format not in {".msh", ".su2", ".cgns", ".vtk"}:
        messagebox.showerror("Error", "Choose a mesh extension: .msh, .su2, .cgns, or .vtk.")
        return
    path = Path(mesh_path)
    if path.suffix.lower() != mesh_format:
        path = path.with_suffix(mesh_format)

    from tempfile import TemporaryDirectory
    from cfd.geometry.write_gmsh_geometry_file import generate_geometry_file
    from cfd.mesh_quality import compute_gmsh_mesh_quality
    from ui import layout

    def write_mesh():
        try:
            import gmsh
        except ImportError as error:
            raise RuntimeError("Gmsh is required to generate mesh files.") from error

        with TemporaryDirectory() as directory:
            geo_path = Path(directory) / "geometry.geo"
            geo_path.write_text(generate_geometry_file(ui.case), encoding="utf-8")

            quality = None
            gmsh.initialize(interruptible=False)
            try:
                gmsh.open(str(geo_path))
                gmsh.model.mesh.generate(2)
                gmsh.write(str(path))
                quality = compute_gmsh_mesh_quality()
            finally:
                gmsh.finalize()

        ui.case.setdefault("cfd", {})["mesh_quality"] = quality

    def done(_):
        layout.build_mesh_quality_frame(ui)
        messagebox.showinfo("Mesh Saved", "Mesh successfully saved.")

    layout.run_with_loading_circle(ui, "mesh_loading_circle", write_mesh, done)


def show_mesh_quality(ui):
    if not ui.case["results"].get("aerospike_type"):
        messagebox.showerror("Error", "Run a sized aerospike case before checking mesh quality.")
        return
    from ui import layout

    if not (ui.case.get("cfd") or {}).get("mesh_quality"):
        messagebox.showinfo("Mesh Quality", "No mesh has been generated for the current case yet. Export a mesh first.")
        return
    layout.show_mesh_quality_table(ui)


def save_gmsh_geometry_file(ui):
    if not ui.case["results"].get("aerospike_type"):
        messagebox.showerror("Error", "Run a sized aerospike case before saving a CFD file.")
        return
    ui.get_inputs_on_gmsh_geometry()
    geo_path = filedialog.asksaveasfilename(
        defaultextension=".geo", initialfile="geometry.geo", filetypes=[("Gmsh Geometry", "*.geo")]
    )
    if not geo_path:
        return
    try:
        from cfd.geometry.write_gmsh_geometry_file import generate_geometry_file

        Path(geo_path).write_text(generate_geometry_file(ui.case), encoding="utf-8")
        messagebox.showinfo("Geometry Saved", "Gmsh geometry file successfully saved.")
    except Exception as error:
        messagebox.showerror("Error", f"An error occurred while saving the geometry: {error}")
