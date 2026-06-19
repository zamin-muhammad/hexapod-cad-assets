# Mesh Assignment Report

URDF: `generated_meshes/hexapod_final_high_detail.urdf`

ROS package URDF: `generated_meshes/hexapod_final_high_detail.urdf`

## Current Status

- The URDF now uses STEP-derived STL visual meshes exported from `Hexapod_Step.STEP`.
- A decimated lite URDF is also available for smoother RViz/Gazebo viewing: `hexapod_final_lite.urdf`.
- Joint hierarchy, joint origins, axes, limits, inertials, and collision geometry were preserved.
- The previous approximate visual URDF was backed up to `reports/hexapod_final.before_step_meshes.urdf`.
- The STEP export helper is `tools/export_step_link_meshes.py`.

## Verification

- Mesh path check: PASS, 19/19 mesh paths exist in the source package.
- Lite mesh path check: PASS, 19/19 mesh paths exist in the source package.
- Installed package mesh path check at generation time: PASS, 19/19 mesh paths existed in the ROS install tree.
- `check_urdf` parses successfully and preserves the 6-leg tree under `base_link`.
- `check_urdf` also parses the lite URDF successfully.
- ROS 2 package build: PASS with `colcon build --packages-select hexapod_description`.
- Launch smoke test: `robot_state_publisher` reached `Robot initialized`. The sandbox blocked DDS socket creation, so the command was stopped with `timeout`; this is an execution-environment issue, not a URDF XML/mesh path issue.
- Root-link inertia warning remains from KDL/robot_state_publisher. I did not add a dummy root link because that would alter the requested hierarchy.

## Missing Mesh Paths

- None

## Unmatched Links

- None

## Unused Original Thingiverse STL Files

The loose Thingiverse STL files are no longer referenced directly by the URDF visuals. They were replaced by link-frame meshes generated from the STEP assembly because the loose STL exports were not already in usable URDF link frames.

- `Body_Bottom_Plate.stl`
- `Body_Riser.stl`
- `Body_Top_Plate.stl`
- `Femur_Bracket.stl`
- `Femur_Bracket_End_Cap.stl`
- `Receiver_Holder.stl`
- `SBEC_Holder.stl`
- `Servo_Bearing_Center.stl`
- `Servo_Mount.stl`
- `Tibia_Base_Plate.stl`
- `Tibia_Bracket.stl`
- `Tibia_Bracket_End_Cap.stl`
- `Tibia_Foot_Bumper.stl`
- `Tibia_Foot_Plate.stl`
- `Tibia_Side_1.stl`
- `Tibia_Side_2.stl`
- `Tibia_Spacer_Tube.stl`
- `Wire_Guide.stl`

## Link To Mesh Assignments

| Link | URDF visual mesh path | Source |
|---|---|---|
| `base_link` | `package://hexapod_description/meshes/step/base_link.stl` | STEP body assembly plus fixed coxa-servo-side components |
| `coxa_1` | `package://hexapod_description/meshes/step/coxa_1.stl` | STEP leg components assigned to `coxa_1` |
| `femur_1` | `package://hexapod_description/meshes/step/femur_1.stl` | STEP leg components assigned to `femur_1` |
| `tibia_1` | `package://hexapod_description/meshes/step/tibia_1.stl` | STEP leg components assigned to `tibia_1` |
| `coxa_2` | `package://hexapod_description/meshes/step/coxa_2.stl` | STEP leg components assigned to `coxa_2` |
| `femur_2` | `package://hexapod_description/meshes/step/femur_2.stl` | STEP leg components assigned to `femur_2` |
| `tibia_2` | `package://hexapod_description/meshes/step/tibia_2.stl` | STEP leg components assigned to `tibia_2` |
| `coxa_3` | `package://hexapod_description/meshes/step/coxa_3.stl` | STEP leg components assigned to `coxa_3` |
| `femur_3` | `package://hexapod_description/meshes/step/femur_3.stl` | STEP leg components assigned to `femur_3` |
| `tibia_3` | `package://hexapod_description/meshes/step/tibia_3.stl` | STEP leg components assigned to `tibia_3` |
| `coxa_4` | `package://hexapod_description/meshes/step/coxa_4.stl` | STEP leg components assigned to `coxa_4` |
| `femur_4` | `package://hexapod_description/meshes/step/femur_4.stl` | STEP leg components assigned to `femur_4` |
| `tibia_4` | `package://hexapod_description/meshes/step/tibia_4.stl` | STEP leg components assigned to `tibia_4` |
| `coxa_5` | `package://hexapod_description/meshes/step/coxa_5.stl` | STEP leg components assigned to `coxa_5` |
| `femur_5` | `package://hexapod_description/meshes/step/femur_5.stl` | STEP leg components assigned to `femur_5` |
| `tibia_5` | `package://hexapod_description/meshes/step/tibia_5.stl` | STEP leg components assigned to `tibia_5` |
| `coxa_6` | `package://hexapod_description/meshes/step/coxa_6.stl` | STEP leg components assigned to `coxa_6` |
| `femur_6` | `package://hexapod_description/meshes/step/femur_6.stl` | STEP leg components assigned to `femur_6` |
| `tibia_6` | `package://hexapod_description/meshes/step/tibia_6.stl` | STEP leg components assigned to `tibia_6` |

## Lite Mesh Variant

| Variant | Mesh directory | Triangle count | Mesh size |
|---|---|---:|---:|
| High detail | `meshes/step/` | 3606998 | 172.0 MiB |
| Lite/default | `meshes/step_lite/` | 358817 | 17.1 MiB |

The public ROS repo keeps `hexapod_final_lite.urdf` as the default lightweight model. The high-detail mesh set is archived here under `generated_meshes/`.

## Diagnostics

- STEP assembly assessment: `reports/step_assembly_assessment.md`
- Updated top-down zero-pose projection: `reports/urdf_step_zero_pose_top_projection.jpg`
- Global intermediate STEP mesh exports: `reports/step_link_meshes_global/`
- Previous approximate visual URDF: `reports/hexapod_final.before_step_meshes.urdf`
- Original pre-mesh URDF backup: `reports/hexapod_final.before_meshes.urdf`
