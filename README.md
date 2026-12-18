# Gem Frontier

An expanded, standalone Pygame match-three adventure using the gem artwork from your original archive. Runs on Linux and Windows with Python 3 and Pygame. No network connection is needed during play.

## Run on MX Linux

Extract the ZIP, open the **Gem_Frontier** directory, then open a terminal there.

If you already have Pygame for your preferred Python:

    python3 gemgem.py

Otherwise, either install the distro package:

    sudo apt install python3-pygame
    /usr/bin/python3 gemgem.py

Or create a virtual environment with your preferred Python:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python gemgem.py

On Windows, open PowerShell in the extracted directory:

    py -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe gemgem.py

Keep the assets directory next to gemgem.py and engine.py. You can launch the game from any working directory; images are located relative to the program.

## Gameplay

- Click two adjacent gems or drag one onto its neighbor to swap.
- Match three or more of a kind in a row or column. Invalid swaps are returned and cost nothing.
- Aim to complete every objective on the right panel.
- Four in a straight line makes a line-clearing gem; a T/L intersection makes a 3×3 burst; five in a straight line makes a Nova.
- Match a special gem to activate its power. Swap two special gems to activate them together. Swap a Nova with a gem to clear the chosen color; two Novas clear the board.
- Ice is anchored to the board rather than moving with gems. A match, hammer or blast on that cell chips one layer. Thick ice needs two hits.
- Cascades multiply your score, up to 5x. Surge events double points on every fifth valid move. Rift events reverse gravity every fifth valid move.
- Timed levels count down while you are choosing moves, not during animations or pauses.
- Each mission grants three hints, two hammers and two shuffles. H: hint, B: hammer (then select a tile), S: shuffle, P/Esc: pause. Use the buttons if you prefer.
- The shuffle changes the arrangement and resets any existing special gems. A stuck board automatically gets a free reshuffle.
- Free Play has no move or time limit. It keeps a separate personal best.
- The game automatically remembers unlocked levels, mission best scores and sound preference in ~/.gem_frontier/progress.json (in the user's home folder on Windows too). Active boards are not saved when leaving a mission. Restarting uses a new random board.

## Campaign

| Levels | New mechanics |
| --- | --- |
| 1–4 | Score targets, Ruby/Amber collection, ice, Surge multiplier |
| 5–8 | Six gem types, reverse gravity, combined goals, timer |
| 9–12 | Thick ice, Diamond/Sapphire collection, seven gem types |
| 13–16 | Multiple objectives, timed collection, tougher ice missions |
| 17–18 | Event Horizon and Frontier Crown: advanced combined challenges |

## Modify the game

- **gemgem.py**: Pygame window, menus, controls, visuals, animation and saving.
- **engine.py**: board logic and the LEVELS list. Each Level has a title, move budget, score target, number of active gem types (5–7), optional collection tuple (color index, quantity), number of ice cells, thick-ice switch, time limit in seconds and optional event ("surge" or "rift").
- **assets/**: all PNGs from the provided ZIP, including currently unused artwork for future customization. ART lists the seven normal gem pictures; the black hole image is used for Nova. Replace art with transparent PNGs or edit ART to change the palette.
- **test_engine.py**: pure Python rule tests, including deterministic simulated moves on every mission. Run with python3 -m unittest -v from this folder.

Difficulty is designed to increase progressively, but the randomized board and individual play style affect how quickly a mission can be beaten.

## Credits

Original supplied game: **Gemgem**, by Al Sweigart (al@inventwithpython.com), http://inventwithpython.com/pygame. The supplied source credits the Simplified BSD license. This edition rewrites the game engine and interface and reuses the supplied artwork. Artwork ownership/licensing was not independently verified; retain the original source/credits if distributing.
