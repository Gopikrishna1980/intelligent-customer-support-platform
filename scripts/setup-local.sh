#!/bin/bash
set -e

echo "🚀 Starting local development environment..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f services/api-gateway/.env ]; then
    echo "📝 Creating .env files from examples..."
    cp services/api-gateway/.env.example services/api-gateway/.env
    cp services/ai-service/.env.example services/ai-service/.env
fi

# Start services with Docker Compose
echo "🐳 Starting Docker containers..."
docker-compose up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check service health
echo "🔍 Checking service health..."
curl -f http://localhost:8000/health || echo "⚠️  API Gateway not ready yet"
curl -f http://localhost:8001/actuator/health || echo "⚠️  User Service not ready yet"
curl -f http://localhost:8003/health || echo "⚠️  AI Service not ready yet"

echo ""
echo "✅ Local environment is ready!"
echo ""
echo "📊 Services:"
echo "  - API Gateway:      http://localhost:8000"
echo "  - User Service:     http://localhost:8001"
echo "  - Ticket Service:   http://localhost:8002"
echo "  - AI Service:       http://localhost:8003"
echo "  - Customer Portal:  http://localhost:3000"
echo "  - Admin Dashboard:  http://localhost:4200"
echo "  - Prometheus:       http://localhost:9090"
echo "  - Grafana:          http://localhost:3001"
echo ""
echo "📝 To view logs: docker-compose logs -f [service-name]"
echo "🛑 To stop: docker-compose down"
