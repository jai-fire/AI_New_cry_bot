#!/bin/bash

# This script installs Docker and Docker Compose on Ubuntu.

# Update package lists
sudo apt-get update

# Install necessary packages for Docker
sudo apt-get install -y ca-certificates curl gnupg lsb-release

# Add Docker's official GPG key
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# Set up the stable Docker repository
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker Engine
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Verify Docker installation
sudo docker run hello-world

# Add current user to the docker group to run Docker commands without sudo
sudo usermod -aG docker $USER

echo "Docker and Docker Compose have been installed. You may need to log out and log back in for group changes to take effect."
echo "After re-logging, you can test Docker with: docker run hello-world"
