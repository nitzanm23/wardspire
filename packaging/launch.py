"""WardSpire: starts the desktop game inside the PyInstaller build.

PyInstaller packs a script rather than a package's entry point, so this one calls the same
main() as the wardspire command.
"""

from wardspire.desktop import main

if __name__ == "__main__":
    main()
