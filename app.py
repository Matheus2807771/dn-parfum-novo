from flask import Flask, render_template, jsonify, request, redirect, session
import json, os, re, unicodedata
from datetime import datetime, timedelta
from database import get_connection, init_db

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static",
    static_url_path="/static"
)

app.secret_key = "dn_parfum_secret_2024"

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")


# ============================================================
# CONFIG
# ============================================================

def load_config():
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


# ============================================================
# UTILITÁRIOS
# ============================================================

def sanitizar_nome(nome: str) -> str:
    if not nome:
        return ""
    nome = re.sub(r"[\''´`]", "", nome)
    nome = unicodedata.normalize("NFKD", nome)
    nome = "".join(c for c in nome if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", nome).strip()


def row_to_dict(row):
    return dict(row) if row else None


# ============================================================
# PÁGINAS DO SITE
# ============================================================

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/kit")
def kit():
    cfg = load_config()
    kits_ativos = {k: v for k, v in cfg["kits"].items() if v.get("ativo", True)}
    kits_dict = {int(k): v["preco"] for k, v in kits_ativos.items()}
    return render_template("index.html", kits=kits_dict, whatsapp=cfg["whatsapp"])


# ============================================================
# API SITE — PERFUMES E KITS
# ============================================================

@app.route("/api/perfumes")
def api_perfumes():
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, nome, categoria, img_local, img_url FROM perfumes WHERE ativo = 1 ORDER BY nome"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/kits")
def api_kits():
    cfg = load_config()
    kits_ativos = {k: v for k, v in cfg["kits"].items() if v.get("ativo", True)}
    return jsonify(kits_ativos)


# ============================================================
# API SITE — REGISTRAR PEDIDO
# ============================================================

@app.route("/api/registrar-pedido", methods=["POST"])
def registrar_pedido():
    try:
        data = request.json

        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO pedidos (
                kit_quantidade, kit_preco,
                cliente_nome, cliente_telefone,
                cliente_cep, cliente_rua, cliente_numero,
                cliente_bairro, cliente_cidade, cliente_uf, cliente_complemento,
                frete_valor, frete_tipo, valor_total, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pendente')
        """, (
            int(data.get("kit_quantidade", 0)),
            float(data.get("kit_preco", 0)),
            data.get("cliente_nome", ""),
            data.get("cliente_telefone", ""),
            data.get("cliente_cep", ""),
            data.get("cliente_rua", ""),
            data.get("cliente_numero", ""),
            data.get("cliente_bairro", ""),
            data.get("cliente_cidade", ""),
            data.get("cliente_uf", ""),
            data.get("cliente_complemento", ""),
            float(data.get("frete_valor", 0)),
            data.get("frete_tipo", ""),
            float(data.get("valor_total", 0))
        ))

        pedido_id = cur.lastrowid

        for p in data.get("perfumes", []):
            cur.execute("""
                INSERT INTO pedido_itens (pedido_id, perfume_nome, perfume_categoria, quantidade)
                VALUES (?, ?, ?, ?)
            """, (
                pedido_id,
                sanitizar_nome(p.get("nome", "")),
                p.get("categoria", ""),
                int(p.get("quantidade", 1))
            ))

        conn.commit()
        conn.close()

        return jsonify({"sucesso": True, "pedido_id": pedido_id})

    except Exception as e:
        print("ERRO AO REGISTRAR PEDIDO:", e)
        return jsonify({"erro": str(e)}), 500


# ============================================================
# ADMIN — LOGIN / LOGOUT
# ============================================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        senha = request.form.get("password", "")
        if senha == load_config().get("admin_password", ""):
            session["admin_logged"] = True
            return redirect("/admin")
        return render_template("admin_login.html", erro="Senha incorreta")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged", None)
    return redirect("/")


@app.route("/admin")
def admin_dashboard():
    if not session.get("admin_logged"):
        return redirect("/admin/login")
    return render_template("admin_dashboard.html", config=load_config())


# ============================================================
# ADMIN — PEDIDOS
# ============================================================

@app.route("/api/admin/pedidos")
def admin_pedidos_get():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    conn = get_connection()
    pedidos = conn.execute(
        "SELECT * FROM pedidos ORDER BY created_at DESC LIMIT 100"
    ).fetchall()
    conn.close()
    return jsonify([dict(p) for p in pedidos])


@app.route("/api/admin/pedidos/<int:pedido_id>")
def admin_pedido_detalhe(pedido_id):
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    conn = get_connection()
    pedido = conn.execute("SELECT * FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
    itens  = conn.execute(
        "SELECT * FROM pedido_itens WHERE pedido_id = ?", (pedido_id,)
    ).fetchall()
    conn.close()

    if not pedido:
        return jsonify({"erro": "Pedido não encontrado"}), 404

    return jsonify({"pedido": dict(pedido), "itens": [dict(i) for i in itens]})


@app.route("/api/admin/pedidos/<int:pedido_id>/status", methods=["PUT"])
def admin_pedido_status(pedido_id):
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    data = request.json or {}
    novo_status = data.get("status", "").lower()

    if novo_status not in ["pendente", "confirmado", "cancelado"]:
        return jsonify({"erro": "Status inválido"}), 400

    conn = get_connection()
    conn.execute(
        "UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id)
    )
    conn.commit()
    conn.close()
    return jsonify({"sucesso": True})


@app.route("/api/admin/pedidos/<int:pedido_id>/entrega", methods=["PUT"])
def admin_pedido_entrega(pedido_id):
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    data = request.json or {}
    frete_valor  = float(data.get("frete_valor", 0) or 0)
    frete_tipo   = (data.get("frete_tipo") or "").strip()
    observacao   = (data.get("observacao_entrega") or "").strip()
    novo_status  = (data.get("status") or "").strip().lower()

    conn = get_connection()
    pedido = conn.execute(
        "SELECT kit_preco FROM pedidos WHERE id = ?", (pedido_id,)
    ).fetchone()

    if not pedido:
        conn.close()
        return jsonify({"erro": "Pedido não encontrado"}), 404

    kit_preco   = float(pedido["kit_preco"] or 0)
    valor_total = kit_preco + frete_valor

    conn.execute("""
        UPDATE pedidos
        SET frete_valor = ?, frete_tipo = ?, observacao_entrega = ?, valor_total = ?
        WHERE id = ?
    """, (frete_valor, frete_tipo, observacao, valor_total, pedido_id))

    if novo_status in ["pendente", "confirmado", "cancelado"]:
        conn.execute(
            "UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id)
        )

    conn.commit()
    conn.close()
    return jsonify({"sucesso": True, "valor_total": valor_total})


# ============================================================
# ADMIN — PERFUMES
# ============================================================

@app.route("/api/admin/perfumes", methods=["GET"])
def admin_perfumes_get():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    conn = get_connection()
    rows = conn.execute("SELECT * FROM perfumes ORDER BY nome").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/admin/perfumes", methods=["POST"])
def admin_perfumes_post():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    data = request.json or {}
    nome      = data.get("nome", "").strip()
    categoria = data.get("categoria", "masculino").strip()

    if not nome:
        return jsonify({"erro": "Nome obrigatório"}), 400

    conn = get_connection()
    conn.execute(
        "INSERT INTO perfumes (nome, categoria) VALUES (?, ?)", (nome, categoria)
    )
    conn.commit()
    conn.close()
    return jsonify({"sucesso": True})


@app.route("/api/admin/perfumes/<int:pid>", methods=["PUT"])
def admin_perfumes_put(pid):
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    data = request.json or {}
    conn = get_connection()

    if "nome" in data:
        conn.execute("UPDATE perfumes SET nome = ? WHERE id = ?", (data["nome"], pid))
    if "categoria" in data:
        conn.execute("UPDATE perfumes SET categoria = ? WHERE id = ?", (data["categoria"], pid))
    if "ativo" in data:
        conn.execute("UPDATE perfumes SET ativo = ? WHERE id = ?", (int(data["ativo"]), pid))

    conn.commit()
    conn.close()
    return jsonify({"sucesso": True})


@app.route("/api/admin/perfumes/<int:pid>", methods=["DELETE"])
def admin_perfumes_delete(pid):
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    conn = get_connection()
    conn.execute("DELETE FROM perfumes WHERE id = ?", (pid,))
    conn.commit()
    conn.close()
    return jsonify({"sucesso": True})


# ============================================================
# ADMIN — KITS
# ============================================================

@app.route("/api/admin/kits", methods=["GET"])
def admin_kits_get():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401
    return jsonify(load_config()["kits"])


@app.route("/api/admin/kits", methods=["POST"])
def admin_kits_post():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    data = request.json or {}
    cfg  = load_config()
    qtd  = str(data["quantidade"])
    cfg["kits"][qtd] = {"preco": float(data["preco"]), "ativo": True}
    save_config(cfg)
    return jsonify({"sucesso": True})


@app.route("/api/admin/kits/<qtd>", methods=["PUT"])
def admin_kits_put(qtd):
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    cfg = load_config()
    if qtd not in cfg["kits"]:
        return jsonify({"erro": "Kit não encontrado"}), 404

    cfg["kits"][qtd].update(request.json or {})
    save_config(cfg)
    return jsonify({"sucesso": True})


@app.route("/api/admin/kits/<qtd>", methods=["DELETE"])
def admin_kits_delete(qtd):
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    cfg = load_config()
    cfg["kits"].pop(qtd, None)
    save_config(cfg)
    return jsonify({"sucesso": True})


# ============================================================
# ADMIN — CONFIGURAÇÕES
# ============================================================

@app.route("/api/admin/config", methods=["GET"])
def admin_config_get():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401
    cfg = load_config()
    return jsonify({"whatsapp": cfg.get("whatsapp"), "admin_password": cfg.get("admin_password")})


@app.route("/api/admin/config", methods=["PUT"])
def admin_config_put():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    data = request.json or {}
    cfg  = load_config()

    if "whatsapp" in data:
        cfg["whatsapp"] = data["whatsapp"]
    if "admin_password" in data and data["admin_password"]:
        cfg["admin_password"] = data["admin_password"]

    save_config(cfg)
    return jsonify({"sucesso": True})


# ============================================================
# ADMIN — RELATÓRIOS
# ============================================================

@app.route("/api/admin/relatorios/resumo")
def admin_relatorio_resumo():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    agora = datetime.utcnow() - timedelta(hours=3)
    hoje  = agora.date().isoformat()
    mes   = agora.strftime("%Y-%m")

    conn = get_connection()
    todos  = conn.execute("SELECT valor_total, created_at FROM pedidos WHERE status != 'cancelado'").fetchall()
    conn.close()

    total_geral = sum(float(p["valor_total"] or 0) for p in todos)
    total_mes   = sum(float(p["valor_total"] or 0) for p in todos if (p["created_at"] or "").startswith(mes))
    total_hoje  = sum(float(p["valor_total"] or 0) for p in todos if (p["created_at"] or "").startswith(hoje))

    return jsonify({
        "valor_total":   total_geral,
        "total_pedidos": len(todos),
        "valor_mes":     total_mes,
        "pedidos_mes":   sum(1 for p in todos if (p["created_at"] or "").startswith(mes)),
        "valor_hoje":    total_hoje,
        "pedidos_hoje":  sum(1 for p in todos if (p["created_at"] or "").startswith(hoje))
    })


@app.route("/api/admin/relatorios/vendas-por-periodo")
def admin_relatorio_periodo():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    agora  = datetime.utcnow() - timedelta(hours=3)
    inicio = (agora - timedelta(days=30)).date().isoformat()

    conn    = get_connection()
    pedidos = conn.execute(
        "SELECT valor_total, created_at FROM pedidos WHERE status != 'cancelado'"
    ).fetchall()
    conn.close()

    dias = {}
    for p in pedidos:
        data_str = (p["created_at"] or "")[:10]
        if data_str >= inicio:
            dias[data_str] = dias.get(data_str, 0) + float(p["valor_total"] or 0)

    return jsonify([{"data": d, "valor": v} for d, v in sorted(dias.items())])


@app.route("/api/admin/relatorios/perfumes-mais-vendidos")
def admin_relatorio_perfumes():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    conn  = get_connection()
    itens = conn.execute("SELECT perfume_nome, quantidade FROM pedido_itens").fetchall()
    conn.close()

    ranking = {}
    for i in itens:
        nome = i["perfume_nome"]
        ranking[nome] = ranking.get(nome, 0) + int(i["quantidade"] or 1)

    return jsonify([
        {"perfume": k, "quantidade": v}
        for k, v in sorted(ranking.items(), key=lambda x: x[1], reverse=True)
    ])


@app.route("/api/admin/relatorios/kits-mais-vendidos")
def admin_relatorio_kits():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    conn    = get_connection()
    pedidos = conn.execute(
        "SELECT kit_quantidade FROM pedidos WHERE status = 'confirmado'"
    ).fetchall()
    conn.close()

    ranking = {}
    for p in pedidos:
        k = int(p["kit_quantidade"])
        ranking[k] = ranking.get(k, 0) + 1

    return jsonify([
        {"kit_quantidade": k, "quantidade_vendida": v}
        for k, v in sorted(ranking.items(), key=lambda x: x[1], reverse=True)
    ])


@app.route("/api/admin/relatorios/pedidos-recentes")
def admin_relatorio_pedidos():
    if not session.get("admin_logged"):
        return jsonify({"erro": "Não autorizado"}), 401

    conn    = get_connection()
    pedidos = conn.execute(
        "SELECT * FROM pedidos ORDER BY created_at DESC LIMIT 50"
    ).fetchall()
    conn.close()
    return jsonify([dict(p) for p in pedidos])


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    import os
    init_db()
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_ENV", "production") != "production"
    app.run(host="0.0.0.0", port=port, debug=debug)
