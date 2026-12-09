"""project3mf: wrap STL parts in a Bambu project .3mf that already carries its plate thumbnails.

Why (2026-12-01): since macOS 25.6 the Bambu Studio 02.08.02.61 CLI aborts (exit 134) the moment it opens
OpenGL to draw plate thumbnails, which it does on every --export-3mf from bare STLs. Fed a project whose
plate already names thumbnail files, it reuses them, never opens OpenGL, and slices + exports normally
(result.json, slice_info, everything). Edson declined reinstalling the app ("no. Lets fix forno", 19:45),
so plate.py hands the CLI this project instead of the STLs. The thumbnails are our own top view of the parts.
"""
import io, uuid, zipfile
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw

NS = 'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"'
BED = 256.0


def _mesh_xml(m, oid):
    v = "\n".join(f'     <vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>' for x, y, z in m.vertices)
    t = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS} requiredextensions="p">\n'
            f' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
            f'  <object id="{oid}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh>\n    <vertices>\n{v}\n    </vertices>\n'
            f'    <triangles>\n{t}\n    </triangles>\n   </mesh>\n  </object>\n </resources>\n <build/>\n</model>\n')


def _thumb(meshes, size, light=True):
    """top view of the parts, fitted to the image: enough for the printer screen and the CLI's plate."""
    allv = np.vstack([m.vertices for m in meshes])
    lo, hi = allv[:, :2].min(0), allv[:, :2].max(0)
    span = max(hi - lo) or 1
    s = size * 0.8 / span
    c = (lo + hi) / 2
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fill = (0, 174, 66, 255) if light else (0, 120, 46, 255)
    for m in meshes:
        for tri in m.vertices[m.faces][:, :, :2]:
            pts = [((x - c[0]) * s + size / 2, size / 2 - (y - c[1]) * s) for x, y in tri]
            d.polygon(pts, fill=fill)
    return im


def _png(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


GAP = 6.0     # mm between parts (the Bambu arranger's default spacing is about the same)
USE = 220.0   # usable bed width for a row, inside the 256 bed


def layout(meshes):
    """shelf packing in the order given: left to right along +x, rows going +y, the whole set centred on the bed.
    Keeps the order readable (1..n left to right) and never turns a part. Returns the centre (x, y) of each."""
    rows, row, w = [], [], 0.0
    for i, m in enumerate(meshes):
        sx, sy = (m.bounds[1] - m.bounds[0])[:2]
        if row and w + GAP + sx > USE:
            rows.append(row)
            row, w = [], 0.0
        w += (GAP if row else 0) + sx
        row.append((i, sx, sy))
    if row:
        rows.append(row)
    pos = [None] * len(meshes)
    total_h = sum(max(r[2] for r in row) for row in rows) + GAP * (len(rows) - 1)
    y = BED / 2 + total_h / 2
    for row in rows:
        h = max(r[2] for r in row)
        width = sum(r[1] for r in row) + GAP * (len(row) - 1)
        x = BED / 2 - width / 2
        for i, sx, sy in row:
            pos[i] = (x + sx / 2, y - h / 2)
            x += sx + GAP
        y -= h + GAP
    if total_h > USE:
        raise ValueError(f"parts need {total_h:.0f} mm of rows, more than one plate")
    return pos


def build(models, dst, settings_dir=None):
    """models: list of STL paths (repeats = copies). Writes a Bambu project .3mf at dst and returns it.
    settings_dir: folder with the flattened machine/process/filament .json, merged into project_settings.config
    (the CLI dereferences it after loading a project; --load-settings still wins).
    Each copy is its own object, placed by layout() (the CLI's --arrange would throw the thumbnails away)."""
    dst = Path(dst)
    meshes, names = [], []
    for p in models:
        m = trimesh.load(str(p), force="mesh")
        m.apply_translation(-np.array([*m.bounds.mean(0)[:2], m.bounds[0][2]]))   # centred in x/y, standing on z = 0
        meshes.append(m)
        names.append(Path(p).name)
    pos = layout(meshes)
    files = {}
    objs, items, settings, instances = [], [], [], []
    for i, (m, name) in enumerate(zip(meshes, names)):
        sub, top = 2 * i + 1, 2 * i + 2
        path = f"3D/Objects/object_{i + 1}.model"
        files[path] = _mesh_xml(m, sub)
        objs.append(f'  <object id="{top}" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n'
                    f'    <component p:path="/{path}" objectid="{sub}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                    f'   </components>\n  </object>')
        items.append(f'  <item objectid="{top}" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 {pos[i][0]:.4f} {pos[i][1]:.4f} 0" printable="1"/>')
        settings.append(f'  <object id="{top}">\n    <metadata key="name" value="{name}"/>\n    <metadata key="extruder" value="1"/>\n'
                        f'    <part id="{sub}" subtype="normal_part">\n      <metadata key="name" value="{name}"/>\n'
                        f'      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n    </part>\n  </object>')
        instances.append(f'    <model_instance>\n      <metadata key="object_id" value="{top}"/>\n'
                         f'      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="{100 + i}"/>\n    </model_instance>')
    files["3D/3dmodel.model"] = (
        f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {NS} requiredextensions="p">\n'
        f' <metadata name="Application">BambuStudio-02.08.02.61</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        f' <resources>\n' + "\n".join(objs) + '\n </resources>\n <build>\n' + "\n".join(items) + '\n </build>\n</model>\n')
    files["3D/_rels/3dmodel.model.rels"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(f' <Relationship Target="/3D/Objects/object_{i + 1}.model" Id="rel-{i + 1}" '
                    f'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>' for i in range(len(meshes)))
        + '\n</Relationships>\n')
    files["Metadata/model_settings.config"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(settings) + '\n  <plate>\n'
        '    <metadata key="plater_id" value="1"/>\n    <metadata key="plater_name" value=""/>\n    <metadata key="locked" value="false"/>\n'
        '    <metadata key="thumbnail_file" value="Metadata/plate_1.png"/>\n'
        '    <metadata key="thumbnail_no_light_file" value="Metadata/plate_no_light_1.png"/>\n'
        '    <metadata key="top_file" value="Metadata/top_1.png"/>\n    <metadata key="pick_file" value="Metadata/pick_1.png"/>\n'
        + "\n".join(instances) + '\n  </plate>\n</config>\n')
    files["[Content_Types].xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
    files["_rels/.rels"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        ' <Relationship Target="/Metadata/plate_1.png" Id="rel-2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>\n'
        '</Relationships>\n')
    if settings_dir:
        import json
        merged = {}
        for f in ("machine.json", "filament.json", "process.json"):
            merged.update({k: v for k, v in json.load(open(Path(settings_dir) / f)).items()})
        files["Metadata/project_settings.config"] = json.dumps(merged, indent=4)
    pngs = {"Metadata/plate_1.png": _png(_thumb(meshes, 512)),
            "Metadata/plate_no_light_1.png": _png(_thumb(meshes, 512, light=False)),
            "Metadata/top_1.png": _png(_thumb(meshes, 512)),
            "Metadata/pick_1.png": _png(_thumb(meshes, 512, light=False)),
            "Metadata/plate_1_small.png": _png(_thumb(meshes, 128))}
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for n, s in files.items():
            z.writestr(n, s)
        for n, b in pngs.items():
            z.writestr(n, b)
    return dst


if __name__ == "__main__":
    import sys
    print(build(sys.argv[3:], sys.argv[1], sys.argv[2]))
