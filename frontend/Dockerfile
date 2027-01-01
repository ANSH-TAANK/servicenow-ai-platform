FROM node:24-alpine

WORKDIR /app
COPY frontend/server.mjs ./server.mjs
COPY frontend/public ./public

ENV ITSM_DOCKER_MODE=1 \
    UI_PORT=5178 \
    BACKEND_URL=http://backend:8000

USER node
EXPOSE 5178
CMD ["node", "server.mjs"]
