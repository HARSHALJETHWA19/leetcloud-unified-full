
# LeetCloud Unified (Day-2 + Day-3)

This repo unifies the Day-2 **Docker Hello World** lab and the Day-3 **Docker Nginx** lab behind a single FastAPI backend and a simple static UI served at `/ui`.

## Run
```bash
docker compose up --build
```
Open: http://localhost:8000/ui

## What happens
- **Hello World lab**: builds an Alpine image that prints `Hello, World!`. The grader checks container logs contain that string.
- **Nginx lab**: builds an Nginx image with a custom `index.html`. The grader resolves the container IP on the Docker network and asserts the page contains `Hello from Nginx Lab!`.

## Requirements
- Docker on the host
- Docker daemon socket is mounted into the backend container (`/var/run/docker.sock`). No Docker-in-Docker is used.

## Notes
- For offline environments, pre-pull base images on the host:
  ```bash
  docker pull alpine:3.19
  docker pull nginx:alpine
  ```
- Persistence uses a simple SQLite file (`data.db`) inside the backend container for attempts.
