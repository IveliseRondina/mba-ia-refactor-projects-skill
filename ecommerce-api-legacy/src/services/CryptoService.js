const crypto = require('crypto');

const SCRYPT_KEY_LENGTH = 64;
const SALT_BYTES = 16;

class CryptoService {
  hashPassword(password) {
    return new Promise((resolve, reject) => {
      const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
      crypto.scrypt(String(password), salt, SCRYPT_KEY_LENGTH, (err, derivedKey) => {
        if (err) return reject(err);
        return resolve(`${salt}:${derivedKey.toString('hex')}`);
      });
    });
  }
}

module.exports = CryptoService;
