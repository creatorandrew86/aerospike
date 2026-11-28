"""Mesh sizing defaults and Gmsh transfinite-curve helpers."""

from math import cosh, floor, log, sinh, sqrt, tanh


DEFAULT_FARFIELD_CELL_NUMBER = 55
DEFAULT_COWL_CELL_SIZE = 0.028
DEFAULT_INLET_CELL_NUMBER = 130
DEFAULT_THRUSTER_BL_CELL_NUMBER = 250
DEFAULT_SPIKE_BL_CELL_NUMBER = 1450


def density_factors(grid_density=1.0, bl_mesh_density=1.0):
    """Return per-region mesh sizing factors from Grid Density and BL Mesh Density."""
    s = float(grid_density) ** (2.0 / 3.0)
    bl = s * float(bl_mesh_density)
    return {
        "farfield": s,
        "cowl": s,
        "inlet": s,
        "thruster": bl,
        "spike": bl,
    }


def _solve_u_over_sinh_u(target_ratio):
    lo, hi = 0.0, 1.0
    while hi < 700.0 and hi / sinh(hi) > target_ratio:
        hi *= 2.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if mid == lo or mid == hi:
            break
        if mid / sinh(mid) > target_ratio:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# Solve BL Cells and Progression Ratio along thickness
def bl_cells_and_progression(length, first_cell, cells=None):
    r_max = 1.25
    target = length / first_cell
    if cells is None:
        if target <= 3.0:
            return 3, 1.0
        n = max(3, floor(log(1.0 + target * (r_max - 1.0)) / log(r_max)) + 1)
        while (r_max ** n - 1.0) / (r_max - 1.0) <= target:
            n += 1
    else:
        n = max(3, int(cells))
    if target <= n:
        return n, 1.0
    lo, hi = 1.0, r_max
    if cells is not None and (hi ** n - 1.0) / (hi - 1.0) < target:
        return n, hi
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if mid == lo or mid == hi:
            break
        if (mid ** n - 1.0) / (mid - 1.0) < target:
            lo = mid
        else:
            hi = mid
    return n, lo


def bl_end_first_cell(u_arc, thicknesses, req_first_cells, start_first_cell):
    # ponytail: single spike block with 2 progressions; split Surface 101 into 2+ blocks only if extreme high-eps tip AR hurts solver convergence.
    if len(u_arc) < 2:
        return start_first_cell
    t0, t1 = thicknesses[0], thicknesses[-1]
    t_sum = t0 + t1
    if t_sum <= 0:
        return start_first_cell
    dy1_end = req_first_cells[-1]
    for u, t, dy1_req in zip(u_arc[1:], thicknesses[1:], req_first_cells[1:]):
        if u <= 1e-9:
            continue
        b = (t - ((1.0 - u) * t0 + u * t1)) / t_sum
        a0, a1 = (1.0 - u) + b, u + b
        if a1 > 1e-12:
            dy1_end = min(dy1_end, (dy1_req - a0 * start_first_cell) / a1)
    return max(min(start_first_cell, req_first_cells[-1]), dy1_end)


# 1D Transfinite Beta meshing with given start and end point mesh size, and max progression ratio
def beta(curves, length, h0, h1, r0, min_cells=10):
    if abs(h0 - h1) <= 1e-9 * max(h0, h1):
        return transfinite(curves, max(min_cells, round(length / h1)), "Progression", 1.0)
    coef = 1.0 / sqrt(1.0 - min(h0, h1) / max(h0, h1))
    a = (coef + 1.0) / (coef - 1.0)
    mean_h = 2.0 * h1 / (coef * log(a)) if h0 < h1 else h1 * (0.5 + (a - 1.0 / a) / (4.0 * log(a)))
    cells = max(min_cells, round(length / mean_h), round(log(a) / abs(log(r0))))
    return transfinite(curves, cells, "Beta", coef)


# 1D Transfinite Beta meshing with given start point and number of points
def beta_fixed_n(curves, length, h_start, cells):
    mean_h = length / cells
    if h_start >= mean_h:
        return transfinite(curves, cells, "Progression", 1.0), mean_h
    u = _solve_u_over_sinh_u(h_start / mean_h)
    coef = 1.0 / tanh(0.5 * u)
    h_end = h_start * cosh(0.5 * u) ** 2
    return transfinite(curves, cells, "Beta", coef), h_end


def transfinite(curves, cells, method, value):
    point_count = cells + 1
    precision = ".12g" if method == "Beta" else ".8g"
    return f"Transfinite Curve {{{curves}}} = {point_count} Using {method} {value:{precision}};"
