# Step 1: Build the Angular application
FROM node:24.15.0-alpine AS builder

# Set the working directory
WORKDIR /app

# Copy only package.json and package-lock.json first for better caching
COPY package*.json ./

# Clean the NPM cache
RUN npm cache clean --force

# Copy the rest of the application code
COPY . .

# API host/port baked into the build; override with --build-arg at image build time
ARG API_BASE_URL=https://localhost/api/v1/

# Install dependencies
RUN npm ci

# Build the Angular application
RUN npm run build -- --configuration=production --output-path=/usr/src/app/dist/frontend

# Step 2: Serve the application using Nginx
FROM nginx:stable

# Remove the default Nginx index.html file
RUN rm -rf /usr/share/nginx/html/*

# Copy the build output from the builder stage to the Nginx html directory
COPY --from=builder /usr/src/app/dist/frontend/ /usr/share/nginx/html/

# Copy the custom Nginx configuration
COPY nginx.conf /etc/nginx/templates/default.conf.template

EXPOSE 80
# Start Nginx directly
CMD ["nginx", "-g", "daemon off;"]