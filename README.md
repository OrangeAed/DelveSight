# DelveSight

This project aims to have an immersive and frictionless experience for D&D players to see and interact with their surroundings. Players will see through their character's eyes and move as their character moves. The DM will run the program on their machine and be able to view the whole battlefield as well as spectate a player or enemy.

## Current Features

The program currently runs and creates a server on the DM's machine that opens a simple grid battlefield for everyone to view. Players can join either with a phone or laptop and see the identical battlefield. There is a token on the battlefield that can be moved by anyone that updates across everyone's screens live.

## Roadmap

### Milestone 2: DM Map

- DM can paint walls, windows, and doors on the borders between squares.
- Walls and windows block movement; doors can be toggled open or closed.
- DM can add, remove, move, hide, and show tokens.
- Hidden tokens are shown translucently on the DM screen and omitted from player views.
- Map state is saved automatically and restored after a restart.

## Run it (Windows 11)

1. Install Python 3.11 or newer from python.org if you don't have it.
2. Unzip the folder somewhere and double-click `start.bat`. The first run needs
   internet to download the Python packages. After that it works offline.
3. If Windows Firewall asks, allow Python on **Private** networks.
4. Check that your Wi-Fi is marked private: Settings > Network & internet >
   Wi-Fi > (your network) > **Private network**.
5. The DM screen opens at http://127.0.0.1:8000/dm with a QR code.
6. On a phone on the same Wi-Fi, scan the QR code with the camera.

Or run it by hand in PowerShell, from this folder:

    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m battlefield

## Test it

- [ ] Tap the buttons on the phone. The token moves on the laptop right away.
- [ ] Press W A S D / Q E on the laptop. The phone updates too.
- [ ] Walk into the edge of the map. The phone says "You can't move there".
- [ ] Lock the phone for 30 seconds, then unlock. It reconnects by itself.
- [ ] Turn the phone's Wi-Fi off and on again. It reconnects by itself.
- [ ] Restart the server. The phone reconnects (the token goes back to the
      middle, because saving arrives in milestone 2).
- [ ] On the phone, add `dm` to the end of the address. It must be refused.
- [ ] Try both an iPhone and an Android phone if you can.

## If a phone can't load the page

- Pick another address in the list under the QR code. Laptops often have extra
  virtual adapters (WSL, Docker, VirtualBox).
- Turn off any VPN on the laptop and phone.
- If you dismissed the firewall prompt: Windows Security > Firewall & network
  protection > Allow an app through firewall > tick **Private** for Python.
- Guest networks often stop devices from seeing each other. Use the main Wi-Fi.
- If your Wi-Fi has no internet, a phone may switch to mobile data. Tell it to
  stay connected, or turn mobile data off.
- If port 8000 is taken, run `start.bat --port 8080`.

## Layout

    battlefield/game.py     rules and state (no web code)
    battlefield/app.py      web server, WebSockets, DM-only protection
    battlefield/network.py  finds the laptop's address
    battlefield/static/     files players can fetch
    battlefield/dm/         files only the laptop can fetch
    tests/                  run: pip install pytest httpx, then python -m pytest
