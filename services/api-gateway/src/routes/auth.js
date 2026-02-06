import express from 'express';
import { body, validationResult } from 'express-validator';
import jwt from 'jsonwebtoken';
import { proxyRequest } from '../utils/proxy.js';
import { generateToken, generateRefreshToken, verifyToken } from '../middleware/auth.js';
import { authRateLimiter } from '../middleware/rateLimiter.js';
import { asyncHandler, handleValidationError } from '../middleware/errorHandler.js';
import { setCache, deleteCache } from '../utils/redis.js';
import config from '../config/index.js';
import logger from '../utils/logger.js';

const router = express.Router();

/**
 * Login endpoint
 * Demonstrates: Validation, async/await, error handling, JWT generation
 */
router.post(
  '/login',
  authRateLimiter,
  [
    body('email').isEmail().withMessage('Valid email is required'),
    body('password').isLength({ min: 6 }).withMessage('Password must be at least 6 characters'),
  ],
  asyncHandler(async (req, res) => {
    // Validate input - demonstrates validation pattern
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json(handleValidationError(errors.array()));
    }

    const { email, password } = req.body;

    logger.info('Login attempt', { email });

    // Forward to user service for authentication - demonstrates service proxy
    const response = await proxyRequest({
      service: 'user',
      method: 'POST',
      path: '/api/auth/login',
      data: { email, password },
    });

    if (!response.success) {
      logger.warn('Login failed', { email, reason: response.error?.message });
      return res.status(response.status).json(response.error);
    }

    const user = response.data.user;

    // Generate JWT tokens - demonstrates token generation
    const accessToken = generateToken({
      id: user.id,
      email: user.email,
      role: user.role,
    });

    const refreshToken = generateRefreshToken({
      id: user.id,
    });

    // Cache user data - demonstrates Redis caching with arrow function
    await setCache(`user:${user.id}`, user, 3600);

    logger.info('Login successful', { userId: user.id, email });

    res.json({
      success: true,
      message: 'Login successful',
      data: {
        user: {
          id: user.id,
          email: user.email,
          name: user.name,
          role: user.role,
        },
        accessToken,
        refreshToken,
        expiresIn: '24h',
      },
    });
  })
);

/**
 * Register endpoint
 * Demonstrates: Input validation, async operations
 */
router.post(
  '/register',
  authRateLimiter,
  [
    body('email').isEmail().withMessage('Valid email is required'),
    body('password')
      .isLength({ min: 8 })
      .withMessage('Password must be at least 8 characters')
      .matches(/^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)/)
      .withMessage('Password must contain uppercase, lowercase and number'),
    body('name').trim().isLength({ min: 2 }).withMessage('Name is required'),
  ],
  asyncHandler(async (req, res) => {
    // Validate input
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json(handleValidationError(errors.array()));
    }

    const { email, password, name } = req.body;

    logger.info('Registration attempt', { email, name });

    // Forward to user service - demonstrates proxy pattern
    const response = await proxyRequest({
      service: 'user',
      method: 'POST',
      path: '/api/auth/register',
      data: { email, password, name },
    });

    if (!response.success) {
      logger.warn('Registration failed', { email, reason: response.error?.message });
      return res.status(response.status).json(response.error);
    }

    const user = response.data.user;

    // Generate tokens
    const accessToken = generateToken({
      id: user.id,
      email: user.email,
      role: user.role,
    });

    const refreshToken = generateRefreshToken({
      id: user.id,
    });

    logger.info('Registration successful', { userId: user.id, email });

    res.status(201).json({
      success: true,
      message: 'Registration successful',
      data: {
        user: {
          id: user.id,
          email: user.email,
          name: user.name,
          role: user.role,
        },
        accessToken,
        refreshToken,
      },
    });
  })
);

/**
 * Refresh token endpoint
 * Demonstrates: Token refresh pattern, validation
 */
router.post(
  '/refresh',
  [
    body('refreshToken').notEmpty().withMessage('Refresh token is required'),
  ],
  asyncHandler(async (req, res) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
      return res.status(400).json(handleValidationError(errors.array()));
    }

    const { refreshToken } = req.body;

    // Verify refresh token
    try {
      const decoded = jwt.verify(refreshToken, config.jwt.secret);

      // Generate new access token
      const accessToken = generateToken({
        id: decoded.id,
        email: decoded.email,
        role: decoded.role,
      });

      logger.info('Token refreshed', { userId: decoded.id });

      res.json({
        success: true,
        data: {
          accessToken,
          expiresIn: '24h',
        },
      });
    } catch (error) {
      logger.warn('Token refresh failed', { error: error.message });
      res.status(401).json({
        success: false,
        message: 'Invalid refresh token',
      });
    }
  })
);

/**
 * Logout endpoint
 * Demonstrates: Cache invalidation, cleanup
 */
router.post(
  '/logout',
  asyncHandler(async (req, res) => {
    const userId = req.body.userId;

    if (userId) {
      // Clear cached user data - demonstrates cache invalidation
      await deleteCache(`user:${userId}`);
      logger.info('User logged out', { userId });
    }

    res.json({
      success: true,
      message: 'Logged out successfully',
    });
  })
);

export default router;
