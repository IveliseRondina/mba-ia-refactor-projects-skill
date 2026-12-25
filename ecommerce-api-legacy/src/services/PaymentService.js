class PaymentService {
  constructor(settings) {
    this.approvedPrefix = settings.approvedCardPrefix;
    this.paymentStatus = settings.paymentStatus;
  }

  maskCard(cardNumber) {
    const clean = String(cardNumber || '');
    const last4 = clean.slice(-4);
    return `****-****-****-${last4}`;
  }

  processCharge(cardNumber, amount) {
    const maskedCard = this.maskCard(cardNumber);
    console.info(`[PAYMENT] Processando pagamento de ${amount} no cartão ${maskedCard}`);
    const approved = String(cardNumber).startsWith(this.approvedPrefix);
    return approved ? this.paymentStatus.PAID : this.paymentStatus.DENIED;
  }
}

module.exports = PaymentService;
