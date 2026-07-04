"""
app.py
Planejador de Sonhos Financeiros - API

MVP desenvolvido para o Desafio Full Stack Básico.
Implementa uma API REST em Flask + SQLite que permite ao usuário cadastrar
"sonhos" (objetivos financeiros), registrar aportes (depósitos) e acompanhar
automaticamente o progresso, a projeção de conclusão e alertas de atraso.
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from flasgger import Swagger
from datetime import datetime, date
import sqlite3

from database import get_connection, init_db

app = Flask(__name__)

# Permite que o front-end (aberto via file:// ou outra origem) chame a API
CORS(app)

# Configuração do Swagger / OpenAPI
app.config["SWAGGER"] = {
    "title": "Planejador de Sonhos Financeiros - API",
    "uiversion": 3,
    "specs_route": "/apidocs/",
}
swagger_template = {
    "info": {
        "title": "Planejador de Sonhos Financeiros",
        "description": (
            "API REST para cadastro de objetivos financeiros (sonhos), "
            "registro de aportes e acompanhamento automático de progresso, "
            "projeção de conclusão e alertas de metas atrasadas."
        ),
        "version": "1.0.0",
    }
}
swagger = Swagger(app, template=swagger_template)

init_db()


# ---------------------------------------------------------------------------
# Funções auxiliares de cálculo
# ---------------------------------------------------------------------------

def calcular_progresso(objetivo, aportes):
    """
    Calcula, a partir de um objetivo e sua lista de aportes:
    - valor_atual: soma de todos os aportes
    - progresso_percentual
    - valor_restante
    - valor_mensal_necessario (para bater a meta no prazo original)
    - meses_restantes (com base na data de criação + prazo)
    - ritmo_medio_mensal (baseado no histórico real de aportes)
    - projecao_conclusao (data estimada de conclusão no ritmo atual)
    - status_alerta: 'em_dia', 'atrasado' ou 'concluido'
    """
    valor_total = objetivo["valor_total"]
    valor_atual = sum(a["valor"] for a in aportes)
    valor_restante = max(valor_total - valor_atual, 0)
    progresso_percentual = round((valor_atual / valor_total) * 100, 2) if valor_total > 0 else 0

    data_criacao = datetime.strptime(objetivo["data_criacao"], "%Y-%m-%d")
    data_prazo_final = _add_months(data_criacao, objetivo["prazo_meses"])
    hoje = datetime.now()

    meses_restantes = max(_month_diff(hoje, data_prazo_final), 0)
    valor_mensal_necessario = round(valor_restante / meses_restantes, 2) if meses_restantes > 0 else valor_restante

    # Ritmo médio mensal real, baseado em quantos dias já se passaram desde a criação
    # (uso de dias/30.44 em vez de meses inteiros evita distorção quando o objetivo
    # foi criado há poucos dias ou no mesmo dia do primeiro aporte)
    dias_decorridos = max((hoje - data_criacao).days, 1)
    meses_decorridos_fracionado = max(dias_decorridos / 30.44, 1 / 30.44)
    ritmo_medio_mensal = round(valor_atual / meses_decorridos_fracionado, 2) if valor_atual > 0 else 0

    if valor_restante <= 0:
        status_alerta = "concluido"
        projecao_conclusao = None
    else:
        if ritmo_medio_mensal > 0:
            meses_para_concluir = valor_restante / ritmo_medio_mensal
            projecao_conclusao = _add_months(hoje, round(meses_para_concluir))
            projecao_conclusao = projecao_conclusao.strftime("%Y-%m-%d")
            # Atrasado se a projeção no ritmo atual passa do prazo combinado
            status_alerta = "atrasado" if projecao_conclusao > data_prazo_final.strftime("%Y-%m-%d") else "em_dia"
        else:
            projecao_conclusao = None
            status_alerta = "atrasado" if hoje > data_prazo_final else "em_dia"

    return {
        "valor_atual": round(valor_atual, 2),
        "valor_restante": round(valor_restante, 2),
        "progresso_percentual": progresso_percentual,
        "valor_mensal_necessario": valor_mensal_necessario,
        "meses_restantes": meses_restantes,
        "ritmo_medio_mensal": ritmo_medio_mensal,
        "data_prazo_final": data_prazo_final.strftime("%Y-%m-%d"),
        "projecao_conclusao": projecao_conclusao,
        "status_alerta": status_alerta,
    }


def _add_months(dt, months):
    month = dt.month - 1 + months
    year = dt.year + month // 12
    month = month % 12 + 1
    day = min(dt.day, 28)
    return datetime(year, month, day)


def _month_diff(d1, d2):
    return (d2.year - d1.year) * 12 + (d2.month - d1.month)


def row_to_dict(row):
    return dict(row) if row else None


# ---------------------------------------------------------------------------
# Rotas: CATEGORIAS
# ---------------------------------------------------------------------------

@app.route("/categorias", methods=["GET"])
def listar_categorias():
    """
    Lista todas as categorias de sonhos disponíveis
    ---
    tags:
      - Categorias
    responses:
      200:
        description: Lista de categorias
    """
    conn = get_connection()
    categorias = conn.execute("SELECT * FROM categorias ORDER BY nome").fetchall()
    conn.close()
    return jsonify([dict(c) for c in categorias]), 200


@app.route("/categorias", methods=["POST"])
def cadastrar_categoria():
    """
    Cadastra uma nova categoria de sonho
    ---
    tags:
      - Categorias
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - nome
          properties:
            nome:
              type: string
              example: "Casamento"
            icone:
              type: string
              example: "💍"
            cor:
              type: string
              example: "#E91E63"
    responses:
      201:
        description: Categoria criada com sucesso
      400:
        description: Dados inválidos
      409:
        description: Categoria já existe
    """
    data = request.get_json(silent=True) or {}
    nome = data.get("nome")
    if not nome:
        return jsonify({"erro": "O campo 'nome' é obrigatório."}), 400

    icone = data.get("icone", "⭐")
    cor = data.get("cor", "#6C63FF")

    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO categorias (nome, icone, cor) VALUES (?, ?, ?)",
            (nome, icone, cor),
        )
        conn.commit()
        nova_categoria = conn.execute(
            "SELECT * FROM categorias WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return jsonify(dict(nova_categoria)), 201
    except sqlite3.IntegrityError:
        return jsonify({"erro": "Já existe uma categoria com esse nome."}), 409
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Rotas: OBJETIVOS (sonhos)
# ---------------------------------------------------------------------------

@app.route("/objetivos", methods=["POST"])
def cadastrar_objetivo():
    """
    Cadastra um novo objetivo financeiro (sonho)
    ---
    tags:
      - Objetivos
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - nome
            - valor_total
            - prazo_meses
          properties:
            nome:
              type: string
              example: "Viagem para o Japão"
            valor_total:
              type: number
              example: 15000.00
            prazo_meses:
              type: integer
              example: 18
            categoria_id:
              type: integer
              example: 2
    responses:
      201:
        description: Objetivo criado com sucesso
      400:
        description: Dados inválidos
    """
    data = request.get_json(silent=True) or {}
    nome = data.get("nome")
    valor_total = data.get("valor_total")
    prazo_meses = data.get("prazo_meses")
    categoria_id = data.get("categoria_id")

    if not nome or valor_total is None or prazo_meses is None:
        return jsonify({"erro": "Os campos 'nome', 'valor_total' e 'prazo_meses' são obrigatórios."}), 400
    try:
        valor_total = float(valor_total)
        prazo_meses = int(prazo_meses)
        if valor_total <= 0 or prazo_meses <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"erro": "'valor_total' deve ser numérico positivo e 'prazo_meses' inteiro positivo."}), 400

    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO objetivos (nome, valor_total, prazo_meses, categoria_id, data_criacao, status)
           VALUES (?, ?, ?, ?, ?, 'em_andamento')""",
        (nome, valor_total, prazo_meses, categoria_id, date.today().isoformat()),
    )
    conn.commit()
    novo = conn.execute("SELECT * FROM objetivos WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return jsonify(dict(novo)), 201


@app.route("/objetivos", methods=["GET"])
def buscar_usuarios_objetivos():
    """
    Lista todos os objetivos cadastrados, já com progresso calculado
    ---
    tags:
      - Objetivos
    responses:
      200:
        description: Lista de objetivos com progresso
    """
    conn = get_connection()
    objetivos = conn.execute("""
        SELECT o.*, c.nome as categoria_nome, c.icone as categoria_icone, c.cor as categoria_cor
        FROM objetivos o
        LEFT JOIN categorias c ON o.categoria_id = c.id
        ORDER BY o.data_criacao DESC
    """).fetchall()

    resultado = []
    for obj in objetivos:
        aportes = conn.execute(
            "SELECT * FROM aportes WHERE objetivo_id = ?", (obj["id"],)
        ).fetchall()
        item = dict(obj)
        item["progresso"] = calcular_progresso(obj, aportes)
        resultado.append(item)

    conn.close()
    return jsonify(resultado), 200


@app.route("/objetivos/<int:objetivo_id>", methods=["GET"])
def buscar_objetivo(objetivo_id):
    """
    Busca um objetivo específico pelo ID, com progresso e histórico de aportes
    ---
    tags:
      - Objetivos
    parameters:
      - in: path
        name: objetivo_id
        type: integer
        required: true
    responses:
      200:
        description: Objetivo encontrado
      404:
        description: Objetivo não encontrado
    """
    conn = get_connection()
    obj = conn.execute("""
        SELECT o.*, c.nome as categoria_nome, c.icone as categoria_icone, c.cor as categoria_cor
        FROM objetivos o
        LEFT JOIN categorias c ON o.categoria_id = c.id
        WHERE o.id = ?
    """, (objetivo_id,)).fetchone()

    if not obj:
        conn.close()
        return jsonify({"erro": "Objetivo não encontrado."}), 404

    aportes = conn.execute(
        "SELECT * FROM aportes WHERE objetivo_id = ? ORDER BY data DESC", (objetivo_id,)
    ).fetchall()

    resultado = dict(obj)
    resultado["progresso"] = calcular_progresso(obj, aportes)
    resultado["aportes"] = [dict(a) for a in aportes]

    conn.close()
    return jsonify(resultado), 200


@app.route("/objetivos/<int:objetivo_id>", methods=["PUT"])
def atualizar_objetivo(objetivo_id):
    """
    Atualiza os dados de um objetivo (nome, valor total, prazo ou categoria)
    ---
    tags:
      - Objetivos
    parameters:
      - in: path
        name: objetivo_id
        type: integer
        required: true
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            nome:
              type: string
            valor_total:
              type: number
            prazo_meses:
              type: integer
            categoria_id:
              type: integer
    responses:
      200:
        description: Objetivo atualizado
      404:
        description: Objetivo não encontrado
    """
    conn = get_connection()
    existente = conn.execute("SELECT * FROM objetivos WHERE id = ?", (objetivo_id,)).fetchone()
    if not existente:
        conn.close()
        return jsonify({"erro": "Objetivo não encontrado."}), 404

    data = request.get_json(silent=True) or {}
    nome = data.get("nome", existente["nome"])
    valor_total = data.get("valor_total", existente["valor_total"])
    prazo_meses = data.get("prazo_meses", existente["prazo_meses"])
    categoria_id = data.get("categoria_id", existente["categoria_id"])

    conn.execute(
        "UPDATE objetivos SET nome = ?, valor_total = ?, prazo_meses = ?, categoria_id = ? WHERE id = ?",
        (nome, valor_total, prazo_meses, categoria_id, objetivo_id),
    )
    conn.commit()
    atualizado = conn.execute("SELECT * FROM objetivos WHERE id = ?", (objetivo_id,)).fetchone()
    conn.close()
    return jsonify(dict(atualizado)), 200


@app.route("/objetivos/<int:objetivo_id>", methods=["DELETE"])
def deletar_objetivo(objetivo_id):
    """
    Remove um objetivo e todos os aportes associados a ele
    ---
    tags:
      - Objetivos
    parameters:
      - in: path
        name: objetivo_id
        type: integer
        required: true
    responses:
      200:
        description: Objetivo removido com sucesso
      404:
        description: Objetivo não encontrado
    """
    conn = get_connection()
    existente = conn.execute("SELECT * FROM objetivos WHERE id = ?", (objetivo_id,)).fetchone()
    if not existente:
        conn.close()
        return jsonify({"erro": "Objetivo não encontrado."}), 404

    conn.execute("DELETE FROM aportes WHERE objetivo_id = ?", (objetivo_id,))
    conn.execute("DELETE FROM objetivos WHERE id = ?", (objetivo_id,))
    conn.commit()
    conn.close()
    return jsonify({"mensagem": "Objetivo removido com sucesso."}), 200


@app.route("/objetivos/<int:objetivo_id>/progresso", methods=["GET"])
def progresso_objetivo(objetivo_id):
    """
    Retorna apenas o cálculo detalhado de progresso, projeção e alerta de um objetivo
    ---
    tags:
      - Objetivos
    parameters:
      - in: path
        name: objetivo_id
        type: integer
        required: true
    responses:
      200:
        description: Dados de progresso calculados
      404:
        description: Objetivo não encontrado
    """
    conn = get_connection()
    obj = conn.execute("SELECT * FROM objetivos WHERE id = ?", (objetivo_id,)).fetchone()
    if not obj:
        conn.close()
        return jsonify({"erro": "Objetivo não encontrado."}), 404

    aportes = conn.execute("SELECT * FROM aportes WHERE objetivo_id = ?", (objetivo_id,)).fetchall()
    conn.close()
    return jsonify(calcular_progresso(obj, aportes)), 200


# ---------------------------------------------------------------------------
# Rotas: APORTES
# ---------------------------------------------------------------------------

@app.route("/aportes", methods=["POST"])
def cadastrar_aporte():
    """
    Registra um novo aporte (depósito) para um objetivo
    ---
    tags:
      - Aportes
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - objetivo_id
            - valor
          properties:
            objetivo_id:
              type: integer
              example: 1
            valor:
              type: number
              example: 500.00
            data:
              type: string
              example: "2026-07-01"
            observacao:
              type: string
              example: "Guardado do 13º salário"
    responses:
      201:
        description: Aporte registrado com sucesso
      400:
        description: Dados inválidos
      404:
        description: Objetivo não encontrado
    """
    data = request.get_json(silent=True) or {}
    objetivo_id = data.get("objetivo_id")
    valor = data.get("valor")
    data_aporte = data.get("data", date.today().isoformat())
    observacao = data.get("observacao", "")

    if not objetivo_id or valor is None:
        return jsonify({"erro": "Os campos 'objetivo_id' e 'valor' são obrigatórios."}), 400
    try:
        valor = float(valor)
        if valor <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"erro": "'valor' deve ser numérico e positivo."}), 400

    conn = get_connection()
    objetivo = conn.execute("SELECT * FROM objetivos WHERE id = ?", (objetivo_id,)).fetchone()
    if not objetivo:
        conn.close()
        return jsonify({"erro": "Objetivo não encontrado."}), 404

    cur = conn.execute(
        "INSERT INTO aportes (objetivo_id, valor, data, observacao) VALUES (?, ?, ?, ?)",
        (objetivo_id, valor, data_aporte, observacao),
    )

    # Atualiza status do objetivo para 'concluido' se atingir a meta
    aportes = conn.execute("SELECT * FROM aportes WHERE objetivo_id = ?", (objetivo_id,)).fetchall()
    total = sum(a["valor"] for a in aportes) + valor - valor  # recalculado abaixo após commit
    conn.commit()

    aportes_atualizados = conn.execute("SELECT * FROM aportes WHERE objetivo_id = ?", (objetivo_id,)).fetchall()
    total_atual = sum(a["valor"] for a in aportes_atualizados)
    if total_atual >= objetivo["valor_total"]:
        conn.execute("UPDATE objetivos SET status = 'concluido' WHERE id = ?", (objetivo_id,))
        conn.commit()

    novo_aporte = conn.execute("SELECT * FROM aportes WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return jsonify(dict(novo_aporte)), 201


@app.route("/aportes/<int:objetivo_id>", methods=["GET"])
def listar_aportes(objetivo_id):
    """
    Lista todos os aportes realizados para um objetivo específico
    ---
    tags:
      - Aportes
    parameters:
      - in: path
        name: objetivo_id
        type: integer
        required: true
    responses:
      200:
        description: Lista de aportes
      404:
        description: Objetivo não encontrado
    """
    conn = get_connection()
    objetivo = conn.execute("SELECT * FROM objetivos WHERE id = ?", (objetivo_id,)).fetchone()
    if not objetivo:
        conn.close()
        return jsonify({"erro": "Objetivo não encontrado."}), 404

    aportes = conn.execute(
        "SELECT * FROM aportes WHERE objetivo_id = ? ORDER BY data DESC", (objetivo_id,)
    ).fetchall()
    conn.close()
    return jsonify([dict(a) for a in aportes]), 200


@app.route("/aportes/<int:aporte_id>", methods=["DELETE"])
def deletar_aporte(aporte_id):
    """
    Remove um aporte específico
    ---
    tags:
      - Aportes
    parameters:
      - in: path
        name: aporte_id
        type: integer
        required: true
    responses:
      200:
        description: Aporte removido com sucesso
      404:
        description: Aporte não encontrado
    """
    conn = get_connection()
    existente = conn.execute("SELECT * FROM aportes WHERE id = ?", (aporte_id,)).fetchone()
    if not existente:
        conn.close()
        return jsonify({"erro": "Aporte não encontrado."}), 404

    conn.execute("DELETE FROM aportes WHERE id = ?", (aporte_id,))
    conn.commit()
    conn.close()
    return jsonify({"mensagem": "Aporte removido com sucesso."}), 200


# ---------------------------------------------------------------------------
# Rota: DASHBOARD (resumo geral)
# ---------------------------------------------------------------------------

@app.route("/dashboard", methods=["GET"])
def dashboard():
    """
    Retorna um resumo geral de todos os sonhos do usuário
    ---
    tags:
      - Dashboard
    responses:
      200:
        description: Resumo geral com totais e alertas
    """
    conn = get_connection()
    objetivos = conn.execute("SELECT * FROM objetivos").fetchall()

    total_guardado = 0
    total_meta = 0
    sonhos_atrasados = 0
    sonhos_concluidos = 0

    for obj in objetivos:
        aportes = conn.execute("SELECT * FROM aportes WHERE objetivo_id = ?", (obj["id"],)).fetchall()
        progresso = calcular_progresso(obj, aportes)
        total_guardado += progresso["valor_atual"]
        total_meta += obj["valor_total"]
        if progresso["status_alerta"] == "atrasado":
            sonhos_atrasados += 1
        if progresso["status_alerta"] == "concluido":
            sonhos_concluidos += 1

    conn.close()
    return jsonify({
        "total_sonhos": len(objetivos),
        "sonhos_em_andamento": len(objetivos) - sonhos_concluidos,
        "sonhos_concluidos": sonhos_concluidos,
        "sonhos_atrasados": sonhos_atrasados,
        "total_guardado": round(total_guardado, 2),
        "total_meta_geral": round(total_meta, 2),
        "progresso_geral_percentual": round((total_guardado / total_meta) * 100, 2) if total_meta > 0 else 0,
    }), 200


if __name__ == "__main__":
    app.run(debug=True, port=5000)
