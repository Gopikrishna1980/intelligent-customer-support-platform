import { createClient } from 'redis';
import config from '../config/index.js';
import logger from './logger.js';

// Redis client instance - demonstrates closure and lexical scoping
let redisClient = null;
let isConnected = false;

/**
 * Initialize Redis connection
 * Demonstrates: Async/await, arrow functions, error handling
 */
export const initRedis = async () => {
  try {
    // Create Redis client with configuration
    redisClient = createClient({
      socket: {
        host: config.redis.host,
        port: config.redis.port,
        connectTimeout: 10000,
      },
      password: config.redis.password || undefined,
      database: config.redis.db,
    });

    // Event listeners - demonstrates event loop concepts
    redisClient.on('error', (err) => {
      logger.error('Redis Client Error', { error: err.message });
      isConnected = false;
    });

    redisClient.on('connect', () => {
      logger.info('Redis client connecting...');
    });

    redisClient.on('ready', () => {
      logger.info('Redis client ready');
      isConnected = true;
    });

    redisClient.on('end', () => {
      logger.info('Redis client disconnected');
      isConnected = false;
    });

    // Connect to Redis - non-blocking async operation
    await redisClient.connect();
    
    return redisClient;
  } catch (error) {
    logger.error('Failed to initialize Redis', { error: error.message });
    throw error;
  }
};

/**
 * Get cached data
 * Demonstrates: Async/await, arrow functions, lexical scoping
 */
export const getCache = async (key) => {
  // Check if client is connected - lexical scope access to isConnected
  if (!isConnected || !redisClient) {
    logger.warn('Redis not connected, skipping cache read');
    return null;
  }

  try {
    const data = await redisClient.get(key);
    
    if (data) {
      logger.debug(`Cache hit for key: ${key}`);
      return JSON.parse(data);
    }
    
    logger.debug(`Cache miss for key: ${key}`);
    return null;
  } catch (error) {
    logger.error('Error reading from cache', { key, error: error.message });
    return null;
  }
};

/**
 * Set cache data with TTL
 * Demonstrates: Async/await, default parameters, arrow functions
 */
export const setCache = async (key, value, ttl = config.redis.cacheTTL) => {
  if (!isConnected || !redisClient) {
    logger.warn('Redis not connected, skipping cache write');
    return false;
  }

  try {
    const serializedValue = JSON.stringify(value);
    await redisClient.setEx(key, ttl, serializedValue);
    
    logger.debug(`Cache set for key: ${key}`, { ttl });
    return true;
  } catch (error) {
    logger.error('Error writing to cache', { key, error: error.message });
    return false;
  }
};

/**
 * Delete cached data
 * Demonstrates: Async operations
 */
export const deleteCache = async (key) => {
  if (!isConnected || !redisClient) {
    return false;
  }

  try {
    await redisClient.del(key);
    logger.debug(`Cache deleted for key: ${key}`);
    return true;
  } catch (error) {
    logger.error('Error deleting from cache', { key, error: error.message });
    return false;
  }
};

/**
 * Delete multiple cache keys matching pattern
 * Demonstrates: Async/await, array operations with arrow functions
 */
export const deleteCachePattern = async (pattern) => {
  if (!isConnected || !redisClient) {
    return 0;
  }

  try {
    const keys = await redisClient.keys(pattern);
    
    if (keys.length === 0) {
      return 0;
    }

    // Delete all matching keys - demonstrates Promise.all for parallel operations
    await Promise.all(keys.map(key => redisClient.del(key)));
    
    logger.debug(`Deleted ${keys.length} cache keys matching pattern: ${pattern}`);
    return keys.length;
  } catch (error) {
    logger.error('Error deleting cache pattern', { pattern, error: error.message });
    return 0;
  }
};

/**
 * Cache middleware factory
 * Demonstrates: Closure, lexical scoping, higher-order functions
 */
export const cacheMiddleware = (keyPrefix, ttl = config.redis.cacheTTL) => {
  // Returns middleware function - demonstrates closure
  return async (req, res, next) => {
    // Only cache GET requests
    if (req.method !== 'GET') {
      return next();
    }

    // Generate cache key - lexical scope access to keyPrefix
    const cacheKey = `${keyPrefix}:${req.originalUrl}`;

    try {
      // Try to get cached response
      const cachedData = await getCache(cacheKey);

      if (cachedData) {
        logger.info('Serving from cache', { key: cacheKey });
        return res.json(cachedData);
      }

      // Store original res.json - demonstrates function reference
      const originalJson = res.json.bind(res);

      // Override res.json to cache response
      res.json = (data) => {
        // Cache the response asynchronously (non-blocking)
        setCache(cacheKey, data, ttl).catch(err => {
          logger.error('Failed to cache response', { error: err.message });
        });

        // Send response immediately
        return originalJson(data);
      };

      next();
    } catch (error) {
      logger.error('Cache middleware error', { error: error.message });
      next(); // Continue without caching on error
    }
  };
};

/**
 * Get Redis connection status
 * Demonstrates: Getter function, lexical scope
 */
export const isRedisConnected = () => isConnected;

/**
 * Get Redis client instance
 * Demonstrates: Getter function
 */
export const getRedisClient = () => redisClient;

/**
 * Close Redis connection
 * Demonstrates: Cleanup, async operation
 */
export const closeRedis = async () => {
  if (redisClient) {
    await redisClient.quit();
    redisClient = null;
    isConnected = false;
    logger.info('Redis connection closed');
  }
};

export default {
  initRedis,
  getCache,
  setCache,
  deleteCache,
  deleteCachePattern,
  cacheMiddleware,
  isRedisConnected,
  getRedisClient,
  closeRedis,
};
