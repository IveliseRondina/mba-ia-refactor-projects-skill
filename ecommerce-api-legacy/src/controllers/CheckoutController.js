const { NotFoundError, ValidationError } = require('../middlewares/errorHandler');

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

class CheckoutController {
  constructor({
    db,
    userModel,
    courseModel,
    enrollmentModel,
    paymentModel,
    auditLogModel,
    cryptoService,
    paymentService,
    cacheService,
    settings,
  }) {
    this.db = db;
    this.userModel = userModel;
    this.courseModel = courseModel;
    this.enrollmentModel = enrollmentModel;
    this.paymentModel = paymentModel;
    this.auditLogModel = auditLogModel;
    this.cryptoService = cryptoService;
    this.paymentService = paymentService;
    this.cacheService = cacheService;
    this.settings = settings;
  }

  async checkout(req, res) {
    const {
      usr: userName,
      eml: email,
      pwd: password,
      c_id: courseId,
      card: cardNumber,
    } = req.body || {};

    if (!userName || !email || !courseId || !cardNumber) {
      throw new ValidationError('Campos obrigatórios: usr, eml, c_id e card');
    }
    if (!EMAIL_REGEX.test(String(email))) {
      throw new ValidationError('Email inválido');
    }
    if (!Number.isInteger(Number(courseId)) || Number(courseId) <= 0) {
      throw new ValidationError('ID do curso inválido');
    }

    const course = await this.courseModel.findActiveById(Number(courseId));
    if (!course) {
      throw new NotFoundError('Curso não encontrado');
    }

    const paymentStatus = this.paymentService.processCharge(cardNumber, course.price);
    if (paymentStatus === this.settings.paymentStatus.DENIED) {
      throw new ValidationError('Pagamento recusado');
    }

    const existingUser = await this.userModel.findByEmail(email);
    const passwordHash = existingUser
      ? null
      : await this.cryptoService.hashPassword(password || this.settings.defaultPasswordFallback);

    const { userId, enrollmentId } = await this.db.runInTransaction(async () => {
      const resolvedUserId = existingUser
        ? existingUser.id
        : await this.userModel.create(userName, email, passwordHash);

      const newEnrollmentId = await this.enrollmentModel.create(resolvedUserId, course.id);
      await this.paymentModel.create(newEnrollmentId, course.price, paymentStatus);
      await this.auditLogModel.create(`Checkout curso ${course.id} por ${resolvedUserId}`);

      return { userId: resolvedUserId, enrollmentId: newEnrollmentId };
    });

    this.cacheService.set(`last_checkout_${userId}`, course.title);
    return res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
  }
}

module.exports = CheckoutController;
