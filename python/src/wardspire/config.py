"""WardSpire: the units and tuning numbers the whole simulation shares.

The game is drawn on a 960 by 720 canvas, and the climb uses the same units: one unit is one
pixel of that canvas, and positive Y points down. The simulation advances in fixed steps of
1/120 of a second, whatever the frame rate, so a run plays the same on every machine.
"""

from __future__ import annotations

# The canvas, in world units
WIDTH, HEIGHT = 960, 720
# One simulation step, in seconds
STEP = 1 / 120

# The climber's body and the floor under the first platform
PLAYER_WIDTH, PLAYER_HEIGHT = 30, 48
BASE_Y = HEIGHT - 40

# Climbing physics, in units per second (and per second squared)
GRAVITY = 2300.0
JUMP_SPEED = 740.0
# Extra jump speed at full running speed, so momentum carries the climber higher
MOMENTUM_JUMP_BONUS = 500.0
RUN_SPEED = 540.0
ACCELERATION = 1950.0
AIR_ACCELERATION = 1150.0

# A warden guards every 25th floor, and twelve of them guard the tower
FLOORS_PER_WARDEN = 25
WARDENS = 12
# Seconds to land the next combo jump before the combo is banked
COMBO_WINDOW = 3.0
