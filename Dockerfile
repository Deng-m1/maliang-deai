FROM node:22-alpine

WORKDIR /app/mcp-server

COPY mcp-server/package.json mcp-server/package-lock.json* mcp-server/tsconfig.json ./
COPY mcp-server/src ./src

RUN npm install --no-audit --no-fund && npm run build && npm prune --omit=dev

ENTRYPOINT ["node", "/app/mcp-server/dist/index.js"]
