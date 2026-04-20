# Stage 1 — build the Angular app
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --prefer-offline
COPY . .
RUN npx ng build --configuration production

# Stage 2 — serve with nginx
FROM nginx:1.27-alpine
COPY --from=builder /app/dist/frontend-ng/browser /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
