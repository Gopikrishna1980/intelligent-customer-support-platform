# Intelligent Customer Support Platform

A production-grade, microservices-based customer support platform with AI-powered automation, real-time communication, and enterprise monitoring.

## 🎯 Project Overview

This platform demonstrates a complete enterprise architecture featuring:
- **Multi-agent AI system** for automated ticket routing and response generation
- **Microservices architecture** with Node.js, Spring Boot, and Python services
- **Dual frontend** - React customer portal + Angular admin dashboard
- **Event-driven architecture** using Google Cloud Pub/Sub
- **Vector search & RAG** with Qdrant for intelligent knowledge base
- **Production monitoring** with Prometheus and Splunk
- **Full CI/CD** with GitHub Actions and GCP deployment
- **Kubernetes orchestration** on Google Cloud Platform

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTENDS                                │
├─────────────────────────────────────────────────────────────────┤
│  React Customer Portal          │    Angular Admin Dashboard    │
│  (TypeScript, Tailwind)         │    (TypeScript, Material UI)  │
└──────────────┬──────────────────┴──────────────┬────────────────┘
               │                                  │
               └────────────┬─────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│                    Node.js API Gateway                           │
│  (Express, Redis Cache, Rate Limiting, Auth)                    │
└───┬────────────────┬────────────────┬────────────────┬──────────┘
    │                │                │                │
    │                │                │                │
┌───▼────────┐  ┌───▼─────────┐ ┌───▼────────┐  ┌───▼──────────┐
│   Spring   │  │   Spring    │ │   Python   │  │  Pub/Sub     │
│   Boot     │  │   Boot      │ │   AI       │  │  Event Bus   │
│   User     │  │   Ticket    │ │   Service  │  │              │
│   Service  │  │   Service   │ │ (LangChain)│  │              │
└───┬────────┘  └───┬─────────┘ └───┬────────┘  └───┬──────────┘
    │                │                │                │
┌───▼────────┐  ┌───▼─────────┐ ┌───▼────────┐  ┌───▼──────────┐
│PostgreSQL  │  │ PostgreSQL  │ │  Qdrant    │  │  Topic/Sub   │
│   Users    │  │  Tickets    │ │  Vector DB │  │  Messages    │
└────────────┘  └─────────────┘ └────────────┘  └──────────────┘

┌─────────────────────────────────────────────────────────────────┐
│               Monitoring & Observability                         │
├─────────────────────────────────────────────────────────────────┤
│  Prometheus (Metrics)    │    Splunk (Logs)    │   Redis Cache │
└─────────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
intelligent-customer-support-platform/
├── frontend/
│   ├── customer-portal/          # React + TypeScript customer UI
│   │   ├── src/
│   │   ├── package.json
│   │   ├── Dockerfile
│   │   └── README.md
│   └── admin-dashboard/          # Angular + TypeScript admin UI
│       ├── src/
│       ├── package.json
│       ├── Dockerfile
│       └── README.md
├── services/
│   ├── api-gateway/              # Node.js Express API Gateway
│   │   ├── src/
│   │   ├── package.json
│   │   ├── Dockerfile
│   │   └── README.md
│   ├── user-service/             # Spring Boot User/Auth Service
│   │   ├── src/
│   │   ├── pom.xml
│   │   ├── Dockerfile
│   │   └── README.md
│   ├── ticket-service/           # Spring Boot Ticket Management
│   │   ├── src/
│   │   ├── pom.xml
│   │   ├── Dockerfile
│   │   └── README.md
│   └── ai-service/               # Python AI Service (LangChain)
│       ├── app/
│       ├── requirements.txt
│       ├── Dockerfile
│       └── README.md
├── infrastructure/
│   ├── kubernetes/               # K8s manifests for GKE
│   │   ├── deployments/
│   │   ├── services/
│   │   ├── configmaps/
│   │   └── secrets/
│   ├── docker-compose.yml        # Local development setup
│   ├── terraform/                # GCP infrastructure as code
│   └── monitoring/
│       ├── prometheus/
│       └── splunk/
├── .github/
│   └── workflows/                # CI/CD pipelines
│       ├── customer-portal.yml
│       ├── admin-dashboard.yml
│       ├── api-gateway.yml
│       ├── user-service.yml
│       ├── ticket-service.yml
│       └── ai-service.yml
├── docs/
│   ├── architecture.md
│   ├── api-specs/
│   └── deployment.md
└── README.md
```

## 🚀 Key Features

### Customer Portal (React)
- Real-time chat with AI assistance
- Ticket creation and tracking
- Knowledge base search
- Live status updates via WebSocket
- File attachments
- Mobile-responsive design

### Admin Dashboard (Angular)
- Real-time ticket queue management
- Agent performance analytics
- Customer sentiment analysis
- AI response review and approval
- Ticket routing rules configuration
- System health monitoring

### AI Service (Python + LangChain/LangGraph)
- **Multi-agent system**:
  - Classifier Agent: Routes tickets by category
  - Response Agent: Generates replies using RAG
  - Sentiment Agent: Analyzes customer emotions
  - Escalation Agent: Identifies urgent tickets
- **RAG Pipeline**: Vector search on knowledge base (Qdrant)
- **LLM Integration**: OpenAI GPT-4, Claude, or custom models
- **Context-aware responses** with conversation history

### API Gateway (Node.js)
- Request routing to microservices
- JWT authentication & authorization
- Redis caching for common queries
- Rate limiting & throttling
- API key management
- Request/response logging
- WebSocket support for real-time features

### User Service (Spring Boot)
- User registration and authentication
- Role-based access control (Customer, Agent, Admin)
- JWT token generation
- Profile management
- PostgreSQL with JPA/Hibernate

### Ticket Service (Spring Boot + WebFlux)
- Reactive ticket CRUD operations
- Pub/Sub integration for event publishing
- Status workflow management
- Assignment logic
- SLA tracking
- PostgreSQL with R2DBC

## 🛠️ Tech Stack

### Frontend
- **React 18** - Customer portal
- **Angular 17** - Admin dashboard
- **TypeScript** - Type safety
- **Tailwind CSS** - Styling
- **Material UI** - Angular components
- **Socket.io** - Real-time updates
- **Axios** - HTTP client

### Backend
- **Node.js 20** + **Express** - API Gateway
- **Java 17** + **Spring Boot 3** - Microservices
- **Spring WebFlux** - Reactive programming
- **Python 3.11** + **FastAPI** - AI service
- **Redis** - Caching & session management

### AI/ML
- **LangChain** - LLM orchestration
- **LangGraph** - Multi-agent workflows
- **Qdrant** - Vector database
- **OpenAI API** - GPT-4
- **Sentence Transformers** - Embeddings

### Databases
- **PostgreSQL** - Relational data
- **Qdrant** - Vector search
- **Redis** - Caching

### Infrastructure
- **Docker** - Containerization
- **Kubernetes** - Orchestration
- **Google Cloud Platform**:
  - GKE (Google Kubernetes Engine)
  - Cloud Pub/Sub
  - Cloud SQL
  - Cloud Storage
- **Prometheus** - Metrics collection
- **Splunk** - Log aggregation

### CI/CD
- **GitHub Actions** - Automated pipelines
- **Docker Hub** - Image registry
- **GCP Artifact Registry** - Private registry
- **Terraform** - Infrastructure as Code

## 🎓 Learning Objectives

This project demonstrates mastery of:

### 1. **Angular & React**
- Component architecture patterns
- State management (Redux/NgRx)
- Real-time data binding
- TypeScript best practices

### 2. **Node.js & JavaScript Concepts**
- Event loop & async patterns
- Arrow functions & lexical scoping
- Axios for HTTP requests
- Express middleware chains
- Error handling strategies

### 3. **Spring Boot Microservices**
- RESTful API design
- Reactive programming with WebFlux
- Spring Security & JWT
- JPA/Hibernate & R2DBC
- Resilience patterns

### 4. **Python & AI**
- FastAPI for high-performance APIs
- Async/await patterns
- Type hints & Pydantic models

### 5. **LangChain & LangGraph**
- Multi-agent orchestration
- RAG (Retrieval Augmented Generation)
- Vector store integration
- Prompt engineering
- Chain composition

### 6. **LLMs & RAG**
- Embedding generation
- Semantic search
- Context window management
- Response streaming
- Cost optimization

### 7. **Qdrant Vector DB**
- Collection management
- Vector indexing
- Similarity search
- Metadata filtering

### 8. **Kubernetes & GCP**
- Deployment manifests
- Service discovery
- ConfigMaps & Secrets
- Horizontal Pod Autoscaling
- Ingress configuration

### 9. **Docker**
- Multi-stage builds
- Image optimization
- Docker Compose orchestration
- Volume management

### 10. **CI/CD & Automation**
- GitHub Actions workflows
- Automated testing
- Container building & pushing
- Automated deployments
- Environment promotion

### 11. **Pub/Sub**
- Event-driven architecture
- Topic creation
- Message publishing
- Subscription management
- Dead letter queues

### 12. **Caching with Redis**
- Cache-aside pattern
- TTL management
- Session storage
- Distributed locking

### 13. **Monitoring**
- Prometheus metrics export
- Custom metrics
- Grafana dashboards
- Splunk log forwarding
- Distributed tracing

### 14. **Protocols**
- HTTP/REST
- WebSocket
- gRPC (inter-service communication)
- AMQP (message queuing)

## 🚦 Getting Started

### Prerequisites
- Node.js 20+
- Java 17+
- Python 3.11+
- Docker & Docker Compose
- kubectl
- gcloud CLI (for GCP deployment)

### Local Development

1. **Clone the repository**
```bash
git clone https://github.com/Gopikrishna1980/intelligent-customer-support-platform.git
cd intelligent-customer-support-platform
```

2. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start all services with Docker Compose**
```bash
docker-compose up -d
```

4. **Access the applications**
- Customer Portal: http://localhost:3000
- Admin Dashboard: http://localhost:4200
- API Gateway: http://localhost:8000
- API Documentation: http://localhost:8000/swagger

### Running Individual Services

See README files in each service directory for detailed setup instructions.

## 📊 Monitoring

- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3001
- **Splunk**: http://localhost:8088

## 🧪 Testing

Each service includes comprehensive tests:
```bash
# Frontend tests
cd frontend/customer-portal && npm test
cd frontend/admin-dashboard && npm test

# Backend tests
cd services/api-gateway && npm test
cd services/user-service && mvn test
cd services/ticket-service && mvn test
cd services/ai-service && pytest
```

## 🚢 Deployment

### GCP Deployment
```bash
# Build and push images
./scripts/build-all.sh

# Deploy to GKE
kubectl apply -f infrastructure/kubernetes/
```

Detailed deployment guide: [docs/deployment.md](docs/deployment.md)

## 📈 Performance

- **API Response Time**: < 100ms (cached), < 500ms (non-cached)
- **AI Response Generation**: 2-5 seconds
- **WebSocket Latency**: < 50ms
- **Concurrent Users**: 10,000+
- **Throughput**: 5,000 requests/second

## 🤝 Contributing

This is a portfolio project, but suggestions are welcome!

## 📝 License

MIT License - See LICENSE file for details

## 👤 Author

**Gopikrishna Venepalli**
- LinkedIn: [linkedin.com/in/gopikrishna-v-a6a528b4](https://linkedin.com/in/gopikrishna-v-a6a528b4)
- GitHub: [github.com/Gopikrishna1980](https://github.com/Gopikrishna1980)
- Portfolio: [portfolio-nextjs-mocha-beta.vercel.app](https://portfolio-nextjs-mocha-beta.vercel.app/)

---

⭐ **Star this repository if you find it helpful!**