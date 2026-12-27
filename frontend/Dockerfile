# --- STAGE 1: Build React + TypeScript ---
FROM node:22-alpine AS builder
WORKDIR /app

# Copy package files first and install dependencies (Docker caches this layer for speed!)
COPY package*.json ./
RUN npm ci

# Copy the rest of your React source code
COPY . .

# Allow passing the backend API URL at build time (defaults to localhost:8000)
ARG VITE_API_BASE=http://127.0.0.1:8000
ENV VITE_API_BASE=$VITE_API_BASE

# Compile React + TypeScript into /app/dist
RUN npm run build

# --- STAGE 2: Serve with Tiny Production Nginx Server ---
FROM nginx:alpine

# Copy ONLY the compiled static site from Stage 1 into Nginx's web folder
COPY --from=builder /app/dist /usr/share/nginx/html

# Nginx listens on port 80 inside the container
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]