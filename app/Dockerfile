FROM node:22-alpine AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM node:22-alpine

ARG APP_NAME=app
ARG APP_VERSION=0.2
ARG PORT=3000
ARG NODE_ENV=production
ARG ADVA_SERVER_URL=http://localhost:8000

ENV APP_NAME=${APP_NAME} \
    APP_VERSION=${APP_VERSION} \
    PORT=${PORT} \
    NODE_ENV=${NODE_ENV} \
    ADVA_SERVER_URL=${ADVA_SERVER_URL}

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --omit=dev

COPY --from=build /app/dist ./dist
COPY --from=build /app/server ./server
COPY --from=build /app/config.js ./config.js

USER node

EXPOSE 3000

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=5 \
    CMD node -e "fetch('http://127.0.0.1:' + (process.env.PORT || 3000) + '/health').then((response) => process.exit(response.ok ? 0 : 1)).catch(() => process.exit(1))"

CMD ["npm", "start"]
