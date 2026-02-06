import express from 'express';
import cors from 'cors';
import helmet from 'helmet';
import compression from 'compression';
import morgan from 'morgan';
import { Server } from 'socket.io';
import http from 'http';

// Import configuration and utilities
import config from './config/index.js';
import logger from './utils/logger.js';
import { initRedis, closeRedis } from './utils/redis.js';

// Import middleware
import { errorHandler, notFoundHandler } from './middleware/errorHandler.js';
import { apiRateLimiter } from './middleware/rateLimiter.js';

// Import routes (to be created)
import healthRoutes from './routes/health.js';
import authRoutes from './routes/auth.js';
import proxyRoutes from './routes/proxy.js';

/**
 * Initialize Express application
 * Demonstrates: Express setup, middleware chain, arrow functions
 */
const app = express();
const server = http.createServer(app);

// Initialize Socket.IO - demonstrates WebSocket setup
const io = new Server(server, {
  cors: {
    origin: config.cors.origin,
    credentials: true,
  },
});

/**
 * Apply middleware
 * Demonstrates: Middleware chain, configuration
 */

// Security middleware
app.use(helmet());

// CORS configuration
app.use(cors(config.cors));

// Compression middleware
app.use(compression());

// Body parsing middleware
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true, limit: '10mb' }));

// Request logging - demonstrates morgan integration
if (config.env === 'development') {
  app.use(morgan('dev'));
} else {
  app.use(morgan('combined', {
    stream: {
      write: (message) => logger.info(message.trim()),
    },
  }));
}

// Rate limiting - demonstrates middleware application
app.use('/api', apiRateLimiter);

// Request ID middleware - demonstrates custom middleware, closure
app.use((req, res, next) => {
  req.id = `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  res.setHeader('X-Request-ID', req.id);
  next();
});

// Log incoming requests - demonstrates arrow function middleware
app.use((req, res, next) => {
  logger.info('Incoming request', {
    requestId: req.id,
    method: req.method,
    path: req.path,
    ip: req.ip,
    userAgent: req.get('user-agent'),
  });
  next();
});

/**
 * Mount routes
 * Demonstrates: Route organization, API versioning
 */
app.use('/health', healthRoutes);
app.use(`/api/${config.apiVersion}/auth`, authRoutes);
app.use(`/api/${config.apiVersion}`, proxyRoutes);

// Root endpoint
app.get('/', (req, res) => {
  res.json({
    success: true,
    message: 'API Gateway is running',
    version: config.apiVersion,
    environment: config.env,
    timestamp: new Date().toISOString(),
  });
});

/**
 * WebSocket connection handling
 * Demonstrates: Socket.IO, event handling, arrow functions
 */
io.on('connection', (socket) => {
  logger.info('WebSocket client connected', { socketId: socket.id });

  // Join room based on user ID - demonstrates event handlers
  socket.on('join', (data) => {
    const { userId, room } = data;
    socket.join(room || `user-${userId}`);
    logger.info('User joined room', { userId, room, socketId: socket.id });

    socket.emit('joined', {
      success: true,
      room: room || `user-${userId}`,
    });
  });

  // Handle ticket updates - demonstrates event broadcasting
  socket.on('ticket:update', (data) => {
    // Broadcast to all clients in room
    io.to(data.room).emit('ticket:updated', data);
  });

  // Handle disconnection
  socket.on('disconnect', () => {
    logger.info('WebSocket client disconnected', { socketId: socket.id });
  });

  // Error handling
  socket.on('error', (error) => {
    logger.error('WebSocket error', {
      socketId: socket.id,
      error: error.message,
    });
  });
});

// Attach io to app for use in routes - demonstrates object extension
app.set('io', io);

/**
 * Error handling middleware (must be last)
 */
app.use(notFoundHandler);
app.use(errorHandler);

/**
 * Start server
 * Demonstrates: Async initialization, error handling, cleanup
 */
const startServer = async () => {
  try {
    // Initialize Redis connection - demonstrates async initialization
    logger.info('Initializing Redis connection...');
    await initRedis();
    logger.info('Redis connected successfully');

    // Start HTTP server - demonstrates server startup
    server.listen(config.port, () => {
      logger.info(`🚀 API Gateway started`, {
        port: config.port,
        environment: config.env,
        nodeVersion: process.version,
        pid: process.pid,
      });

      logger.info(`📡 Health check: http://localhost:${config.port}/health`);
      logger.info(`🔗 API endpoint: http://localhost:${config.port}/api/${config.apiVersion}`);
    });

    // Handle server errors
    server.on('error', (error) => {
      logger.error('Server error', { error: error.message });
      process.exit(1);
    });

  } catch (error) {
    logger.error('Failed to start server', {
      error: error.message,
      stack: error.stack,
    });
    process.exit(1);
  }
};

/**
 * Graceful shutdown
 * Demonstrates: Cleanup, signal handling, async operations
 */
const gracefulShutdown = async (signal) => {
  logger.info(`Received ${signal}, starting graceful shutdown...`);

  // Close HTTP server - demonstrates proper cleanup
  server.close(async () => {
    logger.info('HTTP server closed');

    try {
      // Close Redis connection
      await closeRedis();
      logger.info('Redis connection closed');

      // Close WebSocket connections
      io.close(() => {
        logger.info('WebSocket server closed');
      });

      logger.info('Graceful shutdown completed');
      process.exit(0);
    } catch (error) {
      logger.error('Error during shutdown', { error: error.message });
      process.exit(1);
    }
  });

  // Force shutdown after timeout
  setTimeout(() => {
    logger.error('Forceful shutdown after timeout');
    process.exit(1);
  }, 10000); // 10 seconds
};

/**
 * Process event handlers
 * Demonstrates: Signal handling, error handling
 */
process.on('SIGTERM', () => gracefulShutdown('SIGTERM'));
process.on('SIGINT', () => gracefulShutdown('SIGINT'));

process.on('uncaughtException', (error) => {
  logger.error('Uncaught exception', {
    error: error.message,
    stack: error.stack,
  });
  gracefulShutdown('uncaughtException');
});

process.on('unhandledRejection', (reason, promise) => {
  logger.error('Unhandled rejection', {
    reason,
    promise,
  });
});

// Start the server
startServer();

export default app;
