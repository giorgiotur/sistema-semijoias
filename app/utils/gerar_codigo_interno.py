from sqlalchemy.orm import Session
from app import models

PAD_WIDTH = 5  # número de dígitos no código (ex: 00001)

def gerar_codigo_interno(db: Session, empresa_id: int) -> str:
    """
    Gera automaticamente um código interno sequencial formatado (ex: '00001').
    Cria ou atualiza a sequência por empresa.
    """
    seq = db.query(models.SequenciaProduto).filter_by(empresa_id=empresa_id).first()

    if not seq:
        seq = models.SequenciaProduto(empresa_id=empresa_id, ultimo_numero=1)
        db.add(seq)
        db.commit()
        db.refresh(seq)
    else:
        seq.ultimo_numero += 1
        db.commit()

    # 🔢 Retorna o número formatado com zeros à esquerda
    return str(seq.ultimo_numero).zfill(PAD_WIDTH)


def gerar_numero_venda(db: Session, empresa_id: int) -> str:
    """
    Gera número de venda sequencial, garantindo que não exista duplicação na tabela vendas.
    Usa SELECT ... FOR UPDATE para travar concorrência.
    """
    from sqlalchemy import text

    try:
        # 🔒 Travar registro da empresa
        sql_lock = text("SELECT id, ultimo_numero FROM numero_venda WHERE empresa_id = :emp_id FOR UPDATE;")
        row = db.execute(sql_lock, {"emp_id": empresa_id}).fetchone()

        if row:
            ultimo = int(row.ultimo_numero)
        else:
            ultimo = 0
            db.execute(
                text("INSERT INTO numero_venda (empresa_id, ultimo_numero) VALUES (:emp_id, 0)"),
                {"emp_id": empresa_id},
            )

        # 🔁 Gera número novo e verifica se já existe
        novo_numero = ultimo + 1
        while True:
            codigo = f"VND-{novo_numero:06d}"
            existe = db.execute(
                text("SELECT 1 FROM vendas WHERE numero_venda = :codigo LIMIT 1"),
                {"codigo": codigo},
            ).fetchone()
            if not existe:
                break
            novo_numero += 1  # pula para o próximo número se já existir

        # 🧾 Atualiza contador no banco
        db.execute(
            text("UPDATE numero_venda SET ultimo_numero = :novo WHERE empresa_id = :emp_id"),
            {"novo": novo_numero, "emp_id": empresa_id},
        )
        db.commit()

        print(f"✅ Número de venda gerado para empresa {empresa_id}: VND-{novo_numero:06d}")
        return f"VND-{novo_numero:06d}"

    except Exception as e:
        db.rollback()
        print(f"❌ Erro ao gerar número de venda: {e}")
        raise
