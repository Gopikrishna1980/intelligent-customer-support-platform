import axios from 'axios';
import config from '../config/index.js';
import logger from './logger.js';

/**
 * Create axios instance with default configuration
 * Demonstrates: Axios configuration, interceptors, closures
 */
const createAxiosInstance = (baseURL, timeout = config.timeout.request) => {
  const instance = axios.create({
    baseURL,
    timeout,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // Request interceptor - demonstrates interceptors, arrow functions
  instance.interceptors.request.use(
    (config) => {
      // Log outgoing request
      logger.debug('Outgoing request', {
        method: config.method,
        url: config.url,
        service: baseURL,
      });

      return config;
    },
    (error) => {
      logger.error('Request interceptor error', { error: error.message });
      return Promise.reject(error);
    }
  );

  // Response interceptor - demonstrates error handling
  instance.interceptors.response.use(
    (response) => {
      // Log successful response
      logger.debug('Response received', {
        status: response.status,
        url: response.config.url,
      });

      return response;
    },
    (error) => {
      // Handle axios errors
      handleAxiosError(error);
      return Promise.reject(error);
    }
  );

  return instance;
};

/**
 * Handle Axios errors
 * Demonstrates: Error handling, destructuring, conditional logic
 */
const handleAxiosError = (error) => {
  if (error.response) {
    // Server responded with error status
    logger.error('Service error response', {
      status: error.response.status,
      data: error.response.data,
      url: error.config?.url,
    });
  } else if (error.request) {
    // Request made but no response
    logger.error('Service no response', {
      url: error.config?.url,
      message: 'No response received from service',
    });
  } else {
    // Error setting up request
    logger.error('Service request setup error', {
      message: error.message,
    });
  }
};

/**
 * Service clients - demonstrates object with methods
 */
const serviceClients = {
  user: createAxiosInstance(config.services.user),
  ticket: createAxiosInstance(config.services.ticket),
  ai: createAxiosInstance(config.services.ai),
};

/**
 * Proxy request to microservice
 * Demonstrates: Async/await, object destructuring, error handling
 */
export const proxyRequest = async ({
  service,
  method = 'GET',
  path,
  data = null,
  headers = {},
  params = {},
}) => {
  try {
    const client = serviceClients[service];

    if (!client) {
      throw new Error(`Invalid service: ${service}`);
    }

    // Make request - demonstrates axios usage
    const response = await client({
      method,
      url: path,
      data,
      headers,
      params,
    });

    return {
      success: true,
      data: response.data,
      status: response.status,
    };
  } catch (error) {
    logger.error('Proxy request failed', {
      service,
      path,
      error: error.message,
    });

    // Return error response
    return {
      success: false,
      error: error.response?.data || { message: error.message },
      status: error.response?.status || 500,
    };
  }
};

/**
 * Forward request with user context
 * Demonstrates: Header manipulation, object spreading
 */
export const forwardRequest = async (req, service, path) => {
  const headers = {
    ...req.headers,
    // Forward auth token if present
    ...(req.headers.authorization && {
      authorization: req.headers.authorization,
    }),
    // Add user context
    'x-user-id': req.userId,
    'x-user-role': req.user?.role,
  };

  return proxyRequest({
    service,
    method: req.method,
    path,
    data: req.body,
    headers,
    params: req.query,
  });
};

/**
 * Batch requests to multiple services
 * Demonstrates: Promise.all, parallel execution, arrow functions
 */
export const batchRequests = async (requests) => {
  try {
    // Execute all requests in parallel - demonstrates event loop
    const responses = await Promise.all(
      requests.map(request => proxyRequest(request))
    );

    // Check if all successful
    const allSuccessful = responses.every(res => res.success);

    return {
      success: allSuccessful,
      responses,
    };
  } catch (error) {
    logger.error('Batch request failed', { error: error.message });
    throw error;
  }
};

/**
 * Circuit breaker state for each service
 * Demonstrates: Closure, state management
 */
const circuitBreakerState = {};

/**
 * Initialize circuit breaker for a service
 */
const initCircuitBreaker = (service) => {
  if (!circuitBreakerState[service]) {
    circuitBreakerState[service] = {
      failures: 0,
      lastFailureTime: null,
      state: 'CLOSED', // CLOSED, OPEN, HALF_OPEN
      threshold: 5,
      timeout: 60000, // 1 minute
    };
  }
  return circuitBreakerState[service];
};

/**
 * Proxy with circuit breaker pattern
 * Demonstrates: Design patterns, state management
 */
export const proxyWithCircuitBreaker = async (options) => {
  const { service } = options;
  const breaker = initCircuitBreaker(service);

  // Check circuit breaker state
  if (breaker.state === 'OPEN') {
    const now = Date.now();
    const timeSinceFailure = now - breaker.lastFailureTime;

    // Check if timeout expired
    if (timeSinceFailure > breaker.timeout) {
      breaker.state = 'HALF_OPEN';
      logger.info('Circuit breaker half-open', { service });
    } else {
      logger.warn('Circuit breaker open', { service });
      return {
        success: false,
        error: { message: 'Service temporarily unavailable' },
        status: 503,
      };
    }
  }

  // Make request
  const result = await proxyRequest(options);

  // Update circuit breaker
  if (result.success) {
    // Reset on success
    breaker.failures = 0;
    breaker.state = 'CLOSED';
  } else {
    // Increment failures
    breaker.failures++;
    breaker.lastFailureTime = Date.now();

    // Open circuit if threshold exceeded
    if (breaker.failures >= breaker.threshold) {
      breaker.state = 'OPEN';
      logger.error('Circuit breaker opened', {
        service,
        failures: breaker.failures,
      });
    }
  }

  return result;
};

/**
 * Get service health
 * Demonstrates: Health check pattern
 */
export const checkServiceHealth = async (service) => {
  try {
    const response = await proxyRequest({
      service,
      method: 'GET',
      path: '/health',
    });

    return response.success;
  } catch (error) {
    return false;
  }
};

export default {
  proxyRequest,
  forwardRequest,
  batchRequests,
  proxyWithCircuitBreaker,
  checkServiceHealth,
};
