# Port Knocker

## Overview

**Port Knocker** is a desktop application developed using Python and the PySide6 framework. This tool allows users to check if port forwarding is working by monitoring the status of specified TCP and UDP ports on a local machine. It is designed to be user-friendly, making it easy for both technical and non-technical users to verify their network configurations.

## Features

- Check the status (open/closed) of TCP and UDP ports.
- Test up to 128 ports, TCP and UDP together, in one run.
- Tell a closed port from a port that could not be tested.
- A graphical user interface (GUI) built with PySide6.
- Dynamic update of port statuses in the UI.

## Requirements

To run the Port Knocker, ensure you have the following installed:

- Python 3.10 or higher
- PySide6
- requests
- psutil

You can install the necessary packages using the provided `requirements.txt` file:

```bash
pip install -r requirements.txt
```

## Installation

1. Clone the repository:

```bash
git clone https://github.com/Artiqk/PortKnocker.git
cd PortKnocker
```

2. Install the required dependencies:

```bash
pip install -r requirements.txt
```
3. Run the application:

```bash
python main.py
```

## Note for Debian-based systems

If you encounter an error related to the Qt "xcb" platform plugin, make sure to install the required package:

```
sudo apt install libxcb-cursor0
```

This is needed for Qt applications starting from version 6.5.0.

## How it works

During a test, the application listens on the ports of your list and sends the list to [PK-API](https://github.com/Artiqk/PK-API) (`POST https://api.ffw36.com/v2/knock`). The API tries to reach these ports on your public IP address and reports what it found. Only IPv4 is supported.

## Usage

### Main Features

- **Add ports**: Enter a port or a range (`8000-8010`), select the protocol, then click **Add** or press **Enter**.
- **Start the test**: Click **Start** or press **F5**.
- **Remove ports**: Click ✕ on a row, or **Clear all**.

### Results

| Result | Meaning |
|---|---|
| Open | The port can be reached from the internet. |
| Closed, connection refused | Something answered, but refused the connection. |
| Closed, no reply | Nothing answered. Check the port forwarding of your router and your firewall. |
| Not tested | The port could not be tested: another program uses it, the system denied it, or the test server did not answer. |

### Keyboard Shortcuts

- **Return** Add port to the list.
- **F5**: Start checking the ports.

### Running on Privileged Ports (Below 1024)

If you're checking ports under 1024 (like 22 or 80), Linux will block you unless you run the app with elevated privileges.  
Use this command to give it permission without full root:

```bash
sudo setcap 'cap_net_bind_service=+ep' /path/to/binary
```
Replace /path/to/binary with the binary you're using. Or just run the thing with `sudo` like a true daredevil.

## Tests

```bash
python -m unittest
```

On a machine without a display, set `QT_QPA_PLATFORM=offscreen`.

## Releases

Pushing a tag such as `v2.0` builds the Windows executable on GitHub Actions and creates a draft release with it. Every pull request runs the same build and keeps the executable as an artifact.

## Contributing

Contributions are welcome! If you'd like to contribute, please follow these steps:

1. Fork the repository.
2. Create a new branch for your feature or bug fix.
3. Make your changes and commit them.
4. Push to the branch.
5. Submit a pull request.

## License

This project is licensed under the [MIT License](LICENSE).

## Contact

For questions or support, please open an issue in the GitHub repository or contact the author directly.

## Credits

- **Developer**: Artiqk - Created and maintained this application.
- **Icon**: Designed by Arthur Minthe