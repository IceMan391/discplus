# Disc+ Primitive

A disc, ring, track and rounded-rectangle mesh primitive for Blender.

Disc+ Primitive (DiscPlus) adds **Disc+** to the Add Mesh menu: a flat disc with an inner radius, ring and rotation segments, slicing, straight extensions, and a choice of center fill, including an all-quad grid.

![Disc+ Primitive: Fan, Grid and N-gon fills, slices, Extend and Radial UVs](images/title.jpg)

## Features

- **Inner and outer radius:** make a solid disc or a ring with a hole.
- **Disc and rotation segments:** control the number of rings and the segments around the shape.
- **Extend X / Extend Y:** add straight sections to turn a disc into a track (stadium) shape or a rounded rectangle.
- **Center fill:** choose **Fan**, **N-gon** or **Quad Grid**. Quad Grid gives you all-quad topology with no poles.
- **Slice:** create part of a disc, from any start angle to any end angle.
- **Orientation:** face the shape along ±X, ±Y or ±Z.
- **UVs:** planar, or radial: the ring unrolls into a strip so textures follow the shape.
- **Works in Edit Mode:** add the shape straight into the mesh you're editing.

### Segments, slices and holes

Set an **Inner Radius** for a hole, **Disc Segments** for the rings from inside to outside, and **Rotation Segments** for the divisions around the shape. **Slice** keeps only part of the disc, from any start angle to any end angle, including ranges that cross 0°.

![Segments, slices and holes](images/slice.png)

### Extend: tracks and rounded rectangles

Extend X and Extend Y add straight sections, turning a disc into a track shape or a rounded rectangle. Straight sections get the same segment spacing as the curves, and every center fill works with them.

![Extend with Fan, Quad Grid and N-gon fills](images/extend.png)

Add an Inner Radius and you get a rounded frame, with even quads all the way around:

![Rounded frames in one step](images/frame.png)

## Installation

**From Blender Extensions (recommended)**
In Blender, go to **Edit → Preferences → Get Extensions**, search for **Disc+ Primitive** and click **Install**.

**From a file**
1. Download the latest `discplus-x.x.x.zip` from [Releases](../../releases).
2. In Blender, go to **Edit → Preferences → Add-ons**.
3. Open the dropdown at the top right, choose **Install from Disk…** and select the zip.

Requires Blender 4.2 or newer.

## Usage

In the 3D Viewport, press **Shift+A → Mesh → Disc+**. Then open the **Adjust Last Operation** panel at the bottom left to change the settings.

<img src="images/panel.png" alt="The Disc+ settings panel" width="300">

## Settings

| Setting | What it does |
|---|---|
| **Inner Radius** | Size of the hole in the center. 0 gives a solid disc. |
| **Outer Radius** | Outer size of the shape. |
| **Disc Segments** | Number of rings from the inside to the outside. With Quad Grid, the number of loops around the grid. |
| **Rotation Segments** | Number of segments around the shape. |
| **Extend X / Extend Y** | Adds a straight section along that axis. 0 keeps the shape round. |
| **Center Fill** | How a solid disc (Inner Radius 0) is filled: Fan, N-gon or Quad Grid. |
| **Core Size** | Size of the center grid when using Quad Grid. |
| **Orientation** | The direction the shape faces. |
| **Slice / From / To** | Creates only part of the disc, between two angles. |
| **UVs** | None, Planar (top-down), or Radial (unrolls the ring into a strip; needs an Inner Radius). |
| **Keep Proportions** | Radial only: scales U to the real length so square textures stay square and tile. |
| **Whole Repeats** | Radial with Keep Proportions: rounds to a whole number of repeats so tiling textures meet cleanly at the seam. |

### Center fill

![Center fill options: Fan, Quad Grid and N-gon](images/center-fill.png)

- **Fan:** triangles meet at the center. This is the classic disc layout.
- **N-gon:** a single face closes the center. It's lightweight and works well for booleans, Solidify, inset and extrude.
- **Quad Grid:** a grid of quads in the middle, surrounded by loops that follow the outer shape. All the faces are quads, so it subdivides and deforms cleanly.

### Radial UVs

Radial UVs unroll the ring into a strip, so textures such as text, dashes or gradients follow the shape. Radial UVs need an **Inner Radius**: solid shapes automatically use Planar UVs, so the whole face can be textured and painted as one image.

![Text wrapped around a ring with Radial UVs](images/radial-uv.png)

- **How it maps:** U runs clockwise around the shape, starting at +X (marked as a seam); V runs from the inner edge (0) to the outer edge (1).
- **Strip ratio:** in Radial mode the panel shows the strip's length-to-width ratio. For text, logos or other artwork that should wrap exactly once, make the texture in that ratio (e.g. 18 : 1 → 4096 × 228) and leave Keep Proportions off. Square textures suit seamless repeating patterns with Keep Proportions on.
- **Texture bending on rings:** each face of a ring is narrower at its inner edge than its outer edge, but is a rectangle in the UV strip, so straight lines in a texture can bend slightly across a face. This is normal in any 3D software. For a clean result, use 3–4 **Disc Segments** and more **Rotation Segments** (e.g. 64), or add a Subdivision Surface modifier (Catmull-Clark, level 2 or more), which also rounds off the outline.

### Good to know

- When Extend X or Extend Y is set, **Rotation Segments** is rounded to a multiple of 4, so each corner gets an equal share. With Quad Grid, it is rounded to a multiple of 8.
- **Slice** is unavailable when an Extend value is set.
- **Quad Grid** uses Fan when Slice is on.

## Reporting issues

Found a bug or have an idea? Please open an [issue](../../issues). Include your Blender version and the settings you used.

## License

[GPL-3.0-or-later](LICENSE)
