const express = require('express');
const settings = require('./config/settings');
const Database = require('./config/database');
const { errorHandler } = require('./middlewares/errorHandler');
const CryptoService = require('./services/CryptoService');
const PaymentService = require('./services/PaymentService');
const CacheService = require('./services/CacheService');
const UserModel = require('./models/UserModel');
const CourseModel = require('./models/CourseModel');
const EnrollmentModel = require('./models/EnrollmentModel');
const PaymentModel = require('./models/PaymentModel');
const AuditLogModel = require('./models/AuditLogModel');
const CheckoutController = require('./controllers/CheckoutController');
const ReportController = require('./controllers/ReportController');
const UserController = require('./controllers/UserController');
const createCheckoutRoutes = require('./views/checkoutRoutes');
const createReportRoutes = require('./views/reportRoutes');
const createUserRoutes = require('./views/userRoutes');

async function buildApp(customSettings = settings) {
  const app = express();
  app.use(express.json());

  const cryptoService = new CryptoService();
  const paymentService = new PaymentService(customSettings);
  const cacheService = new CacheService();

  const db = new Database(customSettings.dbPath);
  await db.initSchemaAndSeed(cryptoService);

  const userModel = new UserModel(db);
  const courseModel = new CourseModel(db);
  const enrollmentModel = new EnrollmentModel(db);
  const paymentModel = new PaymentModel(db);
  const auditLogModel = new AuditLogModel(db);

  const checkoutController = new CheckoutController({
    db,
    userModel,
    courseModel,
    enrollmentModel,
    paymentModel,
    auditLogModel,
    cryptoService,
    paymentService,
    cacheService,
    settings: customSettings,
  });
  const reportController = new ReportController({ courseModel, settings: customSettings });
  const userController = new UserController({ userModel });

  app.use(createCheckoutRoutes(checkoutController));
  app.use(createReportRoutes(reportController));
  app.use(createUserRoutes(userController));
  app.use(errorHandler);

  return { app, db };
}

if (require.main === module) {
  buildApp()
    .then(({ app }) => {
      app.listen(settings.port, () => {
        console.info(`LMS API rodando na porta ${settings.port}...`);
      });
    })
    .catch((err) => {
      console.error('Falha ao iniciar aplicação:', err);
      process.exit(1);
    });
}

module.exports = { buildApp };
