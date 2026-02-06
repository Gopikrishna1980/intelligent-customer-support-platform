import jwt from 'jsonwebtoken';
import config from '../config/index.js';
import logger from '../utils/logger.js';

/**
 * Generate JWT token
 * Demonstrates: Arrow functions, object destructuring
 */
export const generateToken = (payload, expiresIn = config.jwt.expiresIn) => {
  try {
    return jwt.sign(payload, config.jwt.secret, { expiresIn });
  } catch (error) {
    logger.error('Error generating token', { error: error.message });
    throw error;
  }
};

/**
 * Verify JWT token
 * Demonstrates: Error handling, async operations
 */
export const verifyToken = (token) => {
  try {
    return jwt.verify(token, config.jwt.secret);
  } catch (error) {
    logger.error('Token verification failed', { error: error.message });
    throw error;
  }
};

/**
 * Auth middleware - JWT verification
 * Demonstrates: Middleware pattern, async/await, arrow functions, lexical scoping
 */
export const authenticate = async (req, res, next) => {
  try {
    // Extract token from Authorization header
    const authHeader = req.headers.authorization;

    if (!authHeader || !authHeader.startsWith('Bearer ')) {
      return res.status(401).json({
        success: false,
        message: 'No token provided',
      });
    }

    // Get token - demonstrates string manipulation
    const token = authHeader.substring(7); // Remove 'Bearer ' prefix

    // Verify token - demonstrates try-catch for error handling
    const decoded = verifyToken(token);

    // Attach user to request object - demonstrates object mutation
    req.user = decoded;
    req.userId = decoded.id || decoded.userId;

    logger.debug('User authenticated', { userId: req.userId });

    next();
  } catch (error) {
    logger.error('Authentication error', { error: error.message });

    if (error.name === 'TokenExpiredError') {
      return res.status(401).json({
        success: false,
        message: 'Token expired',
      });
    }

    if (error.name === 'JsonWebTokenError') {
      return res.status(401).json({
        success: false,
        message: 'Invalid token',
      });
    }

    return res.status(500).json({
      success: false,
      message: 'Authentication failed',
    });
  }
};

/**
 * Role-based authorization middleware factory
 * Demonstrates: Higher-order functions, closure, lexical scoping
 */
export const authorize = (...allowedRoles) => {
  // Returns middleware function - demonstrates closure
  return (req, res, next) => {
    // Access to allowedRoles through lexical scope
    if (!req.user) {
      return res.status(401).json({
        success: false,
        message: 'Authentication required',
      });
    }

    const userRole = req.user.role;

    // Check if user has required role - demonstrates array methods
    if (!allowedRoles.includes(userRole)) {
      logger.warn('Authorization failed', {
        userId: req.userId,
        userRole,
        requiredRoles: allowedRoles,
      });

      return res.status(403).json({
        success: false,
        message: 'Insufficient permissions',
      });
    }

    logger.debug('User authorized', {
      userId: req.userId,
      role: userRole,
    });

    next();
  };
};

/**
 * Optional auth middleware - doesn't fail if no token
 * Demonstrates: Conditional logic, arrow functions
 */
export const optionalAuth = async (req, res, next) => {
  try {
    const authHeader = req.headers.authorization;

    if (authHeader && authHeader.startsWith('Bearer ')) {
      const token = authHeader.substring(7);
      const decoded = verifyToken(token);
      
      req.user = decoded;
      req.userId = decoded.id || decoded.userId;
    }

    next();
  } catch (error) {
    // Log but don't block request
    logger.debug('Optional auth skipped', { error: error.message });
    next();
  }
};

/**
 * Refresh token generation
 * Demonstrates: Token refresh pattern
 */
export const generateRefreshToken = (payload) => {
  return generateToken(payload, config.jwt.refreshExpiresIn);
};

export default {
  generateToken,
  verifyToken,
  authenticate,
  authorize,
  optionalAuth,
  generateRefreshToken,
};
