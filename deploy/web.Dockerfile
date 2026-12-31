FROM node:22-alpine AS build
WORKDIR /web
COPY package.json package-lock.json .npmrc ./
COPY packages ./packages
RUN npm ci --no-audit --no-fund
COPY index.html vite.config.ts tsconfig.json components.json ./
COPY public ./public
COPY src ./src
ARG VITE_SHOW_DEMO_ACCOUNTS=false
ENV VITE_API_URL=/api VITE_FEATURE_EXTENDED=false VITE_SHOW_DEMO_ACCOUNTS=$VITE_SHOW_DEMO_ACCOUNTS
RUN npm run build

FROM nginx:1.28-alpine
RUN apk add --no-cache openssl
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --chmod=755 deploy/self-signed-cert.sh /docker-entrypoint.d/10-self-signed-cert.sh
COPY --from=build /web/dist /usr/share/nginx/html
EXPOSE 80 443
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD wget -q --no-check-certificate -O /dev/null https://127.0.0.1/ || exit 1
