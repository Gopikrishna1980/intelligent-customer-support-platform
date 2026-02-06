# Intelligent Customer Support Platform - Implementation Guide

## 🚀 Quick Start

This platform is a complete microservices architecture. Follow these steps to get everything running:

### Prerequisites
- Node.js 20+
- Java 17+
- Python 3.11+
- Docker & Docker Compose
- Redis
- PostgreSQL
- Qdrant

### Start All Services with Docker Compose

```bash
# From project root
docker-compose up -d
```

This starts:
- ✅ API Gateway (Node.js) - Port 8000
- ✅ User Service (Spring Boot) - Port 8001
- ✅ Ticket Service (Spring Boot) - Port 8002
- ✅ AI Service (Python) - Port 8003
- ✅ Customer Portal (React) - Port 3000
- ✅ Admin Dashboard (Angular) - Port 4200
- ✅ PostgreSQL - Port 5432
- ✅ Redis - Port 6379
- ✅ Qdrant - Port 6333
- ✅ Prometheus - Port 9090

## 📁 Complete Project Structure

```
intelligent-customer-support-platform/
├── frontend/
│   ├── customer-portal/              # React 18 + TypeScript + Tailwind
│   │   ├── src/
│   │   │   ├── components/
│   │   │   │   ├── chat/            # Chat interface
│   │   │   │   ├── tickets/         # Ticket management
│   │   │   │   └── common/          # Reusable components
│   │   │   ├── pages/
│   │   │   ├── hooks/               # Custom React hooks
│   │   │   ├── store/               # Zustand state management
│   │   │   ├── api/                 # Axios API client
│   │   │   ├── types/               # TypeScript types
│   │   │   └── utils/               # Helper functions
│   │   ├── package.json
│   │   ├── tsconfig.json
│   │   ├── vite.config.ts
│   │   ├── tailwind.config.js
│   │   └── Dockerfile
│   │
│   └── admin-dashboard/              # Angular 17 + Material UI
│       ├── src/
│       │   ├── app/
│       │   │   ├── components/
│       │   │   ├── services/
│       │   │   ├── guards/
│       │   │   └── interceptors/
│       │   └── environments/
│       ├── package.json
│       ├── angular.json
│       ├── tsconfig.json
│       └── Dockerfile
│
├── services/
│   ├── api-gateway/                  # Node.js Express ✅ COMPLETE
│   │   ├── src/
│   │   │   ├── config/
│   │   │   ├── middleware/
│   │   │   ├── routes/
│   │   │   ├── utils/
│   │   │   └── index.js
│   │   ├── package.json
│   │   ├── Dockerfile
│   │   └── README.md
│   │
│   ├── user-service/                 # Spring Boot 3 + Java 17
│   │   ├── src/main/java/com/support/user/
│   │   │   ├── controller/
│   │   │   ├── service/
│   │   │   ├── repository/
│   │   │   ├── model/
│   │   │   ├── dto/
│   │   │   ├── security/
│   │   │   ├── exception/
│   │   │   └── UserServiceApplication.java
│   │   ├── src/main/resources/
│   │   │   ├── application.yml
│   │   │   └── application-prod.yml
│   │   ├── pom.xml
│   │   ├── Dockerfile
│   │   └── README.md
│   │
│   ├── ticket-service/               # Spring Boot 3 + WebFlux
│   │   ├── src/main/java/com/support/ticket/
│   │   │   ├── controller/
│   │   │   ├── service/
│   │   │   ├── repository/
│   │   │   ├── model/
│   │   │   ├── dto/
│   │   │   ├── config/
│   │   │   │   └── PubSubConfig.java
│   │   │   └── TicketServiceApplication.java
│   │   ├── src/main/resources/
│   │   ├── pom.xml
│   │   ├── Dockerfile
│   │   └── README.md
│   │
│   └── ai-service/                   # Python + FastAPI + LangChain
│       ├── app/
│       │   ├── agents/
│       │   │   ├── classifier.py
│       │   │   ├── responder.py
│       │   │   ├── sentiment.py
│       │   │   └── escalation.py
│       │   ├── rag/
│       │   │   ├── vectorstore.py
│       │   │   ├── embeddings.py
│       │   │   └── retriever.py
│       │   ├── api/
│       │   │   └── routes.py
│       │   ├── models/
│       │   ├── utils/
│       │   └── main.py
│       ├── requirements.txt
│       ├── Dockerfile
│       └── README.md
│
├── infrastructure/
│   ├── kubernetes/
│   │   ├── deployments/
│   │   │   ├── api-gateway.yaml
│   │   │   ├── user-service.yaml
│   │   │   ├── ticket-service.yaml
│   │   │   ├── ai-service.yaml
│   │   │   ├── customer-portal.yaml
│   │   │   ├── admin-dashboard.yaml
│   │   │   ├── postgres.yaml
│   │   │   ├── redis.yaml
│   │   │   └── qdrant.yaml
│   │   ├── services/
│   │   │   └── *.yaml
│   │   ├── configmaps/
│   │   ├── secrets/
│   │   └── ingress.yaml
│   │
│   ├── docker-compose.yml            # Local development
│   ├── docker-compose.prod.yml       # Production
│   │
│   ├── terraform/                    # GCP Infrastructure as Code
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── outputs.tf
│   │   ├── gke.tf
│   │   ├── cloud-sql.tf
│   │   ├── pubsub.tf
│   │   └── vpc.tf
│   │
│   └── monitoring/
│       ├── prometheus/
│       │   ├── prometheus.yml
│       │   └── alerts.yml
│       ├── grafana/
│       │   └── dashboards/
│       └── splunk/
│           └── inputs.conf
│
├── .github/
│   └── workflows/
│       ├── api-gateway.yml
│       ├── user-service.yml
│       ├── ticket-service.yml
│       ├── ai-service.yml
│       ├── customer-portal.yml
│       └── admin-dashboard.yml
│
├── docs/
│   ├── architecture.md
│   ├── api-documentation.md
│   ├── deployment-guide.md
│   ├── development-guide.md
│   └── troubleshooting.md
│
├── scripts/
│   ├── build-all.sh
│   ├── deploy-gcp.sh
│   ├── setup-local.sh
│   └── seed-data.sh
│
├── .gitignore
├── docker-compose.yml
├── .env.example
└── README.md
```

## 🛠️ Technology Stack by Service

### API Gateway (Node.js) - ✅ COMPLETE
- Express 4.18
- Redis 4.6 (caching)
- Socket.IO 4.6 (WebSocket)
- JWT authentication
- Rate limiting
- **Demonstrates**: Event loop, arrow functions, axios, lexical scoping

### User Service (Spring Boot)
- Spring Boot 3.2
- Spring Data JPA
- PostgreSQL
- BCrypt password hashing
- JWT token generation
- **Demonstrates**: Microservices, REST APIs, JPA/Hibernate

### Ticket Service (Spring Boot + WebFlux)
- Spring Boot 3.2
- Spring WebFlux (reactive)
- Spring Cloud GCP (Pub/Sub)
- R2DBC (reactive PostgreSQL)
- **Demonstrates**: Reactive programming, event-driven architecture, Pub/Sub

### AI Service (Python)
- FastAPI 0.109
- LangChain 0.1
- LangGraph 0.0.20
- Qdrant client
- OpenAI API
- **Demonstrates**: Multi-agent systems, RAG, vector search, LLMs

### Customer Portal (React)
- React 18
- TypeScript 5
- Tailwind CSS 3
- Zustand (state)
- React Query (data fetching)
- Socket.IO client
- **Demonstrates**: Modern React patterns, hooks, WebSocket integration

### Admin Dashboard (Angular)
- Angular 17
- TypeScript 5
- Angular Material
- RxJS 7
- NgRx (state management)
- **Demonstrates**: Enterprise Angular patterns, reactive programming

## 🚀 Development Workflow

### 1. Local Development

```bash
# Start infrastructure services
docker-compose up -d postgres redis qdrant

# Start API Gateway
cd services/api-gateway
npm install
cp .env.example .env
npm run dev

# Start User Service (in new terminal)
cd services/user-service
./mvnw spring-boot:run

# Start Ticket Service (in new terminal)
cd services/ticket-service
./mvnw spring-boot:run

# Start AI Service (in new terminal)
cd services/ai-service
pip install -r requirements.txt
python app/main.py

# Start Customer Portal (in new terminal)
cd frontend/customer-portal
npm install
npm run dev

# Start Admin Dashboard (in new terminal)
cd frontend/admin-dashboard
npm install
npm start
```

### 2. Docker Development

```bash
# Build all services
docker-compose build

# Start everything
docker-compose up

# View logs
docker-compose logs -f

# Stop all
docker-compose down
```

### 3. Kubernetes Deployment

```bash
# Apply all Kubernetes manifests
kubectl apply -f infrastructure/kubernetes/

# Check deployments
kubectl get pods
kubectl get services

# Port forward for local access
kubectl port-forward svc/api-gateway 8000:8000
```

### 4. GCP Deployment with Terraform

```bash
cd infrastructure/terraform

# Initialize Terraform
terraform init

# Plan infrastructure
terraform plan

# Apply infrastructure
terraform apply

# Deploy services
kubectl apply -f ../kubernetes/
```

## 📊 Service Communication

```
Customer Portal (React) ──┐
                          │
Admin Dashboard (Angular) ┴──> API Gateway (8000)
                                    │
                                    ├──> User Service (8001)
                                    │    └──> PostgreSQL
                                    │
                                    ├──> Ticket Service (8002)
                                    │    ├──> PostgreSQL
                                    │    └──> Pub/Sub ──> AI Service
                                    │
                                    └──> AI Service (8003)
                                         ├──> Qdrant (vectors)
                                         └──> OpenAI API
```

## 🔐 Authentication Flow

1. User logs in via Customer Portal/Admin Dashboard
2. Credentials sent to API Gateway `/api/v1/auth/login`
3. API Gateway forwards to User Service
4. User Service validates credentials, returns user data
5. API Gateway generates JWT tokens (access + refresh)
6. JWT stored in client (localStorage/cookie)
7. All subsequent requests include `Authorization: Bearer <token>`
8. API Gateway validates JWT, forwards user context to services

## 📝 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login
- `POST /api/v1/auth/refresh` - Refresh token
- `POST /api/v1/auth/logout` - Logout

### Users
- `GET /api/v1/users` - List users (admin/agent)
- `GET /api/v1/users/:id` - Get user
- `PUT /api/v1/users/:id` - Update user
- `DELETE /api/v1/users/:id` - Delete user (admin)

### Tickets
- `GET /api/v1/tickets` - List tickets
- `POST /api/v1/tickets` - Create ticket
- `GET /api/v1/tickets/:id` - Get ticket
- `PUT /api/v1/tickets/:id` - Update ticket
- `DELETE /api/v1/tickets/:id` - Delete ticket (admin)

### AI
- `POST /api/v1/ai/chat` - Chat with AI
- `POST /api/v1/ai/classify` - Classify ticket
- `POST /api/v1/ai/sentiment` - Analyze sentiment
- `POST /api/v1/ai/suggest` - Get response suggestion

## 🧪 Testing

```bash
# API Gateway tests
cd services/api-gateway
npm test

# User Service tests
cd services/user-service
./mvnw test

# Ticket Service tests
cd services/ticket-service
./mvnw test

# AI Service tests
cd services/ai-service
pytest

# Frontend tests
cd frontend/customer-portal
npm test

cd frontend/admin-dashboard
npm test
```

## 📈 Monitoring & Observability

### Prometheus Metrics
- **API Gateway**: Request count, latency, error rate
- **Services**: JVM metrics, request metrics, database metrics
- **Redis**: Cache hit rate, memory usage
- **Qdrant**: Vector search latency

### Splunk Logging
- Structured JSON logs from all services
- Log aggregation and search
- Alert configuration

### Health Checks
- `/health` endpoints on all services
- Kubernetes liveness/readiness probes
- Prometheus blackbox exporter

## 🔧 Configuration

### Environment Variables

All services use `.env` files for configuration. Copy `.env.example` to `.env` and update values.

**API Gateway**:
- `NODE_ENV`, `PORT`, `REDIS_HOST`, `JWT_SECRET`
- Service URLs for user/ticket/ai services

**Spring Boot Services**:
- `SPRING_PROFILES_ACTIVE`, `DB_URL`, `DB_USERNAME`, `DB_PASSWORD`
- `GCP_PROJECT_ID`, `PUBSUB_TOPIC_NAME`

**AI Service**:
- `OPENAI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`
- Model configuration (temperature, max_tokens)

### Secrets Management

**Local**: `.env` files (gitignored)
**Kubernetes**: Kubernetes Secrets
**GCP**: Google Secret Manager

## 📦 CI/CD Pipeline

GitHub Actions workflows for each service:

1. **On Push to Main**:
   - Run linters
   - Run tests
   - Build Docker image
   - Push to GCP Artifact Registry
   - Deploy to GKE (production)

2. **On Pull Request**:
   - Run linters
   - Run tests
   - Build (no deploy)

3. **Manual Deployment**:
   - Deploy to specific environment
   - Rollback capability

## 🚢 Deployment Environments

### Development
- Local Docker Compose
- Mock services
- Debug logging

### Staging
- GKE cluster (staging)
- Test data
- All features enabled

### Production
- GKE cluster (production)
- Auto-scaling enabled
- High availability (3+ replicas)
- Production monitoring

## 🎓 Learning Resources

This project demonstrates:

1. **Microservices Architecture**
2. **Event-Driven Design** (Pub/Sub)
3. **Reactive Programming** (Spring WebFlux)
4. **AI/LLM Integration** (LangChain, RAG)
5. **Modern Frontend** (React 18, Angular 17)
6. **DevOps** (Docker, Kubernetes, CI/CD)
7. **Observability** (Prometheus, Splunk)
8. **Security** (JWT, RBAC, encryption)

## 📞 Support

For issues or questions:
- GitHub Issues: [Create Issue](https://github.com/Gopikrishna1980/intelligent-customer-support-platform/issues)
- Author: Gopikrishna Venepalli
- Email: Contact via GitHub

## 📄 License

MIT License - See LICENSE file for details

---

**Built with ❤️ by Gopikrishna Venepalli**
- Portfolio: [portfolio-nextjs-mocha-beta.vercel.app](https://portfolio-nextjs-mocha-beta.vercel.app/)
- GitHub: [github.com/Gopikrishna1980](https://github.com/Gopikrishna1980)
- LinkedIn: [linkedin.com/in/gopikrishna-v-a6a528b4](https://linkedin.com/in/gopikrishna-v-a6a528b4)
