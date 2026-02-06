import dotenv from 'dotenv';

// Load environment variables
dotenv.config();

// Configuration object with defaults
const config = {
  // Server
  env: process.env.NODE_ENV || 'development',
  port: parseInt(process.env.PORT, 10) || 8000,
  apiVersion: process.env.API_VERSION || 'v1',

  // Redis - demonstrates lexical scoping with nested object
  redis: {
    host: process.env.REDIS_HOST || 'localhost',
    port: parseInt(process.env.REDIS_PORT, 10) || 6379,
    password: process.env.REDIS_PASSWORD || undefined,
    db: parseInt(process.env.REDIS_DB, 10) || 0,
    cacheTTL: parseInt(process.env.CACHE_TTL, 10) || 3600,
  },

  // JWT Configuration
  jwt: {
    secret: process.env.JWT_SECRET || 'default-secret-change-me',
    expiresIn: process.env.JWT_EXPIRES_IN || '24h',
    refreshExpiresIn: process.env.JWT_REFRESH_EXPIRES_IN || '7d',
  },

  // Rate Limiting
  rateLimit: {
    windowMs: parseInt(process.env.RATE_LIMIT_WINDOW_MS, 10) || 15 * 60 * 1000, // 15 minutes
    max: parseInt(process.env.RATE_LIMIT_MAX_REQUESTS, 10) || 100,
  },

  // Microservices - demonstrates arrow functions for getters
  services: {
    user: process.env.USER_SERVICE_URL || 'http://localhost:8001',
    ticket: process.env.TICKET_SERVICE_URL || 'http://localhost:8002',
    ai: process.env.AI_SERVICE_URL || 'http://localhost:8003',
    
    // Arrow function method - demonstrates lexical scoping
    getServiceUrl: (serviceName) => {
      const services = config.services;
      return services[serviceName] || null;
    },
  },

  // CORS
  cors: {
    origin: process.env.CORS_ORIGIN?.split(',') || ['http://localhost:3000', 'http://localhost:4200'],
    credentials: true,
  },

  // Logging
  logging: {
    level: process.env.LOG_LEVEL || 'info',
    format: process.env.LOG_FORMAT || 'json',
  },

  // Timeouts
  timeout: {
    request: parseInt(process.env.REQUEST_TIMEOUT, 10) || 30000,
    keepAlive: parseInt(process.env.KEEP_ALIVE_TIMEOUT, 10) || 5000,
  },

  // Connection pooling
  maxConnections: parseInt(process.env.MAX_CONNECTIONS, 10) || 50,
};

// Helper function with arrow syntax - demonstrates closure
export const isDevelopment = () => config.env === 'development';
export const isProduction = () => config.env === 'production';

export default config;
