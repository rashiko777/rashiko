# The website (Next.js), built as a standalone server.
#   docker build -f deploy/web.Dockerfile -t rashiko-web .
# API_ORIGIN is where the website reaches the API inside the private network. The /api forwarding
# is fixed at build time, so it is a build argument (the default matches deploy/compose.yaml).
# NEXT_PUBLIC_FREE_SITE=true builds the free site's wording and legal pages (FREE_ORDERS=true).

FROM node:24-bookworm-slim AS build
RUN corepack enable
WORKDIR /web
COPY web/package.json web/pnpm-lock.yaml web/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY web ./
ARG API_ORIGIN=http://api:8000
ARG NEXT_PUBLIC_FREE_SITE=false
ENV API_ORIGIN=$API_ORIGIN NEXT_OUTPUT=standalone NEXT_TELEMETRY_DISABLED=1 \
    NEXT_PUBLIC_FREE_SITE=$NEXT_PUBLIC_FREE_SITE
RUN pnpm build

FROM node:24-bookworm-slim
WORKDIR /web
ARG API_ORIGIN=http://api:8000
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000 API_ORIGIN=$API_ORIGIN
COPY --from=build --chown=node /web/.next/standalone ./
COPY --from=build --chown=node /web/.next/static ./.next/static
COPY --from=build --chown=node /web/public ./public
USER node
EXPOSE 3000
CMD ["node", "server.js"]
