"""
database.py
Responsável por criar e gerenciar a conexão com o banco de dados SQLite
do Planejador de Sonhos Financeiros.

Tabelas:
- categorias: tipos de sonho (Casa, Viagem, Carro, Eletrônicos, etc.)
- objetivos: os "sonhos" cadastrados pelo usuário
- aportes: os depósitos/guardadas de dinheiro feitas para cada objetivo
"""

import sqlite3
import os

DB_NAME = os.path.join(os.path.dirname(__file__), "sonhos.db")


def get_connection():
    """Retorna uma conexão com o banco, com suporte a nomes de coluna (Row)."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Cria as tabelas (caso não existam) e popula categorias padrão."""
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS categorias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE,
            icone TEXT NOT NULL DEFAULT '💰',
            cor TEXT NOT NULL DEFAULT '#6C63FF'
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS objetivos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            valor_total REAL NOT NULL,
            prazo_meses INTEGER NOT NULL,
            categoria_id INTEGER,
            data_criacao TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'em_andamento',
            FOREIGN KEY (categoria_id) REFERENCES categorias (id) ON DELETE SET NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS aportes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            objetivo_id INTEGER NOT NULL,
            valor REAL NOT NULL,
            data TEXT NOT NULL,
            observacao TEXT,
            FOREIGN KEY (objetivo_id) REFERENCES objetivos (id) ON DELETE CASCADE
        )
    """)

    # Categorias padrão (seed) - só insere se a tabela estiver vazia
    cur.execute("SELECT COUNT(*) as total FROM categorias")
    if cur.fetchone()["total"] == 0:
        categorias_padrao = [
            ("Casa", "🏠", "#4CAF50"),
            ("Viagem", "✈️", "#2196F3"),
            ("Carro", "🚗", "#FF9800"),
            ("Eletrônicos", "📱", "#9C27B0"),
            ("Educação", "🎓", "#00BCD4"),
            ("Outros", "⭐", "#607D8B"),
        ]
        cur.executemany(
            "INSERT INTO categorias (nome, icone, cor) VALUES (?, ?, ?)",
            categorias_padrao,
        )

    conn.commit()
    conn.close()
