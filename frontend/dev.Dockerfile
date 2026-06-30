FROM node:25-bookworm-slim

# Set the working directory to "/frontend-app"
WORKDIR /vite-app

# Copy package files to the working directory
COPY ./vite-app/package.json ./vite-app/yarn.lock ./
# we only copy the package json over, since the code directories are mapped in the compose file for hot reloading

# install dependencies
RUN yarn install

# Start the app based on the environment
CMD ["sh", "-c", "echo 'Starting in development mode...' && yarn dev"]
