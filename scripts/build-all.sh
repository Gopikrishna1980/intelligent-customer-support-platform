#!/bin/bash
set -e

echo "🏗️  Building all Docker images..."

SERVICES=("api-gateway" "user-service" "ticket-service" "ai-service" "customer-portal")

for service in "${SERVICES[@]}"; do
    echo "Building $service..."
    if [ -d "services/$service" ]; then
        docker build -t "support-platform/$service:latest" "services/$service"
    elif [ -d "frontend/$service" ]; then
        docker build -t "support-platform/$service:latest" "frontend/$service"
    fi
done

echo "✅ All images built successfully!"
docker images | grep support-platform
