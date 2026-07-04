# 💰 Planejador de Sonhos Financeiros — Back-end (API)

## 📌 Descrição do projeto

API REST desenvolvida em **Python + Flask** para o MVP *Planejador de Sonhos Financeiros*.

O usuário cadastra seus objetivos financeiros (**sonhos**) — como casa, viagem, carro ou TV —
informando o valor total e o prazo desejado. A API calcula automaticamente:

- 💵 quanto é necessário guardar por mês para atingir a meta no prazo;
- 📈 o progresso atual do sonho (percentual guardado);
- 🗓️ uma **projeção de data de conclusão**, baseada no ritmo real de aportes feitos pelo usuário;
- 🚨 **alertas de metas atrasadas**, quando o ritmo atual não é suficiente para cumprir o prazo.

O banco de dados é composto por três tabelas relacionadas: `categorias`, `objetivos` e `aportes`.

---

## 🛠️ Tecnologias utilizadas

- Python 3.10+
- Flask
- Flask-CORS
- SQLite3
- Flasgger (documentação Swagger / OpenAPI)

---

## 📂 Estrutura do projeto

```
planejador-sonhos-backend/
├── app.py            # Rotas da API e regras de cálculo de progresso
├── database.py        # Criação e conexão com o banco SQLite
├── requirements.txt   # Dependências do projeto
└── README.md
```

---

## 🚀 Instruções de instalação e execução

### 1. Pré-requisitos
- Ter o [Python 3.10+](https://www.python.org/downloads/) instalado.
- Ter o `pip` disponível no terminal.

### 2. Clonar o repositório

```bash
git clone https://github.com/SEU_USUARIO/planejador-sonhos-backend.git
cd planejador-sonhos-backend
```

### 3. Criar e ativar um ambiente virtual (recomendado)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

### 4. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 5. Executar a API

```bash
python app.py
```

O servidor iniciará em: **http://127.0.0.1:5000**

O banco de dados SQLite (`sonhos.db`) é criado automaticamente na primeira execução, já com
categorias padrão (Casa, Viagem, Carro, Eletrônicos, Educação, Outros).

### 6. Acessar a documentação Swagger

Com o servidor rodando, acesse:

👉 **http://127.0.0.1:5000/apidocs/**

Lá é possível visualizar e testar todas as rotas diretamente pelo navegador.

---

## 🔗 Rotas disponíveis

| Método | Rota                              | Descrição                                              |
|--------|------------------------------------|---------------------------------------------------------|
| GET    | `/categorias`                     | Lista todas as categorias de sonhos                     |
| POST   | `/categorias`                     | Cadastra uma nova categoria                              |
| POST   | `/objetivos`                      | Cadastra um novo objetivo (sonho)                        |
| GET    | `/objetivos`                      | Lista todos os objetivos, com progresso calculado        |
| GET    | `/objetivos/<id>`                 | Busca um objetivo específico com histórico de aportes    |
| PUT    | `/objetivos/<id>`                 | Atualiza um objetivo                                     |
| DELETE | `/objetivos/<id>`                 | Remove um objetivo e seus aportes                        |
| GET    | `/objetivos/<id>/progresso`       | Retorna apenas o cálculo de progresso/projeção/alerta    |
| POST   | `/aportes`                        | Registra um novo aporte (depósito) para um objetivo      |
| GET    | `/aportes/<objetivo_id>`          | Lista os aportes de um objetivo                          |
| DELETE | `/aportes/<id>`                   | Remove um aporte                                          |
| GET    | `/dashboard`                      | Retorna um resumo geral (totais e alertas)                |

---

## 🧮 Lógica de cálculo (regra de negócio)

Para cada objetivo, a API calcula:

- **valor_mensal_necessario** = (valor restante) ÷ (meses restantes até o prazo);
- **ritmo_medio_mensal** = total guardado ÷ tempo decorrido desde a criação do sonho;
- **projecao_conclusao** = data estimada de conclusão, projetando o ritmo médio atual para o futuro;
- **status_alerta**: `em_dia`, `atrasado` ou `concluido`, comparando a projeção com o prazo combinado.

---

## ✅ Constraints REST exploradas

- **Cliente-servidor**: a API não conhece nem depende do front-end; qualquer cliente HTTP pode consumi-la.
- **Interface uniforme**: rotas padronizadas por recurso (`/objetivos`, `/aportes`, `/categorias`), usando os verbos HTTP corretos (GET, POST, PUT, DELETE).
- **Sistema em camadas**: separação entre a camada de rotas (`app.py`) e a camada de acesso a dados (`database.py`).
- **Ausência de estado (stateless)**: cada requisição contém todas as informações necessárias; a API não mantém sessão do usuário entre chamadas.
