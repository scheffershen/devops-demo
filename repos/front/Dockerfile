# Production image of the demo front. Configuration (API_BASE, APP_ENV, BRAND_NAME) is read at start, never baked in.
# Build:  docker build --build-arg APP_VERSION=sha-12345678 -t front:sha-12345678 .
FROM node:24.24.0-alpine

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION} NODE_ENV=production

WORKDIR /app
COPY package.json server.js ./
COPY lib lib

USER node
EXPOSE 3000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 CMD wget -qO- http://127.0.0.1:3000/health || exit 1
CMD ["node", "server.js"]
