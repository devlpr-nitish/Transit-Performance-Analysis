#!/usr/bin/env python3
"""
Simple HTTP server to serve the Transit Performance Dashboard
"""

import http.server
import socketserver
import webbrowser
import os

PORT = 8000

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Add CORS headers to allow local file access
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        super().end_headers()

def main():
    # Change to script directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    Handler = MyHTTPRequestHandler
    
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print("=" * 80)
        print("Transit Performance Dashboard Server")
        print("=" * 80)
        print(f"\nServer running at: http://localhost:{PORT}")
        print(f"Dashboard URL: http://localhost:{PORT}/dashboard.html")
        print("\nPress Ctrl+C to stop the server")
        print("=" * 80)
        
        # Open browser automatically
        webbrowser.open(f'http://localhost:{PORT}/dashboard.html')
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n\nServer stopped.")

if __name__ == "__main__":
    main()
