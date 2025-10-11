import logger from '../utils/logger.js';

export const errorHandler = (err, req, res, next) => {
  // Log error
  logger.error('Error occurred:', {
    message: err.message,
    stack: err.stack,
    path: req.path,
    method: req.method
  });

  // Determine status code
  const statusCode = err.statusCode || 500;

  // Prepare error response
  const errorResponse = {
    success: false,
    error: {
      message: err.message || 'Internal server error',
      type: err.name || 'Error',
      ...(process.env.NODE_ENV === 'development' && {
        stack: err.stack
      })
    },
    timestamp: new Date().toISOString()
  };

  // Send response
  res.status(statusCode).json(errorResponse);
};

export default errorHandler;