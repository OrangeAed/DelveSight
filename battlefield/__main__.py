"""Start the server:  python -m battlefield"""

import argparse

import uvicorn

from .app import create_app
from .network import lan_addresses


def main() -> None:
    parser = argparse.ArgumentParser(prog="battlefield")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true", help="don't open the DM screen")
    args = parser.parse_args()

    print()
    print(f"  DM screen (this laptop only):  http://127.0.0.1:{args.port}/dm")
    addresses = lan_addresses()
    for address in addresses:
        print(f"  Players (same Wi-Fi):          http://{address}:{args.port}/")
    if not addresses:
        print("  No network found. Connect the laptop to Wi-Fi so players can join.")
    print("\n  Press Ctrl+C to stop.\n")

    uvicorn.run(
        create_app(port=args.port, open_browser=not args.no_browser),
        host="0.0.0.0",
        port=args.port,
        log_level="warning",
        # Never believe a header that claims a request came from somewhere else.
        proxy_headers=False,
        ws_max_size=4096,
        timeout_graceful_shutdown=2,
    )


if __name__ == "__main__":
    main()
