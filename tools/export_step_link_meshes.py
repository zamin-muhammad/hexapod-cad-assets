#!/usr/bin/env python3
"""Export STEP-derived visual meshes in the current URDF link frames."""

from __future__ import annotations

import math
import re
import struct
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import numpy as np

from OCP.BRep import BRep_Builder
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.Bnd import Bnd_Box
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.StlAPI import StlAPI_Writer
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopoDS import TopoDS_Compound
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_DocumentTool


ROOT = Path(__file__).resolve().parents[1]
STEP_PATH = ROOT / "cad/Hexapod_Step.STEP"
URDF_PATH = ROOT / "generated_meshes/hexapod_final_high_detail.urdf"
OUT_DIR = ROOT / "generated_meshes/step"
GLOBAL_DIR = ROOT / "reports/step_link_meshes_global"


def clean_name(name: str) -> str:
    return name.replace("\x82", "e").replace("_Defaut", "").replace("_Dafaut", "")


def label_name(label: TDF_Label) -> str:
    attr = TDataStd_Name()
    if label.FindAttribute(TDataStd_Name.GetID_s(), attr):
        return clean_name(attr.Get().ToExtString())
    return ""


def referred(shape_tool, label: TDF_Label) -> TDF_Label:
    ref = TDF_Label()
    if shape_tool.GetReferredShape_s(label, ref):
        return ref
    return label


def bbox(shape) -> tuple[float, float, float, float, float, float]:
    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box)
    return box.Get()


def bbox_center(shape) -> np.ndarray:
    b = bbox(shape)
    return np.array([(b[0] + b[3]) / 2.0, (b[1] + b[4]) / 2.0, (b[2] + b[5]) / 2.0])


def make_compound(shapes: list) -> TopoDS_Compound:
    builder = BRep_Builder()
    compound = TopoDS_Compound()
    builder.MakeCompound(compound)
    for shape in shapes:
        builder.Add(compound, shape)
    return compound


def write_stl(shape, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mesh = BRepMesh_IncrementalMesh(shape, 0.35, False, 0.35, True)
    mesh.Perform()
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    if not writer.Write(shape, str(path)):
        raise RuntimeError(f"Failed to write {path}")


def read_binary_stl(path: Path) -> tuple[bytes, np.ndarray]:
    data = path.read_bytes()
    if len(data) < 84:
        raise ValueError(f"STL too small: {path}")
    tri_count = struct.unpack("<I", data[80:84])[0]
    vertices = np.empty((tri_count, 3, 3), dtype=np.float64)
    offset = 84
    for i in range(tri_count):
        offset += 12
        vertices[i] = np.array(struct.unpack("<9f", data[offset : offset + 36])).reshape(3, 3)
        offset += 38
    return data[:80], vertices


def write_binary_stl(path: Path, vertices: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        header = b"Generated from Hexapod_Step.STEP".ljust(80, b" ")
        f.write(header)
        f.write(struct.pack("<I", len(vertices)))
        for tri in vertices:
            normal = np.cross(tri[1] - tri[0], tri[2] - tri[0])
            norm = np.linalg.norm(normal)
            if norm > 0:
                normal = normal / norm
            f.write(struct.pack("<3f", *normal.astype(np.float32)))
            f.write(struct.pack("<9f", *tri.reshape(-1).astype(np.float32)))
            f.write(struct.pack("<H", 0))


def rot_from_rpy(rpy: np.ndarray) -> np.ndarray:
    r, p, y = rpy
    cr, sr = math.cos(r), math.sin(r)
    cp, sp = math.cos(p), math.sin(p)
    cy, sy = math.cos(y), math.sin(y)
    rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    return rz @ ry @ rx


def parse_vec(text: str | None) -> np.ndarray:
    if not text:
        return np.zeros(3)
    return np.array([float(x) for x in text.split()], dtype=np.float64)


def urdf_link_transforms_mm(urdf_path: Path) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    tree = ET.parse(urdf_path)
    root = tree.getroot()
    joints_by_parent: dict[str, list[tuple[str, np.ndarray, np.ndarray]]] = defaultdict(list)
    for joint in root.findall("joint"):
        parent = joint.find("parent").attrib["link"]
        child = joint.find("child").attrib["link"]
        origin = joint.find("origin")
        xyz = parse_vec(origin.attrib.get("xyz")) * 1000.0 if origin is not None else np.zeros(3)
        rpy = parse_vec(origin.attrib.get("rpy")) if origin is not None else np.zeros(3)
        joints_by_parent[parent].append((child, xyz, rpy))

    transforms: dict[str, tuple[np.ndarray, np.ndarray]] = {"base_link": (np.eye(3), np.zeros(3))}
    stack = ["base_link"]
    while stack:
        parent = stack.pop()
        parent_r, parent_t = transforms[parent]
        for child, xyz, rpy in joints_by_parent.get(parent, []):
            child_r = parent_r @ rot_from_rpy(rpy)
            child_t = parent_t + parent_r @ xyz
            transforms[child] = (child_r, child_t)
            stack.append(child)
    return transforms


def load_xcaf():
    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    app.NewDocument(TCollection_ExtendedString("MDTV-XCAF"), doc)
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    status = reader.ReadFile(str(STEP_PATH))
    if str(status).split(".")[-1] != "IFSelect_RetDone":
        raise RuntimeError(f"STEP read failed: {status}")
    reader.Transfer(doc)
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    free = TDF_LabelSequence()
    shape_tool.GetFreeShapes(free)
    if free.Length() != 1:
        raise RuntimeError(f"Expected one free root shape, got {free.Length()}")
    # Keep doc alive for as long as labels/shape_tool are used.
    return doc, shape_tool, free.Value(1)


def get_components(shape_tool, label: TDF_Label) -> list[TDF_Label]:
    seq = TDF_LabelSequence()
    shape_tool.GetComponents_s(label, seq)
    return [seq.Value(i) for i in range(1, seq.Length() + 1)]


def classify_child(index: int, name: str, center: np.ndarray, anchors: dict[str, np.ndarray]) -> str:
    if index in {2, 3, 4, 9}:
        return "base"
    if index in {1, 6, 7, 8, 10}:
        return "coxa"
    if index in {5, 27, 28, 30, 31} or "Femur Bracket" in name:
        return "femur"
    if index in {29, 36} or "Tibia Assembly" in name or "Tibia Bracket" in name:
        return "tibia"

    distances = {k: float(np.linalg.norm(center - v)) for k, v in anchors.items()}
    return min(distances, key=distances.get)


def transform_stl_to_link(global_path: Path, local_path: Path, link_r: np.ndarray, link_t: np.ndarray) -> None:
    _, vertices = read_binary_stl(global_path)
    local = (vertices.reshape(-1, 3) - link_t) @ link_r
    write_binary_stl(local_path, local.reshape(vertices.shape))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    GLOBAL_DIR.mkdir(parents=True, exist_ok=True)
    transforms = urdf_link_transforms_mm(URDF_PATH)
    _doc, shape_tool, root_label = load_xcaf()

    top_components = get_components(shape_tool, root_label)
    if len(top_components) != 7:
        raise RuntimeError(f"Expected 7 top-level components, got {len(top_components)}")

    body_component = top_components[1]
    base_shapes = [shape_tool.GetShape_s(body_component)]
    leg_component_data = []

    coxa_targets = {}
    tree = ET.parse(URDF_PATH)
    for joint in tree.getroot().findall("joint"):
        name = joint.attrib["name"]
        match = re.fullmatch(r"coxa_joint_(\d)", name)
        if match:
            origin = joint.find("origin")
            xyz = parse_vec(origin.attrib.get("xyz")) * 1000.0
            coxa_targets[int(match.group(1))] = xyz[:2]

    for top_component in [top_components[0], *top_components[2:]]:
        top_location = shape_tool.GetLocation_s(top_component)
        leg_ref = referred(shape_tool, top_component)
        leg_children = get_components(shape_tool, leg_ref)
        if not leg_children:
            continue
        assembly_ref = referred(shape_tool, leg_children[0])
        children = get_components(shape_tool, assembly_ref)
        if len(children) < 36:
            continue

        first_wheel_shape = shape_tool.GetShape_s(children[0]).Moved(top_location)
        second_wheel_shape = shape_tool.GetShape_s(children[4]).Moved(top_location)
        third_wheel_shape = shape_tool.GetShape_s(children[28]).Moved(top_location)
        coxa_center = bbox_center(first_wheel_shape)
        femur_center = bbox_center(second_wheel_shape)
        tibia_center = bbox_center(third_wheel_shape)
        anchors = {
            "base": coxa_center,
            "coxa": (coxa_center + femur_center) / 2.0,
            "femur": (femur_center + tibia_center) / 2.0,
            "tibia": tibia_center + (tibia_center - femur_center) * 0.75,
        }

        nearest_leg = min(
            coxa_targets,
            key=lambda leg: float(np.linalg.norm(coxa_center[:2] - coxa_targets[leg])),
        )

        groups: dict[str, list] = {"coxa": [], "femur": [], "tibia": []}
        for idx, child in enumerate(children, start=1):
            child_ref = referred(shape_tool, child)
            name = label_name(child_ref)
            shape = shape_tool.GetShape_s(child).Moved(top_location)
            center = bbox_center(shape)
            group = classify_child(idx, name, center, anchors)
            if group == "base":
                base_shapes.append(shape)
            else:
                groups[group].append(shape)

        leg_component_data.append((nearest_leg, coxa_center, groups))

    used_legs = sorted(leg for leg, _, _ in leg_component_data)
    if used_legs != [1, 2, 3, 4, 5, 6]:
        raise RuntimeError(f"Could not map all STEP legs to URDF legs: {used_legs}")

    all_groups: dict[str, list] = {"base_link": base_shapes}
    for leg, _coxa_center, groups in leg_component_data:
        for group_name, shapes in groups.items():
            all_groups[f"{group_name}_{leg}"] = shapes

    for link, shapes in sorted(all_groups.items()):
        if not shapes:
            raise RuntimeError(f"No STEP shapes assigned to {link}")
        compound = make_compound(shapes)
        global_path = GLOBAL_DIR / f"{link}.stl"
        local_path = OUT_DIR / f"{link}.stl"
        write_stl(compound, global_path)
        link_r, link_t = transforms[link]
        transform_stl_to_link(global_path, local_path, link_r, link_t)
        print(f"{link}: {len(shapes)} STEP components -> {local_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
