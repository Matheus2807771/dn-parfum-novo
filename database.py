import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "loja.db")


# ============================================================
# LISTA COMPLETA DE PERFUMES AMAKHA PARIS 15ml
# ============================================================

PERFUMES = [
    # MASCULINOS
    {"nome": "AMK 15ml - Insp. por Sauvage",             "categoria": "masculino"},
    {"nome": "Imortal 15ml - Insp. por Invictus",         "categoria": "masculino"},
    {"nome": "521 Vip Black 15ml - Insp. por 212 Vip Black","categoria": "masculino"},
    {"nome": "Fortune 15ml - Insp. por 1 Million",        "categoria": "masculino"},
    {"nome": "Bratt 15ml - Insp. por Bleu de Chanel",     "categoria": "masculino"},
    {"nome": "Animals 15ml - Insp. por Animale for Men",  "categoria": "masculino"},
    {"nome": "521 Men 15ml - Insp. por 212 Men",          "categoria": "masculino"},
    {"nome": "Asadiyy 15ml - Insp. por Asad",             "categoria": "masculino"},
    {"nome": "Radical Sports 15ml - Insp. por Boss",      "categoria": "masculino"},
    {"nome": "Fire Men 15ml - Insp. por Fahrenheit",      "categoria": "masculino"},
    {"nome": "Man 15ml - Insp. por Armani",               "categoria": "masculino"},
    {"nome": "Satisfaction 15ml - Insp. por Euphoria Men","categoria": "masculino"},
    {"nome": "521 Sexy Man 15ml - Insp. por 212 Sexy Men","categoria": "masculino"},
    {"nome": "521 Young Him 15ml - Insp. por 212 Men NYC","categoria": "masculino"},
    {"nome": "Rock 15ml - Insp. por Rock'n'Rose",         "categoria": "masculino"},
    {"nome": "Sir Bourbon 15ml - Insp. por Bourbon",      "categoria": "masculino"},
    {"nome": "Blue 15ml - Insp. por Cool Water",          "categoria": "masculino"},
    {"nome": "Al-Sabah 15ml - Insp. por Al Haramain",     "categoria": "masculino"},
    {"nome": "Mortal 15ml - Insp. por The One",           "categoria": "masculino"},
    {"nome": "Luck 15ml - Insp. por Lucky You Men",       "categoria": "masculino"},

    # FEMININOS
    {"nome": "521 Vip Rosé 15ml - Insp. por 212 Vip Rosé","categoria": "feminino"},
    {"nome": "521 Fem 15ml - Insp. por 212 Woman",        "categoria": "feminino"},
    {"nome": "521 Sexy Fem 15ml - Insp. por 212 Sexy",    "categoria": "feminino"},
    {"nome": "Clássica 15ml - Insp. por Amarige",         "categoria": "feminino"},
    {"nome": "Queen 15ml - Insp. por Rouge Royal",        "categoria": "feminino"},
    {"nome": "Chic Woman 15ml - Insp. por Coco Mademoiselle","categoria": "feminino"},
    {"nome": "Clô 15ml - Insp. por Chloe",                "categoria": "feminino"},
    {"nome": "Emocoes 15ml - Insp. por Pleasures",        "categoria": "feminino"},
    {"nome": "L'Eternite 15ml - Insp. por L'Interdit",    "categoria": "feminino"},
    {"nome": "Joy 15ml - Insp. por Joy by Dior",          "categoria": "feminino"},
    {"nome": "Athena 15ml - Insp. por Miss Dior",         "categoria": "feminino"},
    {"nome": "Paixao 15ml - Insp. por La Vie Est Belle",  "categoria": "feminino"},
    {"nome": "Love 15ml - Insp. por Flowerbomb",          "categoria": "feminino"},
    {"nome": "521 Young Her 15ml - Insp. por 212 Her NYC","categoria": "feminino"},
    {"nome": "Diva 15ml - Insp. por Black Opium",         "categoria": "feminino"},
    {"nome": "Muse 15ml - Insp. por Idole",               "categoria": "feminino"},
    {"nome": "Glam 15ml - Insp. por Glamourous",          "categoria": "feminino"},
    {"nome": "Rose Gold 15ml - Insp. por Good Girl",      "categoria": "feminino"},
    {"nome": "Seduction 15ml - Insp. por Hypnotic Poison","categoria": "feminino"},
    {"nome": "Dolce 15ml - Insp. por Dolce & Gabbana",    "categoria": "feminino"},

    # UNISSEX
    {"nome": "Gold 15ml - Insp. por Oud Wood",            "categoria": "unissex"},
    {"nome": "Intense 15ml - Insp. por Tobacco Vanille",  "categoria": "unissex"},
    {"nome": "Oud Rose 15ml - Insp. por Oud Rose",        "categoria": "unissex"},
    {"nome": "Zen 15ml - Insp. por Acqua di Gio",         "categoria": "unissex"},
    {"nome": "Mystic 15ml - Insp. por Baccarat Rouge 540","categoria": "unissex"},

    # INFANTIL
    {"nome": "Baby Fresh 15ml - Infantil",                "categoria": "infantil"},
    {"nome": "Kids Fun 15ml - Infantil",                  "categoria": "infantil"},
]


def get_connection():
    """Retorna uma conexão com o banco SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Cria as tabelas e popula os perfumes se o banco ainda não existir."""
    conn = get_connection()
    cur = conn.cursor()

    # Tabela de perfumes
    cur.execute("""
        CREATE TABLE IF NOT EXISTS perfumes (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            nome      TEXT NOT NULL,
            categoria TEXT NOT NULL,
            ativo     INTEGER DEFAULT 1
        )
    """)

    # Tabela de pedidos
    cur.execute("""
        CREATE TABLE IF NOT EXISTS pedidos (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            kit_quantidade      INTEGER NOT NULL,
            kit_preco           REAL NOT NULL,
            cliente_nome        TEXT,
            cliente_telefone    TEXT,
            cliente_cep         TEXT,
            cliente_rua         TEXT,
            cliente_numero      TEXT,
            cliente_bairro      TEXT,
            cliente_cidade      TEXT,
            cliente_uf          TEXT,
            cliente_complemento TEXT,
            frete_valor         REAL DEFAULT 0,
            frete_tipo          TEXT,
            observacao_entrega  TEXT,
            valor_total         REAL,
            status              TEXT DEFAULT 'pendente',
            created_at          TEXT DEFAULT (datetime('now', '-3 hours'))
        )
    """)

    # Tabela de itens do pedido
    cur.execute("""
        CREATE TABLE IF NOT EXISTS pedido_itens (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id         INTEGER NOT NULL,
            perfume_nome      TEXT NOT NULL,
            perfume_categoria TEXT,
            quantidade        INTEGER DEFAULT 1,
            FOREIGN KEY (pedido_id) REFERENCES pedidos(id)
        )
    """)

    # Popula perfumes apenas se a tabela estiver vazia
    count = cur.execute("SELECT COUNT(*) FROM perfumes").fetchone()[0]
    if count == 0:
        cur.executemany(
            "INSERT INTO perfumes (nome, categoria) VALUES (:nome, :categoria)",
            PERFUMES
        )
        print(f"[DB] {len(PERFUMES)} perfumes inseridos.")

    conn.commit()
    conn.close()
    print("[DB] Banco de dados inicializado com sucesso.")


if __name__ == "__main__":
    init_db()
