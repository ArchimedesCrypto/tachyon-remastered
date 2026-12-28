# From repository root: docker build -f tools/multiplayer/deploy/Dockerfile -t tachyon-relay .
FROM python:3.12-slim
WORKDIR /srv
COPY tools/multiplayer/protocol.py tools/multiplayer/signaling_server.py tools/multiplayer/
USER 65534:65534
EXPOSE 8766/tcp 8767/udp
CMD ["python", "-B", "-m", "tools.multiplayer.signaling_server", "--host", "0.0.0.0"]
