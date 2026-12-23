# Report: 3D classification of Annex 1 (function alignment) and Annex 2 (geometry alignment)

Date: 23 December 2026. Branch: `feedback_processing`.

## 1. Purpose

The previous Annex 1 marked 3D support with two shades of blue and bold text. It took that marking from each project's own list of "3D functions". This report records how the new classification was determined and which corrections came out of it.

## 2. Categories (Annex 1)

| Colour | Category | Definition |
|---|---|---|
| `#ffbf47` (dark amber) | Real 3D | The result depends on the Z values: the XY result or the numeric result changes when only Z changes. |
| `#ffe08a` (amber) | Z-preserving | The function accepts 3D and keeps (or interpolates) the Z values, but does not use them in the computation. |
| `#fff6d6` (light amber) | 2D on 3D input | The function accepts 3D, but ignores or drops Z. |
| no colour | 2D only / not classified | |

Rows with at least one real 3D or Z-preserving cell stay in the main table. The other rows go into a collapsed block "…: 2D functions and 2D functions on 3D input". The GeoSPARQL column is not coloured, because it is the standard and not an implementation.

## 3. Method

Each function was run in Docker on two 3D geometries with **the same XY and a different Z** (polygon, line, point, non-planar polygon, multipoint and, for PostGIS, solid). The results were then compared:

- the XY result or the numeric result differs → real 3D
- the result contains Z and Z follows the input → Z-preserving
- no Z in the result, or the result is independent of Z → 2D on 3D input

| Implementation | Version tested | Container |
|---|---|---|
| PostGIS | 3.6.4 with SFCGAL 2.0.0, GEOS 3.14.1 | `postgis/postgis:18-3.6` (`gs3d-postgis`) |
| H2GIS | 2.2.7 | eclipse-temurin:21-jdk |
| SpatiaLite | 5.1.0 (GEOS 3.13.1, RTTOPO 1.1.0, PROJ 9.6) | python:3.12-slim with mod_spatialite (`gs3d-spatialite`) |
| OpenCASCADE | OCCT 8.0.1 via the OCP Python bindings (`cadquery-ocp` 8.0.1) | python:3.12-slim (`gs3d-occ`) |
| CGAL | 6.0.1 (Debian `libcgal-dev`), C++ with g++ 14 and Eigen | debian:trixie (`gs3d-cgal`) |

Where the generic test could not call a function (wrong signature, SRID required, and so on), or where the test was not suitable (accessors such as `ST_Z` or `PointN` on the first vertex), the category was set by hand after a manual test. These overrides are in `rewrite.py` (PostGIS, H2GIS) and `sl_override.json` (SpatiaLite).

Conventions:
- Accessors and metadata that return Z (`ST_Z`, `ST_ZMin`, `ST_CoordDim`, `Is3D`, …) count as **Z-preserving**, not real 3D.
- Transformations and extrusions with a Z parameter (translate, scale, extrude, prism) count as **real 3D**, because they compute new Z values. This applies to all columns (for example PostGIS `ST_Translate`, H2GIS `ST_Extrude`, OCC `BRepPrimAPI_MakePrism`, CGAL `extrude_mesh`). Measured strictly, a vertical extrusion only changes Z.

For the geometry kernels the generic input pairs are not always discriminating, so a dedicated input pair was designed per function, again with the same XY and a different Z. Examples: two boxes with the same footprint and a different height; a flat versus a tilted planar face; a second operand that is only lifted in Z (overlap versus no overlap); a gap or a shared edge that exists only in Z (sewing, stitching, closedness, validity); nested versus separated components (`does_bound_a_volume`); a Delaunay configuration that flips with the height of two points.

## 4. Explanation of the st_asgeojson question

`st_asgeojson` was blue for PostGIS and H2GIS because those projects list it in their own "3D functions" list. SpatiaLite has no such list, so its cell stayed uncoloured, and GeoSPARQL is the standard itself. The tests show that SpatiaLite `AsGeoJSON` (and, for example, PostGIS `ST_AsText`) keep Z as well. In the new version all of these are **Z-preserving** in every column.

## 5. Corrections in Annex 1

### Renamed functions (PostGIS, old name → current)
st_force_3d → ST_Force3D, st_force_3dz → ST_Force3DZ, st_force_3dm → ST_Force3DM, st_force_4d → ST_Force4D, st_force_collection → ST_ForceCollection, st_forcerSFS → ST_ForceSFS, ForcePolygonCCW/CW → ST_ForcePolygonCCW/CW, st_shift_longitude → ST_ShiftLongitude, st_makebox3d → ST_3DMakeBox, st_line_interpolate_point → ST_LineInterpolatePoint, st_line_substring → ST_LineSubstring, st_line_locate_point → ST_LineLocatePoint, swapordinates → ST_SwapOrdinates, CG_ChaikinWmooting (typo) → ST_ChaikinSmoothing, st_point_inside_circle → ST_PointInsideCircle, st_perimeter3d → ST_3DPerimeter, st_length_spheroid / st_length3d_spheroid → ST_LengthSpheroid, st_length2d_spheroid → ST_Length2DSpheroid, 3DMaxDistance → ST_3DMaxDistance, st_locate_along_measure → ST_LocateAlong, st_locate_between_measures → ST_LocateBetween, st_distance_sphere → ST_DistanceSphere, st_distance_spheroid → ST_DistanceSpheroid, st_extent3d → ST_3DExtent, st_estimated_extent → ST_EstimatedExtent, st_mem_size → ST_MemSize, CG_AlphaWrapping → CG_3DAlphaWrapping.

H2GIS: st_tessellate → ST_Tesselate (H2GIS spelling).

### Removed or without documentation
- PostGIS `st_accum` no longer exists. It is kept in the table without a link.
- PostGIS `ST_Length2DSpheroid` exists, but has no documentation page of its own.
- PostGIS `st_extrude` is deprecated. It now links to the CG_Extrude page.
- `CG_Simplify` and `CG_3DAlphaWrapping` need SFCGAL 2.1 and could not be tested with 2.0. They are classified from documentation.

### Previously blue, now 2D on 3D input
PostGIS `GeometryType`/`ST_GeometryType`, `CG_Orientation`, `CG_Visibility`; SpatiaLite `GeometryType`.

### Notable results
- `ST_Transform` (PostGIS) is real 3D with a 3D CRS. In H2GIS it drops Z. In SpatiaLite it keeps Z, but the database used in the test did not contain a 3D CRS.
- GEOS overlays (union, difference, intersection) keep or interpolate Z, so they are Z-preserving, not real 3D. Only the SFCGAL `CG_3D…` variants are real 3D.
- `ST_Length2DSpheroid` and the CPA functions (`ST_DistanceCPA`, `ST_CPAWithin`, `ST_ClosestPointOfApproach`) turn out to use Z.
- H2GIS: the triangle functions, `ST_Drape`, `ST_SVF` and `ST_Extrude` are real 3D.
- SpatiaLite: real 3D are `ST_3DDistance`, `ST_3DLength`, `ST_3DMaxDistance`, `UpHillHeight`, `DownHillHeight`, `UpDownHeight`, and (because node matching happens in 3D) `LinesCutAtNodes` and `SnapAndSplit`.
- SpatiaLite functions without the `ST_` prefix sometimes collide with SQLite built-ins, for example `Length()` is the string length. That is why the test always tried `ST_<name>` first.

### Links
279 links were added (PostGIS and H2GIS documentation pages, and the GeoSPARQL definitions). For example, H2GIS `ST_ConvexHull` now links to https://h2gis.readthedocs.io/en/latest/ST_ConvexHull.html.

### Names in the GeoSPARQL column that are not GeoSPARQL functions
These names do not appear in the GeoSPARQL vocabularies (ogc-geosparql repo, `geosparql-next/rdf/vocabularies`). They have no link, and Thomas may want to look at them:
geof:easting, geof:northing, geof:endPoint, geof:startPoint, geof:exteriorRing, geof:interiorRingN, geof:isClosed, geof:isRing, geof:m, geof:x, geof:y, geof:z, geof:numInteriorRing, geof:numPatches, geof:numPoints, geof:pointN, geof:transformCRS84 (and, as found earlier, asEWKB and asGeoCode).

## 6. OpenCASCADE and CGAL results (Annex 1)

Tested functions and outcome (R = real 3D, Z = Z-preserving, D = 2D on 3D input):

| OpenCASCADE | | CGAL | |
|---|---|---|---|
| BRepAlgoAPI_Cut / Fuse / Common / Section / Splitter | R | corefine_and_compute_difference / union / intersection, split | R |
| BRepBuilderAPI_Sewing | R | stitch_borders | R |
| BRepBuilderAPI_MakeSolid | Z | Nef_polyhedron_3 (from mesh, boundary()) | Z |
| BRepPrimAPI_MakePrism | Z (R by convention) | extrude_mesh | Z (R by convention) |
| BRepPrimAPI_MakeRevol | R | Aff_transformation_3 (rotation) | R |
| gp_Trsf + BRepBuilderAPI_Transform | R | Nef_polyhedron_3 (symmetric_difference, ==, <=, >=) | R |
| BRepOffsetAPI_MakeThickSolid / MakeOffsetShape / MakeOffset | R | minkowski_sum_3 | R |
| ShapeAnalysis_FreeBounds | Z | reverse_face_orientations | Z |
| ShapeFix_Shape | Z | triangulate_faces | Z |
| BRepMesh_IncrementalMesh | Z | edge_collapse | R |
| Bnd_Box (Add, AddOptimal) | Z | bounding_box, Iso_cuboid_3 | Z |
| Bnd_OBB | R | oriented_bounding_box, Min_sphere_of_spheres_d | R |
| BRepClass3d_SolidClassifier | R | Side_of_triangle_mesh | R |
| BRepExtrema_DistShapeShape | R | squared_distance, AABB_tree (distance, closest point, do_intersect) | R |
| BRepGProp (surface, linear, volume) | R | area, volume, approximate_symmetric_Hausdorff_distance, Surface_mesh_shortest_path | R |
| GProp_GProps (centre of mass) | R | centroid: points Z, closed triangle mesh R | Z / R |
| BRep_Tool::IsClosed | R | is_closed (combinatorial) | D |
| GeomLib_IsPlanarSurface | R | does_bound_a_volume, does_self_intersect, self_intersections | R |
| BRepCheck_Analyzer | R | do_intersect, intersection (kernel primitives) | R |
| | | convex_hull_3, Delaunay_triangulation_3, alpha_wrap_3 | R |
| | | poisson_surface_reconstruction_delaunay, extract_mean_curvature_flow_skeleton | R |

Not tested, classified from the documentation:
- `bounded_error_Frechet_distance` and `Conforming_constrained_Delaunay_triangulation_3`: only available from CGAL 6.1.
- `Polygonal_surface_reconstruction`: needs an external MIP solver (SCIP or GLPK).
- `extrude_skeleton`: the input is a 2D polygon, so the Z method does not apply; the output is 3D.
- `BRepClass_FaceClassifier`: works in the parameter space of a face (2D); the cell is real 3D because of `BRepClass3d_SolidClassifier`.
- 2D-only classes and functions (CGAL `_2`, for example `convex_hull_2`, `Polygon_repair`, `Voronoi_diagram_2`) stay without colour.

A cell with several parts gets the highest category of its parts.

Changes compared with the previous marking (all previously "blue", now):
- Z-preserving: OCC `ShapeAnalysis_FreeBounds`, `Bnd_Box` + `BRepBndLib` (twice), `BRepMesh_IncrementalMesh`, `ShapeFix_Shape`; CGAL `Polygon_2::reverse_orientation` + `reverse_face_orientations`, `Nef_polyhedron_2` + `Nef_polyhedron_3` (boundary()), `bounding_box` + `Bbox_2` (twice), `Nef_polyhedron_3` (from a closed polygon mesh), `triangulate_faces`, `Iso_cuboid_3`.
- 2D on 3D input: CGAL `is_closed` (meshes without border edges), which is purely combinatorial.

### IsClosed in the other columns
Prompted by the OCC result, `IsClosed` was retested with a line that is closed in XY but open in Z (`LINESTRING Z (0 0 0, 10 0 0, 10 10 0, 0 0 5)`):
- PostGIS `ST_IsClosed` → false, SpatiaLite `ST_IsClosed` → false: both take Z into account, now **real 3D**.
- H2GIS `ST_IsClosed` → true: ignores Z, stays 2D on 3D input.
- `ST_IsRing` returns true in PostGIS, SpatiaLite and H2GIS: ignores Z.

## 7. Annex 2 (geometry alignment)

Same form as Annex 1, but without colours. Cells were split into parts:
- **2D-only** (into a collapsed block "…: 2D geometry types" per table): OpenCASCADE `Geom2d_*` and `gp_*2d`, CGAL classes ending in `_2`, and IFC/STEP entities ending in `2D`/`_2d` (for example `IfcAxis2Placement2D`, `IfcCartesianPointList2D`, `offset_curve_2d`, `brep_2d`).
- **3D or dimension-independent** (stays in the main table): everything else, including ISO 19107, GML and WKT, which are dimension-independent.
- In the 2D block the ISO 19107 name is repeated so the alignment stays readable.
- Exception: `Delaunay_triangulation_2 + Projection_traits_xy_3` (GM_Tin) is a 2.5D TIN and stays together in the main table.
- Fixed: `Geom2d_/Geom_VectorWithMagnitude` were in the STEP column, and are now in the OpenCascade column.
- Check: all link texts from the original are still present, and only the captions and the repeated ISO names were added.

## 8. Doubtful cases / points of attention

- The kernel tests use one hand-made input pair per function. A Z-preserving result means that no Z dependence was found with that input; another input may still reveal one.
- Extrusions: see the convention in section 3.
- `st_orderingequals` counts as real 3D because the comparison takes Z into account. That is correct by definition, but it is a comparison, not a computation.
- The `<mark>` note at the top of Annex 1 (points 1–4) has been left in place. Point 1 ("not define a new group but reference the groups…") is partly at odds with the new four-category split. The source lists are still referenced under "Based on".
- Section title "Geometric Agggregates" in Annex 2 contains a typo (already present before).

## 9. Test scripts

The test scripts are not part of this repository. They were: `pg_test.py` (PostGIS), `H2Test.java` / `H2Manual.java` (H2GIS), `sl_test.py` / `sl_driver.py` with `sl_override.json` (SpatiaLite), `occ_test.py` (OpenCASCADE), `cgal_test.cpp` (CGAL), `rewrite.py` and `kernel_apply.py` (Annex 1) and `geo2d.py` (Annex 2).
