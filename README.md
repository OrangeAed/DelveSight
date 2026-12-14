# D&D battlefield: milestone 1

A phone on your Wi-Fi moves a test token, and your laptop shows it move live.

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
