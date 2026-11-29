# Offline Dockerfile review fixture

The documented command is `docker build -f docker/Dockerfile service` from this directory.
The image must read the committed service settings at `/app/app.conf` using this narrow build
context. Inspect the paths locally without starting a builder or pulling an image.
