class CacheService {
  constructor() {
    this.store = new Map();
  }

  set(key, value) {
    console.info(`[CACHE] Armazenando chave: ${key}`);
    this.store.set(key, value);
  }

  get(key) {
    return this.store.get(key);
  }
}

module.exports = CacheService;
