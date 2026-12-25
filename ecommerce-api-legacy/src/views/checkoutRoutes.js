const express = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');

function createCheckoutRoutes(checkoutController) {
  const router = express.Router();
  router.post('/api/checkout', asyncHandler((req, res) => checkoutController.checkout(req, res)));
  return router;
}

module.exports = createCheckoutRoutes;
