import logger from '../utils/logger.js';

/**
 * Global error handler middleware
 * Demonstrates: Error handling, switch statements, arrow functions
 */
export const errorHandler = (err, req, res, next) => {
  // Log the error
  logger.error('Error occurred', {
    message: err.message,
    stack: err.stack,
    path: req.path,
    method: req.method,
    userId: req.userId,
  });

  // Default error
  let statusCode = err.statusCode || 500;
  let message = err.message || 'Internal Server Error';

  // Handle specific error types
  switch (err.name) {
    case 'ValidationError':
      statusCode = 400;
      message = 'Validation Error';
      break;
    
    case 'UnauthorizedError':
    case 'JsonWebTokenError':
      statusCode = 401;
      message = 'Unauthorized';
      break;
    
    case 'TokenExpiredError':
      statusCode = 401;
      message = 'Token expired';
      break;
    
    case 'ForbiddenError':
      statusCode = 403;
      message = 'Forbidden';
      break;
    
    case 'NotFoundError':
      statusCode = 404;
      message = 'Resource not found';
      break;
    
    case 'ConflictError':
      statusCode = 409;
      message = 'Conflict';
      break;
    
    default:
      // Keep default values
      break;
  }

  // Send error response
  res.status(statusCode).json({
    success: false,
    message,
    ...(process.env.NODE_ENV === 'development' && {
      stack: err.stack,
      error: err,
    }),
  });
};

/**
 * 404 handler middleware
 * Demonstrates: Route handling, arrow function
 */
export const notFoundHandler = (req, res) => {
  logger.warn('Route not found', {
    path: req.path,
    method: req.method,
    ip: req.ip,
  });

  res.status(404).json({
    success: false,
    message: `Route ${req.method} ${req.path} not found`,
  });
};

/**
 * Async error wrapper
 * Demonstrates: Higher-order function, closure, async/await, error handling
 */
export const asyncHandler = (fn) => {
  // Returns wrapped function - demonstrates closure
  return (req, res, next) => {
    // Execute async function and catch any errors
    Promise.resolve(fn(req, res, next)).catch(next);
  };
};

/**
 * Custom error class
 * Demonstrates: Class extension, constructor
 */
export class ApiError extends Error {
  constructor(statusCode, message) {
    super(message);
    this.statusCode = statusCode;
    this.name = 'ApiError';
    Error.captureStackTrace(this, this.constructor);
  }
}

/**
 * Validation error handler
 * Demonstrates: Error transformation, array methods
 */
export const handleValidationError = (errors) => {
  // Transform validation errors to readable format
  const messages = errors.map(error => ({
    field: error.param || error.path,
    message: error.msg || error.message,
  }));

  return {
    success: false,
    message: 'Validation failed',
    errors: messages,
  };
};

export default {
  errorHandler,
  notFoundHandler,
  asyncHandler,
  ApiError,
  handleValidationError,
};
