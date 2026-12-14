# MIT License
# 
# Copyright (c) 2018 Chenrui Lei
# 
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
# 
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
# 
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.


# ---------------------------------------------------------------------------
# Remix of "Going Down Game" by Chenrui Lei
# Original project: https://github.com/NunchakusLei/going_down_game_python
#
# Modifications (c) 2026 Osaheni Irorere, released under the same MIT License.
#
# What was added or changed (look for "NEW:" and "CHANGED:" in the comments):
#   - colour themes and gradient backgrounds that change every level
#   - sound effects and background music (see sound_fx.py)
#   - rotating fans that appear from level 3 and replace more and more bars
#   - game over message, best score, and a Level indicator
#   - bars are kept on screen, spawn by distance, and speed is capped
# The ball physics and the collision engine usage are still the original's.
# ---------------------------------------------------------------------------

from tkinter import *
import math
import time
import random
from collision_engine_2d import CollisionEngine2D, LineSegment2D, Point2D
from sound_fx import SoundFX

# ---- NEW: settings you can tune ---------------------------------------------
SCORE_PER_LEVEL = 1000       # a new level every 1000 points
SPEED_PER_LEVEL = 100        # bars rise faster each level (pixels per second)
MAX_SPEED = 600              # CHANGED: speed cap so very high levels stay playable
SPAWN_Y = 500                # where new objects appear (bottom of the window)
VERTICAL_GAP = 100           # distance between rows of bars/fans
FAN_START_LEVEL = 3          # fans begin to appear at this level
FAN_CHANCE_STEP = 0.12       # chance of a fan grows by this much per level
FAN_MAX_CHANCE = 0.60        # never more than 60% fans, bars always remain
ALLOW_AIR_JUMP = True        # original behaviour: you can jump in mid-air
MUSIC_ON = True

THEMES = [
    {"name": "Daylight", "top": "#87CEEB", "bottom": "#E8F7FF", "stick": "#2b2b2b",
     "fan": "#c0392b", "ball": "#e74c3c", "text": "#1a1a1a"},
    {"name": "Sunset",   "top": "#ff7e5f", "bottom": "#feb47b", "stick": "#4a1c40",
     "fan": "#2c003e", "ball": "#ffffff", "text": "#ffffff"},
    {"name": "Night",    "top": "#0b1026", "bottom": "#2b3a67", "stick": "#cfd8ff",
     "fan": "#ff6b6b", "ball": "#ffd166", "text": "#ffffff"},
    {"name": "Toxic",    "top": "#0f2027", "bottom": "#2c5364", "stick": "#7CFC00",
     "fan": "#ff4d6d", "ball": "#ffffff", "text": "#ffffff"},
    {"name": "Lava",     "top": "#200122", "bottom": "#8b0000", "stick": "#ffa500",
     "fan": "#ffe066", "ball": "#ffffff", "text": "#ffffff"},
    {"name": "Void",     "top": "#000000", "bottom": "#1a1a2e", "stick": "#00e5ff",
     "fan": "#ff2e63", "ball": "#f5f5f5", "text": "#ffffff"},
]


def blend(color_a, color_b, t):
    """Mix two '#rrggbb' colours. t=0 gives a, t=1 gives b."""
    a = [int(color_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(color_b[i:i + 2], 16) for i in (1, 3, 5)]
    mixed = [int(a[i] + (b[i] - a[i]) * t) for i in range(3)]
    return "#%02x%02x%02x" % tuple(mixed)


class GameObject:
    def __init__(self, canvas, id):
        self.canvas = canvas
        self.canvas_height = canvas.winfo_height()
        self.canvas_width = canvas.winfo_width()
        self.id = id
        self.velocity = Point2D(0, 0)
        # Gravity: this one number is why the ball falls. Make it smaller for
        # a floatier ball, bigger for a heavier one.
        self.acceleration = Point2D(0, 350)#9.8)

    def update(self, t_interval, game_objects):
        dx = self.velocity.x * t_interval + \
            (1/2) * self.acceleration.x * t_interval**2
        dy = self.velocity.y * t_interval + \
            (1/2) * self.acceleration.y * t_interval**2
        self.canvas.move(self.id, dx, dy)
        d_velocity = Point2D(
            self.acceleration.x * t_interval,
            self.acceleration.y * t_interval
        )
        self.velocity += d_velocity

    def remove(self):
        # NEW: one place to delete an object from the canvas
        self.canvas.delete(self.id)


class Stick(GameObject):
    stick_height = 5

    def __init__(self, canvas, tl_cornor, length, color, speed=0):
        object_id = canvas.create_rectangle(tl_cornor[0],
                                          tl_cornor[1],
                                          tl_cornor[0]+length,
                                          tl_cornor[1]+Stick.stick_height,
                                          fill=color, outline=color)
        GameObject.__init__(self, canvas, object_id)
        self.velocity = Point2D(0, -speed)
        self.acceleration = Point2D(0, 0)

    def top_y(self):
        return self.canvas.coords(self.id)[1]


class Fan(GameObject):
    """NEW: a small rotating fan. Touching any blade ends the game."""

    def __init__(self, canvas, center, radius, color, speed=0, spin=240, blades=3):
        self.cx, self.cy = center
        self.radius = radius
        self.angle = random.uniform(0, 360)
        self.spin = spin            # degrees per second, negative = other way
        self.blade_width = 4
        self.hub_id = canvas.create_oval(0, 0, 0, 0, fill=color, outline=color)
        self.blade_ids = [
            canvas.create_line(0, 0, 0, 0, width=self.blade_width,
                               fill=color, capstyle=ROUND)
            for _ in range(blades)
        ]
        GameObject.__init__(self, canvas, self.hub_id)
        self.velocity = Point2D(0, -speed)
        self.acceleration = Point2D(0, 0)
        self.redraw()

    def blade_segments(self):
        """Each blade is a line from the hub centre to its tip."""
        count = len(self.blade_ids)
        segments = []
        for i in range(count):
            a = math.radians(self.angle + i * 360 / count)
            tip = (self.cx + self.radius * math.cos(a),
                   self.cy + self.radius * math.sin(a))
            segments.append((self.cx, self.cy, tip[0], tip[1]))
        return segments

    def redraw(self):
        hub = 4
        self.canvas.coords(self.hub_id, self.cx - hub, self.cy - hub,
                           self.cx + hub, self.cy + hub)
        for blade_id, seg in zip(self.blade_ids, self.blade_segments()):
            self.canvas.coords(blade_id, *seg)

    def update(self, t_interval, game_objects):
        self.cy += self.velocity.y * t_interval
        self.angle = (self.angle + self.spin * t_interval) % 360
        self.redraw()

    def top_y(self):
        return self.cy

    def recolor(self, color):
        self.canvas.itemconfig(self.hub_id, fill=color, outline=color)
        for blade_id in self.blade_ids:
            self.canvas.itemconfig(blade_id, fill=color)

    def hits_circle(self, x, y, r):
        """True if a circle (the ball) touches any blade."""
        reach = r + self.blade_width / 2
        for x1, y1, x2, y2 in self.blade_segments():
            dx, dy = x2 - x1, y2 - y1
            length_sq = dx * dx + dy * dy
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / length_sq))
            nearest_x, nearest_y = x1 + t * dx, y1 + t * dy
            if (x - nearest_x) ** 2 + (y - nearest_y) ** 2 <= reach ** 2:
                return True
        return False

    def remove(self):
        self.canvas.delete(self.hub_id)
        for blade_id in self.blade_ids:
            self.canvas.delete(blade_id)


class Ball(GameObject):
    def __init__(self, canvas, keys, color, central=None, radius=7, sfx=None):
        if central is None:
            central = Point2D(
                canvas.winfo_width()//2, canvas.winfo_height()//2
            )
        object_id = canvas.create_oval(
            central.x-radius, central.y-radius,
            central.x+radius, central.y+radius,
            fill=color, outline=color
        )
        GameObject.__init__(self, canvas, object_id)
        self.radius = radius
        self.sfx = sfx
        self.landed = False   # NEW: used to play the landing sound once

        self.canvas.bind_all(keys[0], self.jump)
        self.canvas.bind_all(keys[1], self.left)
        self.canvas.bind_all(keys[2], self.right)
        self.canvas.bind_all(keys[3], self.down)  # NEW: force the ball down faster

    def update(self, t_interval, game_objects):
        last_ball_pos = self.canvas.coords(self.id)
        super(Ball, self).update(t_interval, game_objects)
        ball_pos = self.canvas.coords(self.id)
        was_landed = self.landed
        self.landed = False

        # top boundary collision
        if ball_pos[1] < 0:
            self.canvas.move(self.id, 0, 0 - ball_pos[1])
            self.velocity.y = abs(self.velocity.y) * 0.8
            return "end_game"

        # bottom boundary collision
        if ball_pos[3] > self.canvas_height:
            self.canvas.move(self.id, 0, self.canvas_height - ball_pos[3])
            self.velocity.y = -abs(self.velocity.y) * 0.8
            return "end_game"

        # left boundary collision
        if ball_pos[0] < 0:
            self.canvas.move(self.id, 0 - ball_pos[0], 0)
            self.velocity.x = abs(self.velocity.x) * 0.8

        # right boundary collision
        if ball_pos[2] > self.canvas_width:
            self.canvas.move(self.id, self.canvas_width - ball_pos[2], 0)
            self.velocity.x = -abs(self.velocity.x) * 0.8

        for object in game_objects:
            if type(object) is Stick:
                stick_pos = self.canvas.coords(object.id)
                if self.is_collision(
                    ball_pos, last_ball_pos, stick_pos, Point2D(
                        0, object.velocity.y*t_interval
                    )
                ):
                    self.canvas.move(
                        self.id,
                        0,
                        stick_pos[1] - ball_pos[3] + object.velocity.y*t_interval
                    )
                    self.velocity.y = object.velocity.y
                    self.landed = True
                    if not was_landed and self.sfx:
                        self.sfx.play("land")
            elif type(object) is Fan:
                # NEW: fans are deadly. A simple circle-vs-line check is
                # enough here, the collision engine is only used for bars.
                cx = (ball_pos[0] + ball_pos[2]) / 2
                cy = (ball_pos[1] + ball_pos[3]) / 2
                if object.hits_circle(cx, cy, self.radius):
                    return "end_game"

    def is_collision(self, current_ball_pos, last_ball_pos, stick_pos, stick_movement):
        # The bottom-centre of the ball is treated as a point that travels from
        # its last position to its new one. The collision engine checks (with
        # ray tracing) whether that path crosses the moving bar. This is called
        # continuous collision detection, so fast bars cannot be skipped over.
        point_movement = Point2D(
            current_ball_pos[0] - last_ball_pos[0],
            current_ball_pos[1] - last_ball_pos[1]
        )
        line_segment = LineSegment2D(
            Point2D(stick_pos[0], stick_pos[1]),
            Point2D(stick_pos[2], stick_pos[1])
        )
        point = Point2D(
            (last_ball_pos[0]+last_ball_pos[2])//2,
            last_ball_pos[3]
        )
        if (last_ball_pos[3] <= stick_pos[1] and \
            current_ball_pos[3] >= stick_pos[1]+stick_movement.y) and \
        CollisionEngine2D.point_line_collision(
            point, point_movement, line_segment,
            stick_movement
        ):
            return True
        return False

    def jump(self, evt):
        if ALLOW_AIR_JUMP or self.landed:
            self.velocity.y = -200
            if self.sfx:
                self.sfx.play("jump")

    def left(self, evt):
        self.velocity.x = -220 #Made a fixed speed for left and right movement, instead of a constant acceleration

    def right(self, evt):
        self.velocity.x = 220 #Made a fixed speed for left and right movement, instead of a constant acceleration

    #New: Added a button to force the ball to fall down faster, in case it gets stuck on a fan or bar
    def down(self, evt):
        self.velocity.y = 400
    


class Game:
    font = ('calibri', 50)
    small_font = ('calibri', 16, 'bold')

    def __init__(self, width, height):
        # game setting
        self.update_time_interval = 0.01
        self.best_score = 0
        self.sfx = SoundFX(enabled=MUSIC_ON)

        # tk setup
        self.tk = Tk()
        self.tk.title("Going Down Game (remix)")
        self.tk.resizable(0, 0)
        self.tk.wm_attributes("-topmost", 1)
        self.tk.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.win_closing = False

        # create canvas
        self.canvas_width = width
        self.canvas_height = height
        self.canvas = Canvas(self.tk, width=width, height=height,
                             bd=0, highlightthickness=0)
        self.canvas.pack()
        self.tk.update()

        self.canvas.bind_all('r', self.reset)

        self.reset(None)

    @property
    def theme(self):
        # NEW: the theme depends on the level and loops through the list
        return THEMES[(max(self.stage, 1) - 1) % len(THEMES)]

    def reset(self, evt):
        self.canvas.delete("all")
        self.stage = 0
        self.draw_background()

        # create game objects
        self.game_objects = [
            Ball(
                self.canvas,
                ['<space>', 'a', 'd','s'],  # NEW: added 's' for down
                self.theme["ball"],
                sfx=self.sfx,
            ),
            Stick(
                self.canvas,
                (random.randint(0, 400), 400),
                random.randint(100, 300),
                self.theme["stick"]
            ),
        ]
        self.newest = self.game_objects[1]   # NEW: last thing spawned

        # setup game status
        self.score = 0
        self.end_game = False
        self.last_update_time = None
        self.banner_frames = 0
        self.draw_score()

        self.sfx.stop_music()
        self.sfx.start_music()

    def on_closing(self):
        self.win_closing = True
        self.sfx.stop_music()
        self.tk.destroy()

    # ---- NEW: background and theme -------------------------------------
    def draw_background(self):
        self.canvas.delete("bg")
        steps = 50
        strip = self.canvas_height / steps
        for i in range(steps):
            color = blend(self.theme["top"], self.theme["bottom"], i / (steps - 1))
            self.canvas.create_rectangle(
                0, i * strip, self.canvas_width, (i + 1) * strip + 1,
                fill=color, outline=color, tags="bg"
            )
        self.canvas.tag_lower("bg")

    def apply_theme(self):
        self.draw_background()
        for obj in self.game_objects:
            if type(obj) is Stick:
                self.canvas.itemconfig(obj.id, fill=self.theme["stick"],
                                       outline=self.theme["stick"])
            elif type(obj) is Fan:
                obj.recolor(self.theme["fan"])
            elif type(obj) is Ball:
                self.canvas.itemconfig(obj.id, fill=self.theme["ball"],
                                       outline=self.theme["ball"])
        self.draw_score()

    # ---- score and messages ---------------------------------------------
    def update_score(self, points):
        self.score += points
        self.draw_score()

    def draw_score(self):
        canvas = self.canvas
        canvas.delete("ui")
        color = self.theme["text"]
        canvas.create_text(
            self.canvas_width//2, 50, text=str(self.score),
            font=Game.font, fill=color, tags="ui"
        )
        canvas.create_text(
            self.canvas_width//2, 95, text="Level %d  |  Best %d" % (max(self.stage, 1), self.best_score),
            font=Game.small_font, fill=color, tags="ui"
        )
        if self.banner_frames > 0:
            canvas.create_text(
                self.canvas_width//2, self.canvas_height//2,
                text="LEVEL %d: %s" % (self.stage, self.theme["name"]),
                font=('calibri', 28, 'bold'), fill=color, tags="ui"
            )

    def show_game_over(self):
        self.best_score = max(self.best_score, self.score)
        self.canvas.delete("ui")
        self.draw_score()
        color = self.theme["text"]
        self.canvas.create_text(
            self.canvas_width//2, self.canvas_height//2 - 10, text="GAME OVER",
            font=('calibri', 40, 'bold'), fill=color, tags="ui"
        )
        self.canvas.create_text(
            self.canvas_width//2, self.canvas_height//2 + 35,
            text="press R to play again", font=Game.small_font,
            fill=color, tags="ui"
        )

    def update(self):
        if self.end_game:
            return
        self.game_management_update()
        self.game_objects_update()
        if self.banner_frames > 0:
            self.banner_frames -= 1
        self.update_score(1)

    def game_objects_update(self):
        now = time.time()
        if self.last_update_time is not None:
            t_interval = now - self.last_update_time
        else:
            self.last_update_time = now
            return

        # update game objects
        for game_object in self.game_objects:
            if game_object.update(
                self.update_time_interval,
                self.game_objects
            ) == 'end_game':
                self.end_game = True

        self.last_update_time = now

        # NEW: throw away bars and fans that left the top of the window
        for obj in list(self.game_objects):
            if type(obj) in (Stick, Fan) and obj.top_y() < -50:
                obj.remove()
                self.game_objects.remove(obj)

        if self.end_game:
            self.sfx.stop_music()
            self.sfx.play("game_over")
            self.show_game_over()

    # ---- levels ----------------------------------------------------------
    def stick_speed(self):
        # CHANGED: capped so it does not become impossible
        return min(max(self.stage, 1) * SPEED_PER_LEVEL, MAX_SPEED)

    def go_to_next_stage(self):
        first_level = (self.stage == 0)
        self.stage += 1
        for object in self.game_objects:
            if type(object) in (Stick, Fan):
                object.velocity.y = -self.stick_speed()
        if not first_level:
            self.apply_theme()
            self.banner_frames = 150
            self.sfx.play("stage_up")

    def fan_chance(self):
        if self.stage < FAN_START_LEVEL:
            return 0.0
        return min(FAN_MAX_CHANCE, (self.stage - FAN_START_LEVEL + 1) * FAN_CHANCE_STEP)

    def spawn_next(self):
        stage = max(self.stage, 1)
        speed = self.stick_speed()
        if random.random() < self.fan_chance():
            radius = random.randint(18, 26)
            x = random.randint(radius + 10, self.canvas_width - radius - 10)
            self.newest = Fan(
                self.canvas, (x, SPAWN_Y + radius), radius, self.theme["fan"],
                speed=speed,
                spin=random.choice([-1, 1]) * random.randint(200, 400),
                blades=random.choice([3, 4])
            )
        else:
            # same length rule as the original: higher level, shorter bars
            length = random.randint((100//stage)+50, (300//stage)+50)
            x = random.randint(0, max(0, self.canvas_width - length))
            self.newest = Stick(
                self.canvas, (x, SPAWN_Y), length, self.theme["stick"], speed
            )
        self.game_objects.append(self.newest)

    def game_management_update(self):
        # CHANGED: level comes from the score, not from a modulo check
        level = self.score // SCORE_PER_LEVEL + 1
        while self.stage < level:
            self.go_to_next_stage()

        # CHANGED: spawn by distance so the gap stays the same at any speed
        if self.newest.top_y() <= SPAWN_Y - VERTICAL_GAP:
            self.spawn_next()

    def run(self):
        # game start running here
        while not self.win_closing:
            self.update()
            self.tk.update_idletasks()
            self.tk.update()

            time.sleep(self.update_time_interval)


if __name__ == "__main__":
    game = Game(500, 500)
    game.run()
