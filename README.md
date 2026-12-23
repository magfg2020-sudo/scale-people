# Scale People

A free Blender add-on that puts people at true size into your scene, to show how big a building, room, product or set really is.

![People on the stairs and terrace of a white building](docs/hero.jpg)

## Install

Blender 4.2 or newer.

1. Download [`scale_people-1.0.0.zip`](release/scale_people-1.0.0.zip) (don't unpack it).
2. Drag it into Blender, or use *Edit > Preferences > Get Extensions > ⌄ > Install from Disk*.

## Use

1. Press **N** in the 3D Viewport and open the **Scale** tab.
2. Choose a person, or switch on **Different people**.
3. Press **Place with Clicks** and click on floors, stairs or terrain. Ctrl+Z removes the last one. Right click or Esc stops.

| Button | What it does |
|---|---|
| Place with Clicks | Each click puts a person there. Click a wall and they stand in front of it. |
| Add at 3D Cursor | One person at the cursor. Also in *Add > Scale Person*. |
| Change Selected | Another body, height, pose, clothes or colour for selected people. |
| Drop to Floor | Puts the feet on whatever is below. |

![Six people from 1.95 m to 1.10 m in front of lines half a metre apart](docs/heights.jpg)

The height is exact: 1.80 m is 1.80 m from sole to crown. A hat or bun adds a little.

![The eight poses](docs/poses.jpg)

Need a whole crowd? [Fill stairs or stands with people](https://magfg2020-sudo.github.io/people-silhouettes/crowd-on-stairs.html) with Geometry Nodes: steps and a free .blend file.

## Good to know

- Man, woman, child; 8 poses; coat, hat, hair bun. No faces or fingers.
- The people are still: no bones, no animation.
- About 2,200 triangles each. People who look the same share their mesh.
- Colours show in Material Preview and Rendered. In Solid view, choose *Object* as the colour.
- Heights assume 1 Blender unit is 1 m, the default.

## Need crowds, walking people or more poses?

[Silhouette People](https://verumcog.gumroad.com/l/silhouette-people) is our paid add-on ($9): 24 poses, posable bones, a walk cycle, and crowds that fill stairs, stands and terrain.

[![A crowd standing on the steps of an amphitheatre](docs/stands.jpg)](https://verumcog.gumroad.com/l/silhouette-people)

Need railings, fences or a balcony edge? [Railings and Fences](https://github.com/magfg2020-sudo/railings-fences) is our other free add-on.

Need flat pictures instead? [48 free people silhouettes](https://magfg2020-sudo.github.io/people-silhouettes/) as SVG and PNG.

## Tests

`test/run.sh` builds the package and presses every button in Blender 4.2 and 5.2. `test/click.py` places people with simulated mouse clicks.

License: GPL-3.0-or-later. What you make with it is yours.
