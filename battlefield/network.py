"""Find the laptop's address on the local network (for the QR code)."""

import ipaddress
import socket


def _default_route_address() -> str | None:
    """The address Windows would use to reach another network.

    Connecting a UDP socket sends no packets and needs no internet.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 9))
            return sock.getsockname()[0]
    except OSError:
        return None


def rank_addresses(addresses: list[str], default: str | None) -> list[str]:
    """Usable IPv4 addresses, most likely home Wi-Fi first."""

    def score(address: str) -> int:
        is_virtualbox = address.startswith("192.168.56.")
        is_home = address.startswith("192.168.") and not is_virtualbox
        if is_home and address == default:
            return 0
        if is_home:
            return 1
        if address == default:
            return 2
        return 4 if is_virtualbox else 3

    usable = []
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if ip.is_loopback or ip.is_link_local or ip.is_unspecified:
            continue
        if address not in usable:
            usable.append(address)
    return sorted(usable, key=score)


def lan_addresses() -> list[str]:
    default = _default_route_address()
    addresses = [default] if default else []
    try:
        addresses += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    return rank_addresses(addresses, default)
