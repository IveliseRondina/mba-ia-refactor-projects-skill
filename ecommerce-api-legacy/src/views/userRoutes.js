const express = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');

function createUserRoutes(userController) {
  const router = express.Router();
  router.delete('/api/users/:id', asyncHandler((req, res) => userController.deleteUser(req, res)));
  return router;
}

module.exports = createUserRoutes;
