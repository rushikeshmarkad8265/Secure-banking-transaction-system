# Line 1: Multi-stage Dockerfile for compiling and serving the Angular banking frontend.
# Line 2: Builds static assets using Node 20 and packages them inside lightweight Nginx.
# Line 3: Delivers high-performance client delivery in the multi-container banking system.

FROM node:20-alpine AS build

WORKDIR /app

COPY package.json ./
RUN npm install

COPY . .
RUN npm run build

FROM nginx:alpine

COPY --from=build /app/dist/risk-banking-frontend/browser /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
