# Yamaha R3 (2019) for GTA 6

> **Private test copy.** The bike's model was made by Milestone for the video game "Ride 4", according to its Sketchfab page. Keep this repo private, and don't upload or share the files.

An add-on motorcycle for GTA 6 story mode, by GrayFox. It has its own spawn name, spawns in random colours and can be painted in the shop.

![Yamaha R3, right side](screenshots/3.png)

| | |
|---|---|
| ![Front](screenshots/2.png) | ![Left side](screenshots/1.png) |
| ![Parked, side view](screenshots/6.png) | ![Parked, front view](screenshots/5.png) |

![Cockpit](screenshots/4.png)

## Download

**[Yamaha_R3_GTA6_v1.0.zip](release/Yamaha_R3_GTA6_v1.0.zip)** (sign in to GitHub, open the file and click the download button)

You need [OpenSix](https://github.com/mybugga/OpenSix/releases) 0.10 or newer, with its mod loader and in-game console on.

## Install

1. Close the game and unzip the download.
2. Double-click `Yamaha_R3.o6mod` and click **Install** (or drag it onto the OpenSix window).
3. Start the game, load story mode, press the `` ` `` key (above Tab), type `veh yzfr3` and press Enter.

To remove it, open **Tools > Installed GTA VI packages** in OpenSix. The README in the zip has help if something goes wrong.

## Good to know

- It rides and sounds like the game's own bike it is based on (`double`). While it's installed, that bike looks like the R3 too.
- It can't be installed together with another add-on made from the same bike. It works next to the Ninja H2 mod.
- The instrument display is a still picture.
- Tested on one PC, with Vodka Continued and game version 1.0.2.1.

## What's in this repo

| Folder | Contents |
|---|---|
| `release` | The download and the files inside it |
| `source` | The instrument display picture |
| `scripts` | The build steps, numbered in order (Blender, Sollumz and OpenSix) |
| `r3_mod` | The rigged Blender file, textures, export and finished vehicle pack |
| `screenshots` | In-game pictures of the bike |

The original downloaded model isn't included, so `1_build_rig.py` can't be run from this repo alone. The later steps work on `r3_mod/r3_rigged.blend`. The scripts were written for one PC and have fixed paths, so change those before running them.

## Credits

Model page: ["2019 YAMAHA YZF-R3"](https://sketchfab.com/3d-models/2019-yamaha-yzf-r3-14bdccac085449a8a31df2410bd1129e), uploaded by [dragos12_](https://sketchfab.com/dragos12_). The changes are listed in [CREDITS.txt](CREDITS.txt). Unofficial fan-made mod. Not affiliated with or endorsed by Yamaha, Milestone, Rockstar Games or Take-Two.
