#!/usr/bin/env python3
"""Deterministic glTF 2.0 Binary (.glb) Generator for PROJECT: ZOIRIS — THE LIVING DROP.

Generates three production-optimized, articulated 3D binary .glb assets with zero external
Python dependencies (pure Python 3 stdlib: math, struct, json, zlib):
  1. public/assets/models/zoiris-living-drop.glb
     - High-resolution sculpted translucent aqua water-drop mascot with PBR water transmission
       (KHR_materials_transmission, KHR_materials_ior=1.333, KHR_materials_volume, clearcoat),
       glowing inner caustic core, suspended internal micro-bubbles, procedural 128x128 embedded
       PNG sapphire-aqua radial iris texture, blinking translucent eyelids, brows, normal & excited
       smiles, blush cheeks, articulated left/right liquid arms + cupped hands, and 6 orbiting drops.
  2. public/assets/models/zoiris-spray-bottle.glb
     - Frosted-crystal miniature cleaning spray bottle with inner aqua liquid, dip tube, indigo
       collar, ergonomic sprayer head, NozzleTip emitter marker, hinged SprayTrigger, curved white
       product label, and the REAL public/images/zoiris-logo.png embedded verbatim as a PNG decal.
  3. public/assets/models/zoiris-squeegee.glb
     - Ergonomic navy/violet handle, brushed chrome T-bar channel, glowing translucent aqua
       silicone wiper blade, plus BladeLeft & BladeRight world-space projection marker nodes.
"""

import json
import math
import os
import struct
import zlib

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(REPO, "public", "assets", "models")
LOGO_PATH = os.path.join(REPO, "public", "images", "zoiris-logo.png")


# ---------------------------------------------------------------------------
# Pure-Python Minimal PNG Encoder (for procedural 128x128 sapphire iris texture)
# ---------------------------------------------------------------------------
def _png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def encode_rgba_png(width: int, height: int, pixels_rgba: bytearray) -> bytes:
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        raw.extend(pixels_rgba[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def make_sapphire_iris_png(size: int = 128) -> bytes:
    """Render a studio-grade Pixar/cinematic sapphire-to-electric-aqua eye iris texture."""
    buf = bytearray(size * size * 4)
    cx = (size - 1) * 0.5
    cy = (size - 1) * 0.5
    for y in range(size):
        ny = (y - cy) / (size * 0.5)  # -1 (top) to +1 (bottom)
        for x in range(size):
            nx = (x - cx) / (size * 0.5)
            r = math.hypot(nx, ny)
            ang = math.atan2(ny, nx)
            # Subtle organic radial iris fibers
            fiber = 0.5 + 0.5 * math.sin(ang * 24.0 + math.sin(ang * 7.0) * 1.4)
            fiber2 = 0.5 + 0.5 * math.cos(ang * 38.0 - r * 5.0)
            fi = 0.65 * fiber + 0.35 * fiber2

            if r > 0.86:
                # Deep midnight-sapphire outer sclera/rim wrap
                R, G, B = 10, 20, 52
            elif r > 0.76:
                # Crisp dark limbal ring framing the iris
                t = (r - 0.76) / 0.10
                R = int(14 * (1 - t) + 10 * t)
                G = int(34 * (1 - t) + 20 * t)
                B = int(92 * (1 - t) + 52 * t)
            elif r > 0.38:
                # Rich sapphire -> luminous electric aqua lower crescent gradient
                t = (r - 0.38) / 0.38  # 0 near pupil, 1 near limbal ring
                # Lower-half luminescent bounce (classic animated eye appeal!)
                lower_glow = max(0.0, min(1.0, (ny + 0.15) * 1.05)) ** 1.35
                base_r = 16 + 44 * lower_glow + 20 * fi * (1.0 - t * 0.5)
                base_g = 96 + 132 * lower_glow + 32 * fi * (1.0 - t * 0.4)
                base_b = 186 + 64 * lower_glow + 18 * fi
                # Deepen slightly toward upper eyelid shadow
                upper_shadow = 1.0 - 0.42 * max(0.0, -ny)
                R = int(max(0, min(255, base_r * upper_shadow * (1.0 - 0.32 * t))))
                G = int(max(0, min(255, base_g * upper_shadow * (1.0 - 0.25 * t))))
                B = int(max(0, min(255, base_b * upper_shadow * (1.0 - 0.18 * t))))
            else:
                # Glossy deep midnight-black pupil with soft feathered edge
                t = max(0.0, min(1.0, (r - 0.32) / 0.06))
                R = int(6 * (1 - t) + 16 * t)
                G = int(10 * (1 - t) + 74 * t)
                B = int(26 * (1 - t) + 158 * t)

            # Baked crisp primary & secondary studio catchlight reflections (always crisp!)
            d1 = math.hypot((nx + 0.26) * 1.15, (ny + 0.30) * 1.05)
            d2 = math.hypot(nx - 0.24, ny - 0.26)
            if d1 < 0.21:
                a = max(0.0, min(1.0, (0.21 - d1) / 0.055))
                R = int(R * (1 - a) + 255 * a)
                G = int(G * (1 - a) + 255 * a)
                B = int(B * (1 - a) + 255 * a)
            elif d2 < 0.095:
                a = max(0.0, min(1.0, (0.095 - d2) / 0.035)) * 0.88
                R = int(R * (1 - a) + 224 * a)
                G = int(G * (1 - a) + 248 * a)
                B = int(B * (1 - a) + 255 * a)

            idx = (y * size + x) * 4
            buf[idx] = R
            buf[idx + 1] = G
            buf[idx + 2] = B
            buf[idx + 3] = 255
    return encode_rgba_png(size, size, buf)


# ---------------------------------------------------------------------------
# Vector Math & Parametric Mesh Primitives
# ---------------------------------------------------------------------------
def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_norm(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return (v[0] / l, v[1] / l, v[2] / l) if l > 1e-9 else (0.0, 1.0, 0.0)


def compute_smooth_normals(positions, indices):
    acc = [[0.0, 0.0, 0.0] for _ in range(len(positions))]
    for i in range(0, len(indices), 3):
        i0, i1, i2 = indices[i], indices[i + 1], indices[i + 2]
        p0, p1, p2 = positions[i0], positions[i1], positions[i2]
        fn = v_cross(v_sub(p1, p0), v_sub(p2, p0))
        for idx in (i0, i1, i2):
            acc[idx][0] += fn[0]
            acc[idx][1] += fn[1]
            acc[idx][2] += fn[2]
    return [v_norm(n) for n in acc]


def mesh_lathe(profile_fn, seg_u=48, seg_v=36, closed_poles=True):
    """Build a smooth surface of revolution from profile_fn(v in [0,1]) -> (r, y, dx, dz, cheek_z)."""
    positions = []
    uvs = []
    indices = []

    for iv in range(seg_v + 1):
        v = iv / seg_v
        out = profile_fn(v)
        r = out[0]
        y = out[1]
        dx = out[2] if len(out) > 2 else 0.0
        dz = out[3] if len(out) > 3 else 0.0
        cheek = out[4] if len(out) > 4 else 0.0
        if closed_poles and (iv == 0 or iv == seg_v):
            r = max(r, 1e-4)
        for iu in range(seg_u + 1):
            u = iu / seg_u
            phi = u * 2.0 * math.pi
            sp = math.sin(phi)
            cp = math.cos(phi)
            # Optional gentle cheek plumpness toward +Z
            rad = r * (1.0 + cheek * max(0.0, cp) ** 2)
            x = rad * sp + dx
            z = rad * cp + dz
            positions.append((x, y, z))
            uvs.append((u, 1.0 - v))

    stride = seg_u + 1
    for iv in range(seg_v):
        for iu in range(seg_u):
            a = iv * stride + iu
            b = a + 1
            c = (iv + 1) * stride + iu
            d = c + 1
            # CCW outward winding when phi increases around +Y from +Z toward +X
            indices.extend([a, b, d, a, d, c])

    normals = compute_smooth_normals(positions, indices)
    # Weld seam normals along u=0 and u=1 for seamless specular reflections
    for iv in range(seg_v + 1):
        i0 = iv * stride
        i1 = iv * stride + seg_u
        avg = v_norm(v_add(normals[i0], normals[i1]))
        normals[i0] = avg
        normals[i1] = avg
    return positions, normals, uvs, indices


def mesh_ellipsoid(rx, ry, rz, seg_u=28, seg_v=18, front_planar_uv=False):
    positions = []
    normals = []
    uvs = []
    indices = []

    for iv in range(seg_v + 1):
        v = iv / seg_v
        theta = v * math.pi  # 0 at +Y pole, pi at -Y pole
        st = math.sin(theta)
        ct = math.cos(theta)
        for iu in range(seg_u + 1):
            u = iu / seg_u
            phi = u * 2.0 * math.pi
            sp = math.sin(phi)
            cp = math.cos(phi)
            px = rx * st * sp
            py = ry * ct
            pz = rz * st * cp
            nx = (st * sp) / max(rx, 1e-6)
            ny = ct / max(ry, 1e-6)
            nz = (st * cp) / max(rz, 1e-6)
            positions.append((px, py, pz))
            normals.append(v_norm((nx, ny, nz)))
            if front_planar_uv:
                # Map +Z hemisphere cleanly to [0,1]x[0,1] iris texture
                iu_p = 0.5 + 0.5 * (px / max(rx, 1e-6)) * 1.06
                iv_p = 0.5 - 0.5 * (py / max(ry, 1e-6)) * 1.06
                uvs.append((max(0.01, min(0.99, iu_p)), max(0.01, min(0.99, iv_p))))
            else:
                uvs.append((u, v))

    stride = seg_u + 1
    for iv in range(seg_v):
        for iu in range(seg_u):
            a = iv * stride + iu
            b = a + 1
            c = (iv + 1) * stride + iu
            d = c + 1
            # theta goes +Y -> -Y, phi goes +Z -> +X: (a, c, d) and (a, d, b) face outward
            indices.extend([a, c, d, a, d, b])

    return positions, normals, uvs, indices


def mesh_tube(points, radii, seg_r=16, cap_ends=True):
    """Build a smooth organic 3D tube along a polyline of (x,y,z) points with per-ring radii."""
    n = len(points)
    tangents = []
    for i in range(n):
        if i == 0:
            t = v_norm(v_sub(points[1], points[0]))
        elif i == n - 1:
            t = v_norm(v_sub(points[-1], points[-2]))
        else:
            t = v_norm(v_sub(points[i + 1], points[i - 1]))
        tangents.append(t)

    # Parallel-transport frames so tubes never twist
    t0 = tangents[0]
    ref = (0.0, 0.0, 1.0) if abs(t0[2]) < 0.85 else (1.0, 0.0, 0.0)
    b0 = v_norm(v_cross(t0, ref))
    n0 = v_norm(v_cross(b0, t0))
    frames = [(n0, b0)]
    for i in range(1, n):
        ti = tangents[i]
        prev_n, _ = frames[-1]
        # Project previous normal perpendicular to new tangent
        dot = prev_n[0] * ti[0] + prev_n[1] * ti[1] + prev_n[2] * ti[2]
        nn = v_norm((prev_n[0] - dot * ti[0], prev_n[1] - dot * ti[1], prev_n[2] - dot * ti[2]))
        bb = v_norm(v_cross(ti, nn))
        frames.append((nn, bb))

    positions = []
    uvs = []
    indices = []

    rings = []
    if cap_ends:
        # Rounded dome start cap
        p_start = v_add(points[0], v_mul(tangents[0], -radii[0] * 0.72))
        rings.append((p_start, radii[0] * 0.05, frames[0], 0.0))
        rings.append((v_add(points[0], v_mul(tangents[0], -radii[0] * 0.35)), radii[0] * 0.78, frames[0], 0.03))
    for i in range(n):
        rings.append((points[i], radii[i], frames[i], i / max(1, n - 1)))
    if cap_ends:
        p_mid = v_add(points[-1], v_mul(tangents[-1], radii[-1] * 0.42))
        p_end = v_add(points[-1], v_mul(tangents[-1], radii[-1] * 0.82))
        rings.append((p_mid, radii[-1] * 0.76, frames[-1], 0.97))
        rings.append((p_end, radii[-1] * 0.05, frames[-1], 1.0))

    for ri, (pt, rad, (fn, fb), tv) in enumerate(rings):
        for iu in range(seg_r + 1):
            u = iu / seg_r
            ang = u * 2.0 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            off = v_add(v_mul(fn, ca * rad), v_mul(fb, sa * rad))
            positions.append(v_add(pt, off))
            uvs.append((u, tv))

    stride = seg_r + 1
    for ri in range(len(rings) - 1):
        for iu in range(seg_r):
            a = ri * stride + iu
            b = a + 1
            c = (ri + 1) * stride + iu
            d = c + 1
            indices.extend([a, b, d, a, d, c])

    normals = compute_smooth_normals(positions, indices)
    # Weld seam normals along u=0 and u=seg_r
    for ri in range(len(rings)):
        i0 = ri * stride
        i1 = ri * stride + seg_r
        avg = v_norm(v_add(normals[i0], normals[i1]))
        normals[i0] = avg
        normals[i1] = avg
    return positions, normals, uvs, indices


def mesh_curved_patch(radius, y_min, y_max, half_angle_rad, seg_u=28, seg_v=10, radius_fn=None):
    """Build a front-facing (+Z) cylindrical/sculpted decal patch with exact upright [0,1]x[0,1] UVs."""
    positions = []
    normals = []
    uvs = []
    indices = []

    for iv in range(seg_v + 1):
        v = iv / seg_v  # 0 at top (y_max), 1 at bottom (y_min) -> PNG y=0 is top!
        y = y_max * (1.0 - v) + y_min * v
        r = radius_fn(y) if radius_fn else radius
        for iu in range(seg_u + 1):
            u = iu / seg_u  # 0 at left (-half_angle), 1 at right (+half_angle)
            phi = -half_angle_rad + u * (2.0 * half_angle_rad)
            sp, cp = math.sin(phi), math.cos(phi)
            positions.append((r * sp, y, r * cp))
            normals.append((sp, 0.0, cp))
            uvs.append((u, v))

    stride = seg_u + 1
    for iv in range(seg_v):
        for iu in range(seg_u):
            a = iv * stride + iu
            b = a + 1
            c = (iv + 1) * stride + iu
            d = c + 1
            # Facing +Z: u goes left->right (+X), v goes top->bottom (-Y) => (a, c, d), (a, d, b)
            indices.extend([a, c, d, a, d, b])

    return positions, normals, uvs, indices


def mesh_box(wx, hy, dz, cx=0.0, cy=0.0, cz=0.0):
    hx, hy2, hz = wx * 0.5, hy * 0.5, dz * 0.5
    faces = [
        # +Z
        ((0, 0, 1), [(-hx, -hy2, hz), (hx, -hy2, hz), (hx, hy2, hz), (-hx, hy2, hz)]),
        # -Z
        ((0, 0, -1), [(hx, -hy2, -hz), (-hx, -hy2, -hz), (-hx, hy2, -hz), (hx, hy2, -hz)]),
        # +X
        ((1, 0, 0), [(hx, -hy2, hz), (hx, -hy2, -hz), (hx, hy2, -hz), (hx, hy2, hz)]),
        # -X
        ((-1, 0, 0), [(-hx, -hy2, -hz), (-hx, -hy2, hz), (-hx, hy2, hz), (-hx, hy2, -hz)]),
        # +Y
        ((0, 1, 0), [(-hx, hy2, hz), (hx, hy2, hz), (hx, hy2, -hz), (-hx, hy2, -hz)]),
        # -Y
        ((0, -1, 0), [(-hx, -hy2, -hz), (hx, -hy2, -hz), (hx, -hy2, hz), (-hx, -hy2, hz)]),
    ]
    positions, normals, uvs, indices = [], [], [], []
    for n, verts in faces:
        base = len(positions)
        for v in verts:
            positions.append((v[0] + cx, v[1] + cy, v[2] + cz))
            normals.append(n)
        uvs.extend([(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)])
        indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    return positions, normals, uvs, indices


def mesh_beveled_blade(width, height, thick_base, thick_tip, cy=0.0):
    """Sleek tapered silicone squeegee blade along X, tapering upward to a fine crisp edge."""
    hw = width * 0.5
    tb = thick_base * 0.5
    tt = thick_tip * 0.5
    y0 = cy
    y1 = cy + height
    # 8 corners of tapered trapezoidal prism
    pts = [
        (-hw, y0, tb), (hw, y0, tb), (hw, y1, tt), (-hw, y1, tt),       # front +Z
        (hw, y0, -tb), (-hw, y0, -tb), (-hw, y1, -tt), (hw, y1, -tt),   # back -Z
    ]
    quads = [
        (pts[0], pts[1], pts[2], pts[3]),  # front
        (pts[4], pts[5], pts[6], pts[7]),  # back
        (pts[3], pts[2], pts[7], pts[6]),  # top edge
        (pts[5], pts[4], pts[1], pts[0]),  # bottom
        (pts[1], pts[4], pts[7], pts[2]),  # right cap
        (pts[5], pts[0], pts[3], pts[6]),  # left cap
    ]
    positions, normals, uvs, indices = [], [], [], []
    for q in quads:
        base = len(positions)
        n = v_norm(v_cross(v_sub(q[1], q[0]), v_sub(q[2], q[0])))
        for p in q:
            positions.append(p)
            normals.append(n)
        uvs.extend([(0, 1), (1, 1), (1, 0), (0, 0)])
        indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    return positions, normals, uvs, indices


def euler_xyz_to_quat(rx, ry, rz):
    cx, sx = math.cos(rx * 0.5), math.sin(rx * 0.5)
    cy, sy = math.cos(ry * 0.5), math.sin(ry * 0.5)
    cz, sz = math.cos(rz * 0.5), math.sin(rz * 0.5)
    return [
        round(sx * cy * cz + cx * sy * sz, 6),
        round(cx * sy * cz - sx * cy * sz, 6),
        round(cx * cy * sz + sx * sy * cz, 6),
        round(cx * cy * cz - sx * sy * sz, 6),
    ]


# ---------------------------------------------------------------------------
# Spec-Compliant glTF 2.0 Binary (.glb) Builder
# ---------------------------------------------------------------------------
class GLBBuilder:
    def __init__(self, generator_name="Zoiris Living Drop 3D Pipeline v1.0"):
        self.bin = bytearray()
        self.buffer_views = []
        self.accessors = []
        self.images = []
        self.samplers = []
        self.textures = []
        self.materials = []
        self.meshes = []
        self.nodes = []
        self.extensions_used = set()
        self.generator = generator_name

    def _pad4(self):
        rem = len(self.bin) % 4
        if rem:
            self.bin.extend(b"\x00" * (4 - rem))

    def add_buffer_view(self, data: bytes, target=None) -> int:
        self._pad4()
        offset = len(self.bin)
        self.bin.extend(data)
        bv = {"buffer": 0, "byteOffset": offset, "byteLength": len(data)}
        if target is not None:
            bv["target"] = target
        idx = len(self.buffer_views)
        self.buffer_views.append(bv)
        return idx

    def add_texture_png(self, png_bytes: bytes, name: str, clamp=True) -> int:
        bv_idx = self.add_buffer_view(png_bytes)
        img_idx = len(self.images)
        self.images.append({"bufferView": bv_idx, "mimeType": "image/png", "name": name})
        if not self.samplers:
            self.samplers.append({"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071})
            self.samplers.append({"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497})
        tex_idx = len(self.textures)
        self.textures.append({"sampler": 0 if clamp else 1, "source": img_idx, "name": name})
        return tex_idx

    def add_material(self, mat_dict: dict) -> int:
        for ext in mat_dict.get("extensions", {}).keys():
            self.extensions_used.add(ext)
        idx = len(self.materials)
        self.materials.append(mat_dict)
        return idx

    def add_mesh(self, name: str, positions, normals, uvs, indices, material_idx: int) -> int:
        # Pack FLOAT32 VEC3 positions
        pos_bytes = bytearray()
        mins = [1e9, 1e9, 1e9]
        maxs = [-1e9, -1e9, -1e9]
        for x, y, z in positions:
            pos_bytes.extend(struct.pack("<fff", x, y, z))
            if x < mins[0]: mins[0] = x
            if y < mins[1]: mins[1] = y
            if z < mins[2]: mins[2] = z
            if x > maxs[0]: maxs[0] = x
            if y > maxs[1]: maxs[1] = y
            if z > maxs[2]: maxs[2] = z

        norm_bytes = bytearray()
        for nx, ny, nz in normals:
            norm_bytes.extend(struct.pack("<fff", nx, ny, nz))

        uv_bytes = bytearray()
        for u, v in uvs:
            uv_bytes.extend(struct.pack("<ff", u, v))

        use_u32 = len(positions) > 65535
        idx_bytes = bytearray()
        fmt = "<I" if use_u32 else "<H"
        for i in indices:
            idx_bytes.extend(struct.pack(fmt, i))

        bv_pos = self.add_buffer_view(bytes(pos_bytes), target=34962)
        bv_nrm = self.add_buffer_view(bytes(norm_bytes), target=34962)
        bv_uv = self.add_buffer_view(bytes(uv_bytes), target=34962)
        bv_idx = self.add_buffer_view(bytes(idx_bytes), target=34963)

        acc_pos = len(self.accessors)
        self.accessors.append({
            "bufferView": bv_pos, "componentType": 5126, "count": len(positions),
            "type": "VEC3", "min": [round(m, 6) for m in mins], "max": [round(m, 6) for m in maxs],
        })
        acc_nrm = len(self.accessors)
        self.accessors.append({
            "bufferView": bv_nrm, "componentType": 5126, "count": len(normals), "type": "VEC3",
        })
        acc_uv = len(self.accessors)
        self.accessors.append({
            "bufferView": bv_uv, "componentType": 5126, "count": len(uvs), "type": "VEC2",
        })
        acc_idx = len(self.accessors)
        self.accessors.append({
            "bufferView": bv_idx, "componentType": 5125 if use_u32 else 5123,
            "count": len(indices), "type": "SCALAR",
        })

        mesh_idx = len(self.meshes)
        self.meshes.append({
            "name": name,
            "primitives": [{
                "attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm, "TEXCOORD_0": acc_uv},
                "indices": acc_idx,
                "material": material_idx,
            }],
        })
        return mesh_idx

    def add_node(self, name: str, mesh=None, translation=None, rotation=None, scale=None, children=None) -> int:
        nd = {"name": name}
        if mesh is not None:
            nd["mesh"] = mesh
        if translation is not None:
            nd["translation"] = [round(v, 6) for v in translation]
        if rotation is not None:
            nd["rotation"] = [round(v, 6) for v in rotation]
        if scale is not None:
            nd["scale"] = [round(v, 6) for v in scale]
        if children:
            nd["children"] = list(children)
        idx = len(self.nodes)
        self.nodes.append(nd)
        return idx

    def export_glb(self, out_path: str, root_nodes):
        self._pad4()
        gltf = {
            "asset": {"version": "2.0", "generator": self.generator},
            "scene": 0,
            "scenes": [{"name": "Scene", "nodes": list(root_nodes)}],
            "nodes": self.nodes,
            "meshes": self.meshes,
            "materials": self.materials,
            "accessors": self.accessors,
            "bufferViews": self.buffer_views,
            "buffers": [{"byteLength": len(self.bin)}],
        }
        if self.textures:
            gltf["textures"] = self.textures
            gltf["images"] = self.images
            gltf["samplers"] = self.samplers
        if self.extensions_used:
            gltf["extensionsUsed"] = sorted(self.extensions_used)

        json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        while len(json_bytes) % 4 != 0:
            json_bytes += b" "

        bin_bytes = bytes(self.bin)
        total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)

        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(struct.pack("<III", 0x46546C67, 2, total_len))
            f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
            f.write(json_bytes)
            f.write(struct.pack("<II", len(bin_bytes), 0x004E4942))
            f.write(bin_bytes)
        return total_len


# ---------------------------------------------------------------------------
# 1. BUILD ZOIRIS LIVING DROP MASCOT (.glb)
# ---------------------------------------------------------------------------
def build_living_drop_glb(out_path: str):
    b = GLBBuilder()

    # Materials — rich crystal-clear Pixar ocean-aqua with deep Fresnel contrast on BOTH dark & light pages
    m_water = b.add_material({
        "name": "WaterShellMat",
        "pbrMetallicRoughness": {
            "baseColorFactor": [0.24, 0.78, 1.0, 1.0],
            "metallicFactor": 0.0,
            "roughnessFactor": 0.045,
        },
        "extensions": {
            "KHR_materials_transmission": {"transmissionFactor": 0.74},
            "KHR_materials_ior": {"ior": 1.333},
            "KHR_materials_volume": {
                "thicknessFactor": 2.10,
                "attenuationDistance": 1.15,
                "attenuationColor": [0.02, 0.48, 0.88],
            },
            "KHR_materials_clearcoat": {"clearcoatFactor": 1.0, "clearcoatRoughnessFactor": 0.02},
            "KHR_materials_specular": {"specularFactor": 1.0, "specularColorFactor": [0.85, 0.97, 1.0]},
        },
    })

    m_arm = b.add_material({
        "name": "WaterArmMat",
        "pbrMetallicRoughness": {
            "baseColorFactor": [0.16, 0.70, 0.98, 1.0],
            "metallicFactor": 0.0,
            "roughnessFactor": 0.07,
        },
        "extensions": {
            "KHR_materials_transmission": {"transmissionFactor": 0.52},
            "KHR_materials_ior": {"ior": 1.333},
            "KHR_materials_volume": {
                "thicknessFactor": 0.85,
                "attenuationDistance": 0.95,
                "attenuationColor": [0.03, 0.44, 0.86],
            },
            "KHR_materials_clearcoat": {"clearcoatFactor": 1.0, "clearcoatRoughnessFactor": 0.03},
        },
    })

    m_core = b.add_material({
        "name": "InnerCausticMat",
        "pbrMetallicRoughness": {
            "baseColorFactor": [0.06, 0.55, 0.94, 0.68],
            "metallicFactor": 0.0,
            "roughnessFactor": 0.16,
        },
        "emissiveFactor": [0.05, 0.30, 0.62],
        "alphaMode": "BLEND",
    })

    m_bubble = b.add_material({
        "name": "InnerBubbleMat",
        "pbrMetallicRoughness": {
            "baseColorFactor": [0.88, 0.98, 1.0, 0.78],
            "metallicFactor": 0.0,
            "roughnessFactor": 0.04,
        },
        "emissiveFactor": [0.22, 0.52, 0.72],
        "alphaMode": "BLEND",
    })

    iris_tex = b.add_texture_png(make_sapphire_iris_png(128), "SapphireIrisTex", clamp=True)
    m_eye = b.add_material({
        "name": "SapphireEyeMat",
        "pbrMetallicRoughness": {
            "baseColorTexture": {"index": iris_tex},
            "metallicFactor": 0.0,
            "roughnessFactor": 0.05,
        },
        "extensions": {
            "KHR_materials_clearcoat": {"clearcoatFactor": 1.0, "clearcoatRoughnessFactor": 0.02},
        },
    })

    m_catch = b.add_material({
        "name": "EyeCatchlightMat",
        "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.05},
        "emissiveFactor": [0.95, 0.99, 1.0],
    })

    m_eyelid = b.add_material({
        "name": "AquaEyelidMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.20, 0.74, 0.98, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.08},
        "extensions": {"KHR_materials_clearcoat": {"clearcoatFactor": 1.0, "clearcoatRoughnessFactor": 0.04}},
    })

    m_brow = b.add_material({
        "name": "LiquidBrowMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.28, 0.62, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.14},
        "extensions": {"KHR_materials_clearcoat": {"clearcoatFactor": 0.9, "clearcoatRoughnessFactor": 0.08}},
    })

    m_smile = b.add_material({
        "name": "SmileMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.14, 0.36, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.16},
        "extensions": {"KHR_materials_clearcoat": {"clearcoatFactor": 0.85, "clearcoatRoughnessFactor": 0.08}},
    })

    m_smile_inner = b.add_material({
        "name": "SmileExcitedMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.10, 0.24, 0.56, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.12},
        "emissiveFactor": [0.04, 0.18, 0.34],
        "extensions": {"KHR_materials_clearcoat": {"clearcoatFactor": 0.95, "clearcoatRoughnessFactor": 0.05}},
    })

    m_cheek = b.add_material({
        "name": "CheekBlushMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.68, 0.58, 1.0, 0.34], "metallicFactor": 0.0, "roughnessFactor": 0.4},
        "emissiveFactor": [0.22, 0.26, 0.58],
        "alphaMode": "BLEND",
    })

    # C-infinity smooth organic water-droplet profile: plush rounded buoyant belly -> graceful concave liquid neck -> delicate tip (ZERO diamond crease!)
    def drop_profile(v):
        phi = v * math.pi  # 0 = smooth rounded bottom pole, pi = delicate droplet crown tip
        # Smooth continuous height from -0.96 (plush buoyant cushion) to +1.42 (curved droplet crown)
        y = -0.22 - 0.74 * math.cos(phi) + 0.44 * (v ** 2.35)
        # Single analytical teardrop radius: broad rounded sphere belly smoothly tapering with natural surface-tension inflection
        taper = (1.0 - 0.52 * (0.5 * (1.0 - math.cos(phi)))) ** 1.32
        r = 1.24 * math.sin(phi) * taper
        # Delicate playful liquid crown curl (alive from front, side, 3/4, and back!)
        dx = 0.075 * (v ** 3.6)
        dz = -0.095 * (v ** 3.2)
        # Subtle warm lower-cheek roundness
        cheek = 0.035 * math.exp(-((v - 0.35) / 0.18) ** 2)
        return (r, y, dx, dz, cheek)

    def core_profile(v):
        r, y, dx, dz, cheek = drop_profile(v)
        return (r * 0.74, y * 0.74 - 0.08, dx * 0.55, dz * 0.55, cheek * 0.5)

    def mini_drop_profile(v):
        phi = v * math.pi
        y = -0.03 - 0.09 * math.cos(phi) + 0.06 * (v ** 2.2)
        r = 0.115 * math.sin(phi) * ((1.0 - 0.50 * (0.5 * (1.0 - math.cos(phi)))) ** 1.3)
        return (r, y, 0.0, 0.0, 0.0)

    # Meshes
    mesh_body = b.add_mesh("DropBodyMesh", *mesh_lathe(drop_profile, seg_u=44, seg_v=32), m_water)
    mesh_core = b.add_mesh("InnerCoreMesh", *mesh_lathe(core_profile, seg_u=28, seg_v=20), m_core)
    mesh_bubble = b.add_mesh("InnerBubbleMesh", *mesh_ellipsoid(0.075, 0.075, 0.075, 14, 10), m_bubble)
    mesh_orbit = b.add_mesh("OrbitDropMesh", *mesh_lathe(mini_drop_profile, seg_u=16, seg_v=14), m_water)

    # Expressive oval glossy eyes + catchlights + blinking eyelids + brows
    mesh_eye = b.add_mesh("EyeMesh", *mesh_ellipsoid(0.185, 0.225, 0.115, 24, 18, front_planar_uv=True), m_eye)
    mesh_catch1 = b.add_mesh("CatchMainMesh", *mesh_ellipsoid(0.044, 0.052, 0.025, 12, 8), m_catch)
    mesh_catch2 = b.add_mesh("CatchSubMesh", *mesh_ellipsoid(0.020, 0.022, 0.015, 10, 8), m_catch)
    mesh_lid = b.add_mesh("EyelidMesh", *mesh_ellipsoid(0.198, 0.236, 0.126, 20, 14), m_eyelid)
    mesh_cheek = b.add_mesh("CheekMesh", *mesh_ellipsoid(0.135, 0.075, 0.05, 14, 10), m_cheek)

    # Curved eyebrows
    brow_pts = [
        (-0.14 + 0.28 * (i / 8.0), 0.042 * math.sin((i / 8.0) * math.pi), 0.03 * math.sin((i / 8.0) * math.pi))
        for i in range(9)
    ]
    brow_rad = [0.014 + 0.018 * math.sin((i / 8.0) * math.pi) for i in range(9)]
    mesh_brow = b.add_mesh("BrowMesh", *mesh_tube(brow_pts, brow_rad, seg_r=10), m_brow)

    # Normal warm subtle smile
    sm_pts = []
    sm_rad = []
    for i in range(13):
        t = i / 12.0
        ang = (t - 0.5) * 2.0  # -1..1
        sm_pts.append((0.20 * ang, 0.068 * (ang * ang) - 0.035, 0.05 * (1.0 - ang * ang)))
        sm_rad.append(0.015 + 0.014 * (1.0 - 0.55 * ang * ang))
    mesh_smile_norm = b.add_mesh("SmileNormalMesh", *mesh_tube(sm_pts, sm_rad, seg_r=10), m_smile)

    # Excited wide happy smile (curved ribbon/arch)
    ex_pts = []
    ex_rad = []
    for i in range(15):
        t = i / 14.0
        ang = (t - 0.5) * 2.0
        ex_pts.append((0.255 * ang, 0.115 * (ang * ang) - 0.07, 0.06 * (1.0 - ang * ang)))
        ex_rad.append(0.022 + 0.024 * (1.0 - 0.45 * ang * ang))
    mesh_smile_exc = b.add_mesh("SmileExcitedMesh", *mesh_tube(ex_pts, ex_rad, seg_r=12), m_smile_inner)

    # Integrated cute compact liquid droplet arms (organic chubby Pixar water-tendrils curving gently forward!)
    def make_arm_meshes(side: float):
        # Upper arm curving smoothly out and slightly down-forward from flank
        u_pts = [
            (0.0, 0.0, 0.0),
            (side * 0.08, -0.03, 0.04),
            (side * 0.16, -0.09, 0.09),
            (side * 0.21, -0.16, 0.14),
        ]
        u_rad = [0.165, 0.125, 0.098, 0.086]
        # Compact curved forearm curving gently forward for natural waves & prop holding
        f_pts = [
            (0.0, 0.0, 0.0),
            (side * 0.06, -0.05, 0.06),
            (side * 0.11, -0.08, 0.13),
            (side * 0.15, -0.10, 0.20),
        ]
        f_rad = [0.086, 0.082, 0.078, 0.074]
        # Cute plush rounded droplet hand
        m_u = b.add_mesh(f"ArmUpper_{'R' if side > 0 else 'L'}", *mesh_tube(u_pts, u_rad, seg_r=14), m_arm)
        m_f = b.add_mesh(f"ArmFore_{'R' if side > 0 else 'L'}", *mesh_tube(f_pts, f_rad, seg_r=14), m_arm)
        m_h = b.add_mesh(f"Hand_{'R' if side > 0 else 'L'}", *mesh_ellipsoid(0.112, 0.102, 0.096, 18, 12), m_arm)
        m_th = b.add_mesh(f"Thumb_{'R' if side > 0 else 'L'}", *mesh_ellipsoid(0.046, 0.058, 0.046, 12, 8), m_arm)
        return m_u, m_f, m_h, m_th

    lu, lf, lh, lth = make_arm_meshes(-1.0)
    ru, rf, rh, rth = make_arm_meshes(+1.0)

    # Scene Hierarchy Nodes
    n_body_mesh = b.add_node("DropBody", mesh=mesh_body)
    n_core_mesh = b.add_node("InnerCore", mesh=mesh_core)

    bubble_coords = [
        (-0.34, -0.44, 0.26, 1.05),
        (0.38, -0.52, 0.20, 0.85),
        (0.14, -0.68, -0.22, 0.72),
        (-0.18, 0.42, 0.18, 0.65),
    ]
    n_bubbles = [
        b.add_node(f"InnerBubble{i}", mesh=mesh_bubble, translation=[x, y, z], scale=[s, s, s])
        for i, (x, y, z, s) in enumerate(bubble_coords)
    ]

    # Left Eye assembly
    n_cl1 = b.add_node("CatchLeftMain", mesh=mesh_catch1, translation=[-0.055, 0.062, 0.112])
    n_cl2 = b.add_node("CatchLeftSub", mesh=mesh_catch2, translation=[0.048, -0.052, 0.110])
    n_pupil_l = b.add_node("PupilLeft", children=[n_cl1, n_cl2])
    n_lid_l = b.add_node("EyelidLeft", mesh=mesh_lid, translation=[0.0, 0.0, 0.008], scale=[1.0, 0.01, 1.0])
    n_eye_l = b.add_node(
        "EyeLeft", mesh=mesh_eye, translation=[-0.31, 0.06, 0.07],
        rotation=euler_xyz_to_quat(-0.04, -0.24, 0.02), children=[n_pupil_l, n_lid_l],
    )

    # Right Eye assembly
    n_cr1 = b.add_node("CatchRightMain", mesh=mesh_catch1, translation=[-0.055, 0.062, 0.112])
    n_cr2 = b.add_node("CatchRightSub", mesh=mesh_catch2, translation=[0.048, -0.052, 0.110])
    n_pupil_r = b.add_node("PupilRight", children=[n_cr1, n_cr2])
    n_lid_r = b.add_node("EyelidRight", mesh=mesh_lid, translation=[0.0, 0.0, 0.008], scale=[1.0, 0.01, 1.0])
    n_eye_r = b.add_node(
        "EyeRight", mesh=mesh_eye, translation=[0.31, 0.06, 0.07],
        rotation=euler_xyz_to_quat(-0.04, 0.24, -0.02), children=[n_pupil_r, n_lid_r],
    )

    n_brow_l = b.add_node("BrowLeft", mesh=mesh_brow, translation=[-0.31, 0.34, 0.03], rotation=euler_xyz_to_quat(-0.1, -0.22, 0.08))
    n_brow_r = b.add_node("BrowRight", mesh=mesh_brow, translation=[0.31, 0.34, 0.03], rotation=euler_xyz_to_quat(-0.1, 0.22, -0.08))
    n_smile_n = b.add_node("SmileNormal", mesh=mesh_smile_norm, translation=[0.0, -0.21, 0.13])
    n_smile_e = b.add_node("SmileExcited", mesh=mesh_smile_exc, translation=[0.0, -0.22, 0.13], scale=[0.001, 0.001, 0.001])
    n_cheek_l = b.add_node("CheekLeft", mesh=mesh_cheek, translation=[-0.48, -0.14, 0.01], rotation=euler_xyz_to_quat(0.0, -0.42, 0.0))
    n_cheek_r = b.add_node("CheekRight", mesh=mesh_cheek, translation=[0.48, -0.14, 0.01], rotation=euler_xyz_to_quat(0.0, 0.42, 0.0))

    n_face = b.add_node(
        "FaceGroup", translation=[0.0, -0.22, 0.77],
        children=[n_eye_l, n_eye_r, n_brow_l, n_brow_r, n_smile_n, n_smile_e, n_cheek_l, n_cheek_r],
    )

    # Left & Right Articulated Arms (compact, seamlessly nested into rounded droplet belly flanks)
    n_lthumb = b.add_node("ThumbLeft", mesh=lth, translation=[0.06, 0.055, 0.04], rotation=euler_xyz_to_quat(0.2, 0.0, -0.5))
    n_lhand = b.add_node("HandLeft", mesh=lh, translation=[-0.16, -0.11, 0.21], children=[n_lthumb])
    n_lfore = b.add_node("ArmLeftForearm", mesh=lf, translation=[-0.21, -0.16, 0.14], children=[n_lhand])
    n_lsh = b.add_node("ArmLeftShoulder", mesh=lu, translation=[-0.88, -0.22, 0.14], children=[n_lfore])

    n_rthumb = b.add_node("ThumbRight", mesh=rth, translation=[-0.06, 0.055, 0.04], rotation=euler_xyz_to_quat(0.2, 0.0, 0.5))
    n_rhand = b.add_node("HandRight", mesh=rh, translation=[0.16, -0.11, 0.21], children=[n_rthumb])
    n_rfore = b.add_node("ArmRightForearm", mesh=rf, translation=[0.21, -0.16, 0.14], children=[n_rhand])
    n_rsh = b.add_node("ArmRightShoulder", mesh=ru, translation=[0.88, -0.22, 0.14], children=[n_rfore])

    n_body_group = b.add_node(
        "BodyGroup",
        children=[n_body_mesh, n_core_mesh, *n_bubbles, n_face, n_lsh, n_rsh],
    )

    # 6 Orbiting Micro-Droplets
    orbit_specs = [
        (1.38, 0.55, 0.32, 0.92),
        (-1.42, 0.38, -0.25, 0.80),
        (1.18, -0.68, -0.42, 0.72),
        (-1.12, -0.78, 0.48, 0.85),
        (0.45, 1.32, -0.52, 0.66),
        (-0.62, 1.15, 0.45, 0.74),
    ]
    n_orbits = [
        b.add_node(f"OrbitDrop{i}", mesh=mesh_orbit, translation=[x, y, z], scale=[s, s, s])
        for i, (x, y, z, s) in enumerate(orbit_specs)
    ]
    n_orbit_group = b.add_node("OrbitGroup", children=n_orbits)
    n_root = b.add_node("DropRoot", children=[n_body_group, n_orbit_group])

    size = b.export_glb(out_path, [n_root])
    print(f"[GLB] Built {os.path.relpath(out_path, REPO)} ({size:,} bytes, {len(b.nodes)} nodes, {len(b.meshes)} meshes)")


# ---------------------------------------------------------------------------
# 2. BUILD ZOIRIS SPRAY BOTTLE WITH REAL LOGO (.glb)
# ---------------------------------------------------------------------------
def build_spray_bottle_glb(out_path: str):
    if not os.path.exists(LOGO_PATH):
        raise FileNotFoundError(f"Real Zoiris logo required at {LOGO_PATH}")
    real_logo_png = open(LOGO_PATH, "rb").read()

    b = GLBBuilder()

    m_plastic = b.add_material({
        "name": "BottlePlasticMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.76, 0.91, 1.0, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.13},
        "extensions": {
            "KHR_materials_transmission": {"transmissionFactor": 0.62},
            "KHR_materials_ior": {"ior": 1.49},
            "KHR_materials_volume": {"thicknessFactor": 0.55, "attenuationDistance": 1.4, "attenuationColor": [0.22, 0.72, 0.96]},
            "KHR_materials_clearcoat": {"clearcoatFactor": 0.95, "clearcoatRoughnessFactor": 0.06},
        },
    })

    m_liquid = b.add_material({
        "name": "AquaSolutionMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.64, 0.94, 0.92], "metallicFactor": 0.0, "roughnessFactor": 0.06},
        "emissiveFactor": [0.04, 0.24, 0.44],
        "alphaMode": "BLEND",
    })

    m_tube = b.add_material({
        "name": "DipTubeMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.95, 0.98, 1.0, 0.65], "metallicFactor": 0.0, "roughnessFactor": 0.25},
        "alphaMode": "BLEND",
    })

    m_label_bg = b.add_material({
        "name": "LabelWhiteMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.99, 0.99, 1.0, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.22},
        "extensions": {"KHR_materials_clearcoat": {"clearcoatFactor": 0.6, "clearcoatRoughnessFactor": 0.12}},
    })

    # REAL public/images/zoiris-logo.png embedded verbatim as texture!
    logo_tex = b.add_texture_png(real_logo_png, "RealZoirisLogoPNG", clamp=True)
    m_logo = b.add_material({
        "name": "RealZoirisLogoDecalMat",
        "pbrMetallicRoughness": {
            "baseColorTexture": {"index": logo_tex},
            "metallicFactor": 0.0,
            "roughnessFactor": 0.18,
        },
        "alphaMode": "BLEND",
    })

    m_indigo = b.add_material({
        "name": "ZoirisIndigoMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.294, 0.224, 0.722, 1.0], "metallicFactor": 0.08, "roughnessFactor": 0.22},
        "extensions": {"KHR_materials_clearcoat": {"clearcoatFactor": 0.8, "clearcoatRoughnessFactor": 0.10}},
    })

    m_navy = b.add_material({
        "name": "ZoirisNavyMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.075, 0.094, 0.188, 1.0], "metallicFactor": 0.12, "roughnessFactor": 0.28},
        "extensions": {"KHR_materials_clearcoat": {"clearcoatFactor": 0.65, "clearcoatRoughnessFactor": 0.15}},
    })

    m_white = b.add_material({
        "name": "SprayerWhiteMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.04, 0.06, 0.16, 1.0], "metallicFactor": 0.10, "roughnessFactor": 0.34},
        "extensions": {"KHR_materials_clearcoat": {"clearcoatFactor": 0.35, "clearcoatRoughnessFactor": 0.18}},
    })

    m_aqua = b.add_material({
        "name": "NozzleAquaMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.22, 0.74, 0.97, 1.0], "metallicFactor": 0.10, "roughnessFactor": 0.14},
        "emissiveFactor": [0.05, 0.24, 0.42],
    })

    # Ergonomic bottle revolution profile (y from -0.60 to +0.36)
    def bottle_r_at_y(y):
        if y < -0.55:
            t = max(0.0, (y + 0.60) / 0.05)
            return 0.275 * (math.sin(t * math.pi * 0.5) ** 0.5)
        if y <= 0.02:
            # Smooth clean cylindrical belly for crisp undistorted logo label!
            return 0.275
        if y <= 0.26:
            # Ergonomic sloped shoulder tapering smoothly to neck
            t = (y - 0.02) / 0.24
            return 0.275 * (1.0 - t) + 0.095 * t + 0.03 * math.sin(t * math.pi)
        return 0.095

    def bottle_profile(v):
        y = -0.60 + 0.96 * v
        return (bottle_r_at_y(y), y, 0.0, 0.0, 0.0)

    def liquid_profile(v):
        y = -0.57 + 0.56 * v
        r = 0.248 if v > 0.05 and v < 0.96 else (0.248 * math.sin(min(v / 0.05, (1.0 - v) / 0.04) * math.pi * 0.5))
        return (max(0.002, r), y, 0.0, 0.0, 0.0)

    def collar_profile(v):
        y = 0.34 + 0.11 * v
        rib = 0.004 * math.sin(v * math.pi * 6.0)
        return (0.112 + rib, y, 0.0, 0.0, 0.0)

    def nozzle_profile(v):
        # Along Y locally, rotated +90 deg around X to point along +Z
        y = 0.0 + 0.075 * v
        r = 0.052 * (1.0 - 0.20 * v) if v < 0.92 else 0.004
        return (r, y, 0.0, 0.0, 0.0)

    mesh_body = b.add_mesh("BottleBodyMesh", *mesh_lathe(bottle_profile, seg_u=40, seg_v=30), m_plastic)
    mesh_liq = b.add_mesh("BottleLiquidMesh", *mesh_lathe(liquid_profile, seg_u=28, seg_v=18), m_liquid)
    mesh_dip = b.add_mesh(
        "DipTubeMesh",
        *mesh_tube([(0.0, 0.36, 0.0), (0.01, -0.10, 0.02), (0.04, -0.54, 0.06)], [0.016, 0.016, 0.016], seg_r=10, cap_ends=False),
        m_tube,
    )

    # White glossy wrap label + indigo/aqua trim bands + REAL Zoiris Logo front decal!
    mesh_lbl_bg = b.add_mesh("LabelBackMesh", *mesh_curved_patch(0.281, -0.49, -0.02, 1.12, seg_u=28, seg_v=6), m_label_bg)
    mesh_lbl_top = b.add_mesh("LabelTrimTop", *mesh_curved_patch(0.283, -0.038, -0.016, 1.12, seg_u=28, seg_v=2), m_indigo)
    mesh_lbl_bot = b.add_mesh("LabelTrimBot", *mesh_curved_patch(0.283, -0.494, -0.470, 1.12, seg_u=28, seg_v=2), m_aqua)
    # 1:1 square aspect ratio curved patch centered on +Z face (arc width = 2 * 0.287 * 0.62 = 0.356 ≈ height 0.356!)
    mesh_logo = b.add_mesh("RealZoirisLogoMesh", *mesh_curved_patch(0.287, -0.433, -0.077, 0.62, seg_u=24, seg_v=10), m_logo)

    mesh_collar = b.add_mesh("SprayCollarMesh", *mesh_lathe(collar_profile, seg_u=28, seg_v=10), m_indigo)

    # Sculpted ergonomic spray head cowl pointing along +Z
    head_pts = [
        (0.0, 0.48, -0.14),
        (0.0, 0.54, -0.04),
        (0.0, 0.56, 0.12),
        (0.0, 0.55, 0.28),
        (0.0, 0.54, 0.35),
    ]
    head_rad = [0.072, 0.098, 0.092, 0.072, 0.056]
    mesh_head = b.add_mesh("SprayHeadMesh", *mesh_tube(head_pts, head_rad, seg_r=18), m_white)
    mesh_head_cap = b.add_mesh("SprayHeadTopMesh", *mesh_box(0.11, 0.045, 0.28, 0.0, 0.625, 0.06), m_navy)
    mesh_nozzle = b.add_mesh("NozzleMesh", *mesh_lathe(nozzle_profile, seg_u=18, seg_v=8), m_aqua)

    # Hinged curved SprayTrigger (pivoted at [0, 0.49, 0.16])
    trig_pts = [
        (0.0, 0.0, 0.0),
        (0.0, -0.07, 0.08),
        (0.0, -0.16, 0.12),
        (0.0, -0.25, 0.14),
    ]
    trig_rad = [0.022, 0.024, 0.024, 0.020]
    mesh_trig = b.add_mesh("SprayTriggerMesh", *mesh_tube(trig_pts, trig_rad, seg_r=12), m_indigo)

    # Scene Hierarchy
    n_body = b.add_node("BottleBody", mesh=mesh_body)
    n_liq = b.add_node("BottleLiquid", mesh=mesh_liq)
    n_dip = b.add_node("DipTube", mesh=mesh_dip)
    n_lbg = b.add_node("BottleLabelBack", mesh=mesh_lbl_bg)
    n_lt = b.add_node("BottleLabelTrimTop", mesh=mesh_lbl_top)
    n_lb = b.add_node("BottleLabelTrimBot", mesh=mesh_lbl_bot)
    n_logo = b.add_node("BottleLabelLogo", mesh=mesh_logo)
    n_col = b.add_node("SprayCollar", mesh=mesh_collar)
    n_hd = b.add_node("SprayHead", mesh=mesh_head)
    n_hdc = b.add_node("SprayHeadAccent", mesh=mesh_head_cap)
    n_noz = b.add_node("NozzleCap", mesh=mesh_nozzle, translation=[0.0, 0.54, 0.35], rotation=euler_xyz_to_quat(math.pi * 0.5, 0.0, 0.0))
    n_tip = b.add_node("NozzleTip", translation=[0.0, 0.54, 0.44])  # exact world-space emitter point!
    n_trig = b.add_node("SprayTrigger", mesh=mesh_trig, translation=[0.0, 0.49, 0.17])

    n_root = b.add_node(
        "BottleRoot",
        children=[n_body, n_liq, n_dip, n_lbg, n_lt, n_lb, n_logo, n_col, n_hd, n_hdc, n_noz, n_tip, n_trig],
    )
    size = b.export_glb(out_path, [n_root])
    print(f"[GLB] Built {os.path.relpath(out_path, REPO)} ({size:,} bytes, real logo={len(real_logo_png):,} bytes embedded)")


# ---------------------------------------------------------------------------
# 3. BUILD PREMIUM ZOIRIS SQUEEGEE (.glb)
# ---------------------------------------------------------------------------
def build_squeegee_glb(out_path: str):
    b = GLBBuilder()

    m_navy = b.add_material({
        "name": "SqueegeeNavyMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.075, 0.094, 0.188, 1.0], "metallicFactor": 0.10, "roughnessFactor": 0.28},
        "extensions": {"KHR_materials_clearcoat": {"clearcoatFactor": 0.7, "clearcoatRoughnessFactor": 0.14}},
    })
    m_violet = b.add_material({
        "name": "SqueegeeVioletMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.294, 0.224, 0.722, 1.0], "metallicFactor": 0.05, "roughnessFactor": 0.32},
    })
    m_chrome = b.add_material({
        "name": "BrushedChromeMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.10, 0.15, 0.26, 1.0], "metallicFactor": 0.68, "roughnessFactor": 0.28},
    })
    m_blade = b.add_material({
        "name": "AquaSiliconeBladeMat",
        "pbrMetallicRoughness": {"baseColorFactor": [0.02, 0.56, 0.94, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.14},
        "emissiveFactor": [0.02, 0.22, 0.44],
        "extensions": {
            "KHR_materials_clearcoat": {"clearcoatFactor": 0.85, "clearcoatRoughnessFactor": 0.08},
        },
    })

    # Ergonomic contoured handle along Y (-0.52 -> +0.20)
    h_pts = [(0.0, -0.52, 0.0), (0.0, -0.26, -0.02), (0.0, 0.0, 0.0), (0.0, 0.22, 0.03)]
    h_rad = [0.052, 0.066, 0.058, 0.044]
    mesh_handle = b.add_mesh("HandleMesh", *mesh_tube(h_pts, h_rad, seg_r=16), m_navy)
    mesh_grip = b.add_mesh("GripSleeveMesh", *mesh_tube([(0.0, -0.36, -0.015), (0.0, -0.08, -0.005)], [0.070, 0.065], seg_r=16), m_violet)
    mesh_neck = b.add_mesh("ChromeNeckMesh", *mesh_tube([(0.0, 0.18, 0.025), (0.0, 0.40, 0.06)], [0.036, 0.032], seg_r=14), m_chrome)
    mesh_channel = b.add_mesh("ChromeChannelMesh", *mesh_box(1.12, 0.088, 0.068, 0.0, 0.44, 0.06), m_chrome)
    mesh_blade = b.add_mesh("AquaBladeMesh", *mesh_beveled_blade(1.18, 0.155, 0.044, 0.010, cy=0.475), m_blade)

    n_h = b.add_node("SqueegeeHandle", mesh=mesh_handle)
    n_g = b.add_node("SqueegeeGrip", mesh=mesh_grip)
    n_nk = b.add_node("SqueegeeNeck", mesh=mesh_neck)
    n_ch = b.add_node("SqueegeeChannel", mesh=mesh_channel)
    n_bl = b.add_node("SqueegeeBlade", mesh=mesh_blade)
    # Exact world-space wiper edge endpoints for real-time screen-water clearing!
    n_bl_l = b.add_node("BladeLeft", translation=[-0.59, 0.63, 0.06])
    n_bl_r = b.add_node("BladeRight", translation=[0.59, 0.63, 0.06])

    n_root = b.add_node("SqueegeeRoot", children=[n_h, n_g, n_nk, n_ch, n_bl, n_bl_l, n_bl_r])
    size = b.export_glb(out_path, [n_root])
    print(f"[GLB] Built {os.path.relpath(out_path, REPO)} ({size:,} bytes, {len(b.nodes)} nodes)")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    build_living_drop_glb(os.path.join(OUT_DIR, "zoiris-living-drop.glb"))
    build_spray_bottle_glb(os.path.join(OUT_DIR, "zoiris-spray-bottle.glb"))
    build_squeegee_glb(os.path.join(OUT_DIR, "zoiris-squeegee.glb"))


if __name__ == "__main__":
    main()
