# Pull node base image
FROM node:lts-alpine

# Set working dir
WORKDIR /app

# Copy only package.json and package-lock.json first for better caching
COPY package*.json ./

# Install Dependecies
RUN npm install

# Copy the rest of the application code
COPY . .

# Run the application
CMD ["npm", "start", "--", "--host", "0.0.0.0"]
