const { NotFoundError, ValidationError } = require('../middlewares/errorHandler');

class UserController {
  constructor({ userModel }) {
    this.userModel = userModel;
  }

  async deleteUser(req, res) {
    const userId = Number(req.params.id);
    if (!Number.isInteger(userId) || userId <= 0) {
      throw new ValidationError('ID de usuário inválido');
    }

    const existingUser = await this.userModel.findById(userId);
    if (!existingUser) {
      throw new NotFoundError('Usuário não encontrado');
    }

    await this.userModel.deleteWithCascade(userId);
    return res.status(200).json({
      msg: 'Usuário e registros associados removidos com sucesso',
    });
  }
}

module.exports = UserController;
