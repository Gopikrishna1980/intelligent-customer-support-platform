import express from 'express';
import { checkServiceHealth } from '../utils/proxy.js';
import { isRedisConnected } from '../utils/redis.js';
import logger from '../utils/logger.js';

const router = express.Router();

/**
 * Health check endpoint
 * Demonstrates: Express routing, async operations, status checks
 */
router.get('/', async (req, res) => {
  try {
    const startTime = Date.now();

    // Check Redis connection - demonstrates async health checks
    const redisHealthy = isRedisConnected();

    // Check downstream services - demonstrates Promise.all for parallel checks
    const [userServiceHealthy, ticketServiceHealthy, aiServiceHealthy] = await Promise.all([
      checkServiceHealth('user'),
      checkServiceHealth('ticket'),
      checkServiceHealth('ai'),
    ]);

    const responseTime = Date.now() - startTime;

    // Determine overall health - demonstrates conditional logic
    const isHealthy = redisHealthy && userServiceHealthy && ticketServiceHealthy;

    const healthStatus = {
      status: isHealthy ? 'healthy' : 'degraded',
      timestamp: new Date().toISOString(),
      uptime: process.uptime(),
      responseTime: `${responseTime}ms`,
      services: {
        redis: {
          status: redisHealthy ? 'up' : 'down',
        },
        userService: {
          status: userServiceHealthy ? 'up' : 'down',
        },
        ticketService: {
          status: ticketServiceHealthy ? 'up' : 'down',
        },
        aiService: {
          status: aiServiceHealthy ? 'up' : 'down',
          note: 'AI service health check is optional',
        },
      },
      system: {
        memory: {
          used: `${Math.round(process.memoryUsage().heapUsed / 1024 / 1024)}MB`,
          total: `${Math.round(process.memoryUsage().heapTotal / 1024 / 1024)}MB`,
        },
        cpu: process.cpuUsage(),
        nodeVersion: process.version,
        platform: process.platform,
      },
    };

    // Log health check
    logger.debug('Health check completed', {
      status: healthStatus.status,
      responseTime,
    });

    // Return appropriate status code
    const statusCode = isHealthy ? 200 : 503;
    res.status(statusCode).json(healthStatus);

  } catch (error) {
    logger.error('Health check failed', { error: error.message });
    
    res.status(503).json({
      status: 'unhealthy',
      error: error.message,
      timestamp: new Date().toISOString(),
    });
  }
});

/**
 * Readiness probe
 * Demonstrates: Kubernetes-style health checks
 */
router.get('/ready', async (req, res) => {
  const redisHealthy = isRedisConnected();
  
  if (redisHealthy) {
    res.status(200).json({ ready: true });
  } else {
    res.status(503).json({ ready: false });
  }
});

/**
 * Liveness probe
 * Demonstrates: Simple alive check
 */
router.get('/live', (req, res) => {
  res.status(200).json({ alive: true });
});

export default router;
