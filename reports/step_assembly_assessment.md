# STEP Assembly Assessment

Source STEP: `cad/Hexapod_Step.STEP`

## What This File Is

- Format: STEP AP203 exported by SolidWorks 2020.
- Export timestamp in file header: `2026-05-09T05:41:13`.
- Entity count: 162812.
- Assembly occurrence count: 595 `NEXT_ASSEMBLY_USAGE_OCCURRENCE` records.
- Product definitions: 69.

## Top-Level Assembly

The root product is `Hexapod_Step`. It contains:

| STEP occurrence | Product definition | Product |
|---|---:|---|
| `#162218` | `PD#124675` | `Assembly - Leg_D...faut` |
| `#162219` | `PD#50330` | `Assembly - Body_D...faut` |
| `#162220` | `PD#112577` | `Assembly - Leg_1_D...faut` |
| `#162221` | `PD#154938` | `Assembly - Leg_2_D...faut` |
| `#162222` | `PD#112767` | `Assembly - Leg_3_D...faut` |
| `#162223` | `PD#90102` | `Assembly - Leg_4_D...faut` |
| `#162224` | `PD#12371` | `Assembly - Leg_5_D...faut` |

This confirms the robot is represented as one body assembly plus six leg assemblies.

## Confirmed Repeated Parts

| Product name from STEP | Occurrences |
|---|---:|
| `Servo Mount` | 18 |
| `Servo MG996R` | 18 |
| `Servo Wheel` | 18 |
| `Bearing Center` | 18 |
| `624Z Bearing` | 18 |
| `Tibia Assembly` | 6 |
| `Wire Guide` | 4 |
| `4-40 x 0.625` | 12 |
| `4-40 x 0.500` | 70 |
| `4-40 x 0.375` | 230 |
| `4-40 Nut` | 54 |
| `Blunt #2 0.25` | 72 |

Each leg assembly contains the expected 3-servo chain:

- 3 `Servo Mount`
- 3 `Servo MG996R`
- 3 `Servo Wheel`
- 3 `Bearing Center`
- 1 `Tibia Assembly`
- 2 femur bracket products
- 1 tibia bracket product
- hardware

## Important Limitation

The STEP is better than the loose STL files for understanding the assembly hierarchy, but it does not directly give us ready-to-use STL paths for every URDF link.

The printable Thingiverse STL files are not all represented as separate named STEP children. In particular:

- The body plate/riser printed files are mostly collapsed inside `Assembly - Body`.
- The tibia printed files are collapsed inside `Tibia Assembly`.
- The leg bracket variants appear as separate CAD products, but the printed STL set has generic files such as `Femur_Bracket.stl` and `Tibia_Bracket.stl`.

So the STEP confirms that the current visual grouping should be multi-part per link, but exact visual placement still needs either:

- a CAD kernel to triangulate/export the STEP subassemblies, or
- clean link-local mesh exports from SolidWorks/Fusion.

## Local CAD Tooling Check

Initial local tooling only had:

- `python3`
- `numpy`
- `scipy`
- `lxml`

CadQuery/OCCT was then installed into the workspace virtual environment:

- local CAD virtual environment
- CadQuery `2.7.0`
- CadQuery OCCT/OCP `7.8.1.1.post1`

That made it possible to load the STEP as CAD geometry, walk the named XCAF assembly tree, and export STEP-derived visual STL meshes.

## Mesh Export Result

The generated link-frame STL meshes are in:

- `generated_meshes/step/`

The updated URDF now points each visual mesh at those generated files.

## If Further Accuracy Is Needed

For an accurate URDF, export four visual meshes from SolidWorks/Fusion using the current URDF link frames:

| Desired mesh | Contents |
|---|---|
| `base_link_visual.stl` | body plates, risers, mounted coxa servo holders, receiver/SBEC/wire guide parts as desired |
| `coxa_link_visual.stl` | moving coxa-side parts for one canonical leg |
| `femur_link_visual.stl` | moving femur-side parts for one canonical leg |
| `tibia_link_visual.stl` | tibia assembly and distal parts for one canonical leg |

Recommended export convention:

- units: millimeters are fine if URDF uses `scale="0.001 0.001 0.001"`;
- mesh origin: exactly at that link's URDF frame;
- `+X`: points from the current joint toward the next joint;
- `+Y`: follows the femur/tibia revolute joint axis;
- `+Z`: completes a right-handed frame.

The current STEP-derived export is much better than the earlier hand-composed STL attempt. A SolidWorks/Fusion export would still be useful if the component-to-link grouping needs to be made fully authoritative rather than inferred from the assembly structure and component positions.
