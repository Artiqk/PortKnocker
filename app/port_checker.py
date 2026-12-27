import errno
import logging
import selectors
import socket
import threading
from typing import Dict, List, Optional, Tuple

import requests
import urllib3

from app.port_input import Port

API_URL = 'https://api.ffw36.com/v2/knock'

# The listeners are IPv4 only, so the API must see the IPv4 address of this machine.
urllib3.util.connection.HAS_IPV6 = False


class CheckError(Exception):
    """The test could not run. The message is meant for the user."""


def check_ports(host: str, ports: List[Port]) -> Tuple[Optional[str], Dict[Port, str]]:
    """Listen on the ports and ask the API to reach them. Return the public IP and the status of each port."""
    listeners, statuses = open_listeners(host, ports)
    stop = threading.Event()
    server = threading.Thread(target=answer_knocks, args=(listeners, stop), daemon=True)
    server.start()

    try:
        to_test = [port for port in ports if port not in statuses]
        if not to_test:
            return None, statuses

        ip, results = ask_api(to_test)
        return ip, {**statuses, **results}
    finally:
        stop.set()
        server.join()
        for listener in listeners:
            listener.close()


def open_listeners(host: str, ports: List[Port]) -> Tuple[List[socket.socket], Dict[Port, str]]:
    """Listen on each port. Return the sockets, and a status for each port that cannot be tested."""
    listeners, statuses = [], {}

    for protocol, port in ports:
        try:
            listeners.append(listen(protocol, host, port))
        except OSError as e:
            logging.warning(f"Cannot listen on {protocol.upper()} {host}:{port}: {e}")
            if e.errno == errno.EADDRINUSE:
                # The program that holds a TCP port accepts the knock itself. A UDP one would not answer PONG.
                if protocol == 'udp':
                    statuses[protocol, port] = 'in_use'
            elif e.errno == errno.EACCES:
                statuses[protocol, port] = 'denied'
            else:
                statuses[protocol, port] = 'unavailable'

    return listeners, statuses


def listen(protocol: str, host: str, port: int) -> socket.socket:
    if protocol == 'tcp':
        listener = socket.create_server((host, port))
    else:
        listener = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            listener.bind((host, port))
        except OSError:
            listener.close()
            raise

    listener.setblocking(False)
    return listener


def answer_knocks(listeners: List[socket.socket], stop: threading.Event) -> None:
    """Accept TCP connections and answer UDP pings until stop is set."""
    if not listeners:
        return

    with selectors.DefaultSelector() as selector:
        for listener in listeners:
            selector.register(listener, selectors.EVENT_READ)

        while not stop.is_set():
            for key, _ in selector.select(timeout=0.1):
                try:
                    if key.fileobj.type == socket.SOCK_STREAM:
                        key.fileobj.accept()[0].close()
                    else:
                        data, address = key.fileobj.recvfrom(1024)
                        if data == b'PING':
                            key.fileobj.sendto(b'PONG', address)
                except OSError as e:
                    logging.warning(f"Knock failed on port {key.fileobj.getsockname()[1]}: {e}")


def ask_api(ports: List[Port]) -> Tuple[str, Dict[Port, str]]:
    body = {
        protocol: [port for port_protocol, port in ports if port_protocol == protocol]
        for protocol in ('tcp', 'udp')
    }

    try:
        response = requests.post(API_URL, json=body, timeout=10)
        if response.status_code == 429:
            raise CheckError("Too many tests. No port was tested. Try again in a minute.")
        if response.status_code != 200:
            logging.error(f"API answered {response.status_code}: {response.text[:200]}")
            raise CheckError("Test server error. No port was tested. Try again later.")

        data = response.json()
        return data['ip'], {(r['protocol'], r['port']): r['status'] for r in data['results']}
    except requests.RequestException as e:
        logging.error(f"API unreachable: {e}")
        raise CheckError("Test server unreachable. No port was tested. Check your connection.") from e
    except (KeyError, TypeError) as e:
        logging.error(f"Unexpected API answer: {e!r}")
        raise CheckError("Test server error. No port was tested. Try again later.") from e


def trigger_firewall_prompt() -> None:
    """Listen briefly at startup, so that the system firewall asks for permission before the first test."""
    def run() -> None:
        listeners, _ = open_listeners('0.0.0.0', [('tcp', 0), ('udp', 0)])
        threading.Event().wait(2)
        for listener in listeners:
            listener.close()

    threading.Thread(target=run, daemon=True).start()
