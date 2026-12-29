# WardSpire (Python package)

The whole game of WardSpire: the simulation in `src/wardspire/`, and the pygame game over it in
`src/wardspire/game/`. The same package runs as a desktop game and, through Pyodide, in the
browser. See the [main README](../README.md) for the game, the architecture, and the checks.

```bash
pip install -e ".[dev]"
wardspire              # play
wardspire --self-test  # play a climb and a fight with the bot, off screen
pytest                 # the tests
```
