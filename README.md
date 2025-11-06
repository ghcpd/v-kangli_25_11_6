# Task Loop

Task Loop is a simple real-time collaborative document editing web app with the following features:

- Real-time collaboration via Flask-SocketIO
- Basic authentication using Flask-Login
- LWW concurrency strategy
- Conflict detection and visualization
- Edit persistence via JSONL append-only log
- Version history (at least last 10 versions retained)

Quickstart
-----------

1. Create a venv and install dependencies:

   ./setup.sh

2. Run the app locally:

   python app.py

   Visit http://127.0.0.1:5000/, register, and create documents.

   If port 5000 is occupied, set the PORT environment variable:

   In PowerShell:

     $env:PORT=5001; python app.py

   Or use the provided helper script (PowerShell) to pick the port:

     .\run_server.ps1 -Port 5001


Testing
-------

Run the tests with pytest:

   ./run_test.sh

Docker
------

Build and run the Docker image:

  docker build -t task-loop .
  docker run --rm -p 5000:5000 task-loop

Contributing
------------

- Add features around conflict resolution, richer diffs, CRDTs, or a better editor to improve collaboration.

License
-------
MIT
