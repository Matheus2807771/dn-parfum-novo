"""
=============================================================
  SCRIPT — Adicionar Perfumes ao Banco de Dados
  Projeto: dn-parfum-novo
  Banco:   loja.db (SQLite)
=============================================================

Modos de uso:
  1. Interativo  → python3.11 adicionar_perfumes.py
  2. CSV         → python3.11 adicionar_perfumes.py --csv perfumes.csv
  3. Listar      → python3.11 adicionar_perfumes.py --listar
  4. Desativar   → python3.11 adicionar_perfumes.py --desativar <id>
  5. Reativar    → python3.11 adicionar_perfumes.py --reativar <id>

Formato do CSV (sem cabeçalho):
  nome,categoria
  Ex: Novo Perfume 15ml - Insp. por XYZ,masculino
=============================================================
"""

import sqlite3
import os
import sys
import csv

# Caminho do banco de dados
DB_PATH = os.path.join(os.path.dirname(__file__), "loja.db")

CATEGORIAS_VALIDAS = ["masculino", "feminino", "unissex", "infantil"]

# ============================================================
# CONEXÃO
# ============================================================

def get_conn():
    if not os.path.exists(DB_PATH):
        print(f"[ERRO] Banco de dados não encontrado em: {DB_PATH}")
        print("       Execute primeiro: python3.11 database.py")
        sys.exit(1)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ============================================================
# FUNÇÕES PRINCIPAIS
# ============================================================

def listar_perfumes(conn, apenas_ativos=False):
    """Lista todos os perfumes do banco."""
    filtro = "WHERE ativo = 1" if apenas_ativos else ""
    rows = conn.execute(
        f"SELECT id, nome, categoria, ativo FROM perfumes {filtro} ORDER BY categoria, nome"
    ).fetchall()

    if not rows:
        print("\n[INFO] Nenhum perfume encontrado.")
        return

    print(f"\n{'ID':<5} {'CATEGORIA':<12} {'ATIVO':<7} NOME")
    print("-" * 80)
    for r in rows:
        ativo = "✅ sim" if r["ativo"] else "❌ não"
        print(f"{r['id']:<5} {r['categoria']:<12} {ativo:<7} {r['nome']}")
    print(f"\nTotal: {len(rows)} perfume(s)")


def perfume_existe(conn, nome, categoria):
    """Verifica se o perfume já existe no banco (mesmo nome e categoria)."""
    row = conn.execute(
        "SELECT id FROM perfumes WHERE LOWER(nome) = LOWER(?) AND LOWER(categoria) = LOWER(?)",
        (nome.strip(), categoria.strip())
    ).fetchone()
    return row is not None


def adicionar_um(conn, nome, categoria):
    """Adiciona um único perfume ao banco."""
    nome      = nome.strip()
    categoria = categoria.strip().lower()

    if not nome:
        print("[ERRO] O nome não pode estar vazio.")
        return False

    if categoria not in CATEGORIAS_VALIDAS:
        print(f"[ERRO] Categoria inválida: '{categoria}'. Use: {', '.join(CATEGORIAS_VALIDAS)}")
        return False

    if perfume_existe(conn, nome, categoria):
        print(f"[AVISO] Perfume já existe: '{nome}' ({categoria}) — ignorado.")
        return False

    conn.execute(
        "INSERT INTO perfumes (nome, categoria, ativo) VALUES (?, ?, 1)",
        (nome, categoria)
    )
    conn.commit()
    print(f"[OK] Adicionado: '{nome}' ({categoria})")
    return True


def adicionar_via_csv(caminho_csv):
    """Lê um arquivo CSV e insere os perfumes em lote."""
    if not os.path.exists(caminho_csv):
        print(f"[ERRO] Arquivo não encontrado: {caminho_csv}")
        sys.exit(1)

    conn = get_conn()
    adicionados = 0
    ignorados   = 0
    erros       = 0

    with open(caminho_csv, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        for i, linha in enumerate(reader, start=1):
            # Ignora linhas vazias ou cabeçalho
            if not linha or linha[0].strip().lower() in ("nome", ""):
                continue
            if len(linha) < 2:
                print(f"[AVISO] Linha {i} ignorada (formato inválido): {linha}")
                ignorados += 1
                continue

            nome      = linha[0].strip()
            categoria = linha[1].strip().lower()

            ok = adicionar_um(conn, nome, categoria)
            if ok:
                adicionados += 1
            else:
                ignorados += 1

    conn.close()
    print(f"\n{'='*50}")
    print(f"Importação concluída:")
    print(f"  ✅ Adicionados : {adicionados}")
    print(f"  ⚠️  Ignorados   : {ignorados}")
    print(f"{'='*50}")


def desativar_perfume(conn, pid):
    """Desativa um perfume pelo ID."""
    row = conn.execute("SELECT nome FROM perfumes WHERE id = ?", (pid,)).fetchone()
    if not row:
        print(f"[ERRO] Perfume ID {pid} não encontrado.")
        return
    conn.execute("UPDATE perfumes SET ativo = 0 WHERE id = ?", (pid,))
    conn.commit()
    print(f"[OK] Perfume '{row['nome']}' desativado.")


def reativar_perfume(conn, pid):
    """Reativa um perfume pelo ID."""
    row = conn.execute("SELECT nome FROM perfumes WHERE id = ?", (pid,)).fetchone()
    if not row:
        print(f"[ERRO] Perfume ID {pid} não encontrado.")
        return
    conn.execute("UPDATE perfumes SET ativo = 1 WHERE id = ?", (pid,))
    conn.commit()
    print(f"[OK] Perfume '{row['nome']}' reativado.")


# ============================================================
# MODO INTERATIVO
# ============================================================

def menu_interativo():
    """Menu interativo no terminal para adicionar perfumes."""
    conn = get_conn()

    print("\n" + "=" * 55)
    print("  GERENCIADOR DE PERFUMES — Amakha Paris")
    print("=" * 55)

    while True:
        print("\nO que deseja fazer?")
        print("  [1] Adicionar perfume manualmente")
        print("  [2] Listar todos os perfumes")
        print("  [3] Listar apenas perfumes ativos")
        print("  [4] Desativar perfume (por ID)")
        print("  [5] Reativar perfume (por ID)")
        print("  [0] Sair")

        opcao = input("\nOpção: ").strip()

        if opcao == "1":
            print("\n--- ADICIONAR PERFUME ---")
            nome = input("Nome do perfume: ").strip()
            print(f"Categorias disponíveis: {', '.join(CATEGORIAS_VALIDAS)}")
            categoria = input("Categoria: ").strip()
            adicionar_um(conn, nome, categoria)

        elif opcao == "2":
            listar_perfumes(conn, apenas_ativos=False)

        elif opcao == "3":
            listar_perfumes(conn, apenas_ativos=True)

        elif opcao == "4":
            listar_perfumes(conn)
            try:
                pid = int(input("\nDigite o ID do perfume para desativar: ").strip())
                desativar_perfume(conn, pid)
            except ValueError:
                print("[ERRO] ID inválido.")

        elif opcao == "5":
            listar_perfumes(conn)
            try:
                pid = int(input("\nDigite o ID do perfume para reativar: ").strip())
                reativar_perfume(conn, pid)
            except ValueError:
                print("[ERRO] ID inválido.")

        elif opcao == "0":
            print("\nSaindo... Até mais!")
            conn.close()
            break

        else:
            print("[AVISO] Opção inválida. Tente novamente.")


# ============================================================
# PONTO DE ENTRADA
# ============================================================

if __name__ == "__main__":
    args = sys.argv[1:]

    if not args:
        # Modo interativo
        menu_interativo()

    elif args[0] == "--listar":
        conn = get_conn()
        listar_perfumes(conn)
        conn.close()

    elif args[0] == "--csv" and len(args) >= 2:
        adicionar_via_csv(args[1])

    elif args[0] == "--desativar" and len(args) >= 2:
        conn = get_conn()
        desativar_perfume(conn, int(args[1]))
        conn.close()

    elif args[0] == "--reativar" and len(args) >= 2:
        conn = get_conn()
        reativar_perfume(conn, int(args[1]))
        conn.close()

    else:
        print(__doc__)
