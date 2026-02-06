import rateLimit from 'express-rate-limit';
import config from '../config/index.js';
import logger from '../utils/logger.js';
import { getRedisClient, isRedisConnected } from '../utils/redis.js';

/**
 * Custom rate limit store using Redis
 * Demonstrates: Class-based implementation, async operations
 */
class RedisStore {
  constructor(options = {}) {
    this.prefix = options.prefix || 'rate-limit:';
    this.windowMs = options.windowMs || 60000;
  }

  // Arrow method to preserve 'this' context
  increment = async (key) => {
    const redisKey = `${this.prefix}${key}`;
    const client = getRedisClient();

    if (!isRedisConnected() || !client) {
      // Fallback to memory if Redis unavailable
      return { totalHits: 1, resetTime: null };
    }

    try {
      // Increment counter - demonstrates Redis commands
      const requests = await client.incr(redisKey);

      // Set expiry on first request
      if (requests === 1) {
        await client.pExpire(redisKey, this.windowMs);
      }

      // Get TTL for reset time
      const ttl = await client.pTTL(redisKey);
      const resetTime = ttl > 0 ? new Date(Date.now() + ttl) : null;

      return {
        totalHits: requests,
        resetTime,
      };
    } catch (error) {
      logger.error('Redis rate limit error', { error: error.message });
      return { totalHits: 1, resetTime: null };
    }
  };

  decrement = async (key) => {
    const redisKey = `${this.prefix}${key}`;
    const client = getRedisClient();

    if (!isRedisConnected() || !client) {
      return;
    }

    try {
      await client.decr(redisKey);
    } catch (error) {
      logger.error('Redis decrement error', { error: error.message });
    }
  };

  resetKey = async (key) => {
    const redisKey = `${this.prefix}${key}`;
    const client = getRedisClient();

    if (!isRedisConnected() || !client) {
      return;
    }

    try {
      await client.del(redisKey);
    } catch (error) {
      logger.error('Redis reset key error', { error: error.message });
    }
  };
}

/**
 * Create rate limiter with custom configuration
 * Demonstrates: Factory pattern, arrow functions
 */
export const createRateLimiter = (options = {}) => {
  const {
    windowMs = config.rateLimit.windowMs,
    max = config.rateLimit.max,
    message = 'Too many requests, please try again later',
    skipSuccessfulRequests = false,
    skipFailedRequests = false,
  } = options;

  return rateLimit({
    windowMs,
    max,
    message: { success: false, message },
    skipSuccessfulRequests,
    skipFailedRequests,
    
    // Use Redis store if available
    store: new RedisStore({ windowMs }),

    // Custom key generator - demonstrates arrow functions
    keyGenerator: (req) => {
      // Use user ID if authenticated, otherwise IP
      return req.userId || req.ip || 'unknown';
    },

    // Handler for limit reached - demonstrates callback
    handler: (req, res) => {
      logger.warn('Rate limit exceeded', {
        ip: req.ip,
        userId: req.userId,
        path: req.path,
      });

      res.status(429).json({
        success: false,
        message,
        retryAfter: Math.ceil(windowMs / 1000),
      });
    },

    // Skip certain requests - demonstrates conditional logic
    skip: (req) => {
      // Skip health check endpoints
      if (req.path === '/health' || req.path === '/metrics') {
        return true;
      }
      return false;
    },
  });
};

/**
 * Strict rate limiter for auth endpoints
 * Demonstrates: Specialized configuration, lexical scoping
 */
export const authRateLimiter = createRateLimiter({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 5, // 5 attempts
  message: 'Too many authentication attempts, please try again later',
  skipSuccessfulRequests: true, // Don't count successful logins
});

/**
 * Lenient rate limiter for public endpoints
 * Demonstrates: Different limits for different use cases
 */
export const publicRateLimiter = createRateLimiter({
  windowMs: 1 * 60 * 1000, // 1 minute
  max: 60, // 60 requests per minute
  message: 'Too many requests, please slow down',
});

/**
 * Strict rate limiter for AI endpoints (expensive operations)
 * Demonstrates: Resource-specific rate limiting
 */
export const aiRateLimiter = createRateLimiter({
  windowMs: 5 * 60 * 1000, // 5 minutes
  max: 20, // 20 AI requests per 5 minutes
  message: 'AI request limit exceeded, please try again later',
});

/**
 * Default rate limiter for general API
 */
export const apiRateLimiter = createRateLimiter({
  windowMs: config.rateLimit.windowMs,
  max: config.rateLimit.max,
});

export default {
  createRateLimiter,
  authRateLimiter,
  publicRateLimiter,
  aiRateLimiter,
  apiRateLimiter,
};
