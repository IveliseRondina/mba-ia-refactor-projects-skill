const express = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');

function createReportRoutes(reportController) {
  const router = express.Router();
  router.get(
    '/api/admin/financial-report',
    asyncHandler((req, res) => reportController.getFinancialReport(req, res))
  );
  return router;
}

module.exports = createReportRoutes;
