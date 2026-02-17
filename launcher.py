"""PyInstaller launcher for Scrabble desktop app.

Starts Flask server on an available port and opens the default browser.
Handles PyInstaller's bundled resource path (sys._MEIPASS) so dictionary.txt
and templates/ resolve correctly whether running from source or .app bundle.
"""
import os
import sys
import socket
import threading
import webbrowser
import time


def get_base_path():
    """Return the base path for bundled resources.

    PyInstaller extracts bundled files to a temp directory stored in sys._MEIPASS.
    When running from source, use the directory containing this script.
    """
    if getattr(sys, '_MEIPASS', None):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def find_available_port(start=5000, end=5100):
    """Find an available port in the given range."""
    for port in range(start, end):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.bind(('127.0.0.1', port))
            sock.close()
            return port
        except OSError:
            continue
    return None


def open_browser(port, delay=1.5):
    """Open the default browser after a short delay for server startup."""
    time.sleep(delay)
    webbrowser.open(f'http://127.0.0.1:{port}')


def main():
    base_path = get_base_path()

    # Set working directory so app.py's os.path.dirname(__file__) resolves
    os.chdir(base_path)

    # Add base path to Python path so imports (scrabble, challenge_engine) work
    if base_path not in sys.path:
        sys.path.insert(0, base_path)

    # Import the Flask app after path setup
    from app import app

    port = find_available_port()
    if port is None:
        print("Error: No available ports found between 5000 and 5100")
        sys.exit(1)

    # Open browser in background thread
    browser_thread = threading.Thread(target=open_browser, args=(port,), daemon=True)
    browser_thread.start()

    print(f"Scrabble running at http://127.0.0.1:{port}")
    print("Close this window or press Ctrl+C to quit.")

    # Run Flask (use_reloader=False required for PyInstaller)
    app.run(host='127.0.0.1', port=port, debug=False, use_reloader=False)


if __name__ == '__main__':
    main()
