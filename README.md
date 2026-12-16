# Going Down Game (Remix)

A remix of **Going Down Game** by **Chenrui Lei**
(original: https://github.com/NunchakusLei/going_down_game_python).
You fall, bars rise, and the deeper you go the more points you get. Touch the
top or bottom of the window and it is game over.


## What I added

- **Levels every 1000 points**, each with its own gradient background and bar colours
- **Rotating fans** that appear from level 3. They replace more and more bars as you go deeper, and touching a blade ends the game
- **Sound**: jump, landing, level-up and game over effects plus a looping music track, all generated with Python (no downloads)
- A **Level / Best score** display, a level banner, and a **Game Over** screen
- Bars spawn by distance, stay off the right edge, and the rise speed is capped

The original ball physics and its use of the Collision Engine 2D library are unchanged.

## Controls

| Key | Action |
|---|---|
| A | move left |
| D | move right |
| s | Drop down |
| Space | jump |
| R | restart |

## Gameplay

### Watch it in Action
[![Video Gameplay](scripts/assets/Level-1.png)](scripts/assets/Gameplay.mp4)
### Level 1
![Level 1](scripts/assets/Level-1.png)

### Level 2
![Level 2](scripts/assets/Level-2.png)

### Level 3
![Level 3](scripts/assets/Level-3.png)

### Level 4
![Level 4](scripts/assets/Level-4.png)

### Level 5
![Level 5](scripts/assets/Level-5.png)
.
## Run it

```bash
git clone https://github.com/Malcolm-28/going-down-remix.git
cd going_down_remix
python -m venv venv
venv\Scripts\activate        # Windows (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
cd scripts
python going_down_game.py
```

Python 3.8+ with tkinter is needed (it comes with the standard Windows installer).
If sound fails to start, the game still runs silently.

**Your own music:** put `music.ogg`, `music.mp3` or `music.wav` in `scripts/assets/`
and it will play instead of the generated loop.

## Tuning

The settings at the top of `scripts/going_down_game.py` control the difficulty:
`SCORE_PER_LEVEL`, `MAX_SPEED`, `FAN_START_LEVEL`, `FAN_CHANCE_STEP`,
`FAN_MAX_CHANCE`, `ALLOW_AIR_JUMP`. Gravity is the `Point2D(0, 350)` line in `GameObject`.

## Credits

- **Original game and Collision Engine 2D:** Chenrui Lei
  ([going_down_game_python](https://github.com/NunchakusLei/going_down_game_python),
  [collision-engine-2d](https://github.com/NunchakusLei/collision-engine-2d))
- **Remix, new features and sound:** Osaheni Irorere

## License and reuse

This project is released under the **MIT License** (see `LICENSE`), the same
license as the original. You are free to use, change, share and build on it,
including for your own remix. The only requirement is to **keep the copyright
and license notice**, which credits both Chenrui Lei (original) and the remix author.

Collision Engine 2D is a separate library under the Apache License 2.0. It is
installed from its own repository and is not copied into this project.

### AI Assistance
This remix was built by me, with AI used as a learning /  debugging helper for :
-Fixing movement bugs (left/right speed stacking)
-Adding the slam-down mechanic
-Learning Github Desktop, Cloning and README setup

All gameplay desisions, level designs and final code were reviewed and tested by me.
