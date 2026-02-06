import express from 'express';
import { authenticate, authorize } from '../middleware/auth.js';
import { forwardRequest } from '../utils/proxy.js';
import { asyncHandler } from '../middleware/errorHandler.js';
import { cacheMiddleware } from '../utils/redis.js';
import { aiRateLimiter } from '../middleware/rateLimiter.js';
import logger from '../utils/logger.js';

const router = express.Router();

/**
 * User service proxy routes
 * Demonstrates: Route proxying, authentication, caching
 */

// Get all users (admin only, cached)
router.get(
  '/users',
  authenticate,
  authorize('admin', 'agent'),
  cacheMiddleware('users', 300), // Cache for 5 minutes
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'user', '/api/users');
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

// Get user by ID
router.get(
  '/users/:id',
  authenticate,
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'user', `/api/users/${req.params.id}`);
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

// Update user
router.put(
  '/users/:id',
  authenticate,
  asyncHandler(async (req, res) => {
    // User can only update their own profile unless admin
    if (req.params.id !== req.userId && req.user.role !== 'admin') {
      return res.status(403).json({
        success: false,
        message: 'Forbidden: Can only update own profile',
      });
    }

    const result = await forwardRequest(req, 'user', `/api/users/${req.params.id}`);
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

// Delete user (admin only)
router.delete(
  '/users/:id',
  authenticate,
  authorize('admin'),
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'user', `/api/users/${req.params.id}`);
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

/**
 * Ticket service proxy routes
 * Demonstrates: WebSocket integration, event broadcasting
 */

// Get all tickets
router.get(
  '/tickets',
  authenticate,
  cacheMiddleware('tickets', 60), // Cache for 1 minute
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'ticket', '/api/tickets');
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

// Create ticket
router.post(
  '/tickets',
  authenticate,
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'ticket', '/api/tickets');
    
    if (result.success) {
      // Broadcast ticket creation via WebSocket - demonstrates event emission
      const io = req.app.get('io');
      io.to('agents').emit('ticket:created', result.data);
      
      logger.info('Ticket created', {
        ticketId: result.data.id,
        userId: req.userId,
      });
    }
    
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

// Get ticket by ID
router.get(
  '/tickets/:id',
  authenticate,
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'ticket', `/api/tickets/${req.params.id}`);
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

// Update ticket
router.put(
  '/tickets/:id',
  authenticate,
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'ticket', `/api/tickets/${req.params.id}`);
    
    if (result.success) {
      // Broadcast update - demonstrates WebSocket
      const io = req.app.get('io');
      io.to(`ticket-${req.params.id}`).emit('ticket:updated', result.data);
      
      logger.info('Ticket updated', {
        ticketId: req.params.id,
        userId: req.userId,
      });
    }
    
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

// Delete ticket (admin only)
router.delete(
  '/tickets/:id',
  authenticate,
  authorize('admin'),
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'ticket', `/api/tickets/${req.params.id}`);
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

/**
 * AI service proxy routes
 * Demonstrates: Rate limiting for expensive operations
 */

// Chat with AI
router.post(
  '/ai/chat',
  authenticate,
  aiRateLimiter, // Strict rate limit for AI operations
  asyncHandler(async (req, res) => {
    logger.info('AI chat request', {
      userId: req.userId,
      messageLength: req.body.message?.length,
    });

    const result = await forwardRequest(req, 'ai', '/api/chat');
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

// Classify ticket
router.post(
  '/ai/classify',
  authenticate,
  authorize('agent', 'admin'),
  aiRateLimiter,
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'ai', '/api/classify');
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

// Analyze sentiment
router.post(
  '/ai/sentiment',
  authenticate,
  authorize('agent', 'admin'),
  aiRateLimiter,
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'ai', '/api/sentiment');
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

// Generate response suggestion
router.post(
  '/ai/suggest',
  authenticate,
  authorize('agent', 'admin'),
  aiRateLimiter,
  asyncHandler(async (req, res) => {
    const result = await forwardRequest(req, 'ai', '/api/suggest');
    res.status(result.status).json(result.success ? result.data : result.error);
  })
);

export default router;
