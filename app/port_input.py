from typing import List, Tuple

MAX_PORTS = 128

Port = Tuple[str, int]


def parse_ports(text: str, protocol: str, existing: List[Port]) -> List[Port]:
    """Turn '80' or '8000-8010' into the ports missing from the list. Raise ValueError with a message for the user."""
    start, dash, end = (part.strip() for part in text.partition('-'))

    # isdecimal() also accepts non-ASCII digits, which int() reads correctly.
    if not start.isdecimal() or (dash and not end.isdecimal()):
        raise ValueError("Enter a port from 1 to 65535, or a range such as 8000-8010.")

    first, last = int(start), int(end) if dash else int(start)

    if not 1 <= first <= last <= 65535:
        raise ValueError("Enter a port from 1 to 65535, or a range such as 8000-8010.")

    new_ports = [(protocol, port) for port in range(first, last + 1) if (protocol, port) not in existing]

    if not new_ports:
        raise ValueError("Already in the list.")

    if len(existing) + len(new_ports) > MAX_PORTS:
        raise ValueError(f"The list holds {MAX_PORTS} ports at most.")

    return new_ports
