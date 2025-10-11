import rateLimit from 'express-rate-limit';
import logger from '../utils/logger.js';

export const rateLimiter = rateLimit({
  windowMs: parseInt(process.env.RATE_LIMIT_WINDOW_MS) || 60000, // 1 minute
  max: parseInt(process.env.RATE_LIMIT_MAX_REQUESTS) || 100, // 100 requests per minute
  message: {
    success: false,
    error: 'Too many requests, please try again later.',
    retryAfter: 60
  },
  handler: (req, res) => {
    logger.warn('Rate limit exceeded', {
      ip: req.ip,
      path: req.path
    });
    res.status(429).json({
      success: false,
      error: 'Too many requests, please try again later.',
      retryAfter: 60
    });
  },
  standardHeaders: true,
  legacyHeaders: false,
});

export default rateLimiter;