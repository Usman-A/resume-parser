# Resume Parser Web

This is a basic web application for the Resume Parser project. It provides a simple UI for uploading resume files and displaying the parsed results.

## Running the Web App

This project is designed to be run using **Docker**. Because it uses a reverse proxy to communicate with the backend, running it via Docker Compose ensures everything is networked correctly.

From the root directory, run:
```bash
docker-compose up
```

Access the UI at `http://localhost:3000` (or `http://127.0.0.1:3000`).

## Key Files
- `index.html`, `main.js`, `styles.css`: The frontend source files.
- `nginx.conf`: Configuration for the Nginx web server and API reverse proxy.

## Implementation Details
- **Reverse Proxy:** Nginx is configured to proxy `/api/` requests to the backend service to handle CORS and simplify requests.
- **Lightweight:** Built with vanilla JavaScript and CSS for zero dependencies and fast loading.
