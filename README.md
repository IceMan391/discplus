# DiscPlus
Disc, ring, track and rounded-rectangle mesh primitive for Blender

DiscPlus adds Disc+ to the Add Mesh menu: a flat disc with an inner radius, ring and rotation segments, slicing, straight extensions, and a choice of center fill, including an all-quad grid.
<!-- Replace with your listing image -->
DiscPlus center fill options: Fan, N-gon and Quad Grid

Features
Inner and outer radius: make a solid disc or a ring with a hole.
Disc and rotation segments: control the number of rings and the segments around the shape.
Extend X / Extend Y: add straight sections to turn a disc into a track (stadium) shape or a rounded rectangle.
Center fill: choose Fan, N-gon or Quad Grid. Quad Grid gives you all-quad topology with no poles.
Slice: create part of a disc, from any start angle to any end angle.
Orientation: face the shape along ±X, ±Y or ±Z.
UVs: generate a planar UV map.
Works in Edit Mode: add the shape straight into the mesh you're editing.

Installation
From Blender Extensions (recommended) In Blender, go to Edit → Preferences → Get Extensions, search for DiscPlus and click Install.
From a file
Download the latest discplus-x.x.x.zip from Releases.
In Blender, go to Edit → Preferences → Add-ons.
Open the dropdown at the top right, choose Install from Disk… and select the zip.

Requires Blender 4.2 or newer.

Usage
In the 3D Viewport, press Shift+A → Mesh → Disc+. Then open the Adjust Last Operation panel at the bottom left to change the settings.

Settings
Setting	What it does
Inner Radius	Size of the hole in the center. 0 gives a solid disc.
Outer Radius	Outer size of the shape.
Disc Segments	Number of rings from the inside to the outside. With Quad Grid, the number of loops around the grid.
Rotation Segments	Number of segments around the shape.
Extend X / Extend Y	Adds a straight section along that axis. 0 keeps the shape round.
Center Fill	How a solid disc (Inner Radius 0) is filled: Fan, N-gon or Quad Grid.
Core Size	Size of the center grid when using Quad Grid.
Orientation	The direction the shape faces.
Slice / From / To	Creates only part of the disc, between two angles.
Generate UVs	Adds a planar UV map.
Center fill
Fan: triangles meet at the center. This is the classic disc layout.
N-gon: a single face closes the center. It's lightweight and works well for booleans, Solidify, inset and extrude.
Quad Grid: a grid of quads in the middle, surrounded by loops that follow the outer shape. All the faces are quads, so it subdivides and deforms cleanly.

Good to know
When Extend X or Extend Y is set, Rotation Segments is rounded to a multiple of 4, so each corner gets an equal share. With Quad Grid, it is rounded to a multiple of 8.
Slice is unavailable when an Extend value is set.
Quad Grid uses Fan when Slice is on.
Straight sections automatically get the same segment spacing as the curves, so the quads stay roughly even.
Reporting issues
Found a bug or have an idea? Please open an issue. Include your Blender version and the settings you used.

License
GPL-3.0-or-later

