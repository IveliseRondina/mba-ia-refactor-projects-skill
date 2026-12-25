const settings = {
  port: Number(process.env.PORT) || 3000,
  dbPath: process.env.DB_PATH || ':memory:',
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || 'test_gateway_key',
  smtpUser: process.env.SMTP_USER || 'no-reply@example.com',
  approvedCardPrefix: '4',
  defaultPasswordFallback: '123456',
  paymentStatus: {
    PAID: 'PAID',
    DENIED: 'DENIED',
  },
};

module.exports = settings;
