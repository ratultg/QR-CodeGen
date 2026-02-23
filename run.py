"""
QR Code Generator - Web UI Launcher
Double-click this file to start the web interface
"""

import webbrowser
import time
import sys
import os
from threading import Timer

def open_browser():
    """Open browser after a short delay"""
    time.sleep(1.5)
    webbrowser.open('http://127.0.0.1:5000')

if __name__ == '__main__':
    print("\n" + "="*60)
    print("QR CODEGEN ")
    print("="*60)
    print("\nStarting server...")
    print("The web interface will open in your browser automatically.")
    print("\nIf it doesn't open, go to: http://127.0.0.1:5000")
    print("\nPress Ctrl+C to stop the server")
    print("="*60 + "\n")
    
    # Open browser in background
    Timer(1.5, open_browser).start()
    
    # Start Flask app
    try:
        from app import app
        app.run(debug=False, host='127.0.0.1', port=5000, use_reloader=False)
    except KeyboardInterrupt:
        print("\n\nServer stopped. Goodbye!")
    except Exception as e:
        print(f"\n[ERROR] Failed to start server: {e}")
        print("\nMake sure you have installed the requirements:")
        print("  pip install -r requirements.txt")
        input("\nPress Enter to exit...")
