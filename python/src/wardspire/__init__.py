"""WardSpire: climb a tower and break the twelve wardens that guard it.

The game is this one Python package, the same on the website and on the desktop:

- The simulation runs without a screen, in fixed steps: the climb (climb.py, generation.py,
  combo.py), the fights (arena.py), the run that joins them (expedition.py), and the data they
  share (config.py, catalog.py, hero.py, items.py, animation.py).
- The game on screen is built on pygame-ce, in the game package: the loop, input, sound, art
  and every screen. It only reads the simulation and sends it the player's input.
- desktop.py starts the game in a window, and web.py starts it on a page, through Pyodide.
"""

__version__ = "1.0.0"
