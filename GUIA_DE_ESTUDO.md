# Guia de Estudo — Conecta Serviços (PI)

Este documento resume as funcionalidades implementadas no sistema para estudo da equipe:

## 1. Avaliação Mútua e Média das Últimas 100 Avaliações (`servicos/models.py` e `usuarios/models.py`)
- **Confirmação Bilateral (`Agendamento.registrar_confirmacao`)**:
  - Tanto o **cliente** (`confirmacao_cliente`) quanto o **prestador** (`confirmacao_prestador`) informam se o atendimento foi **Concluído** ou **Cancelado**.
  - Somente quando **ambos** marcam como `concluido`, o status do agendamento muda para `concluido` e `Agendamento.pode_avaliar` passa a retornar `True`.
- **Avaliação Bidirecional (`Avaliacao`)**:
  - Cliente avalia o Prestador (`papel_avaliado='prestador'`) e Prestador avalia o Cliente (`papel_avaliado='cliente'`).
  - A restrição `UniqueConstraint(fields=['agendamento', 'avaliador'])` garante que cada participante avalie aquele serviço apenas uma vez.
- **Média das Últimas 100 Avaliações (`Usuario.obter_resumo_avaliacoes`)**:
  - Filtra `avaliacoes_recebidas.order_by('-criado_em', '-id')[:100]` (equivalente a `LIMIT 100` no SQLite) e calcula a média aritmética arredondada em 1 casa decimal.

## 2. Mural de Demandas (`DemandaServico` e `CandidaturaDemanda`)
- Na tela **Solicitar Serviço** (`/servicos/demandas/nova/`), o cliente seleciona a categoria, descreve o serviço, informa cidade, bairro, endereço, data, turno e telefone, e marca a opção **"Publicar esta demanda no Mural"**.
- No **Mural de Demandas** (`/servicos/mural/`), os prestadores filtram as demandas abertas, visualizam a nota média do cliente e enviam propostas (`CandidaturaDemanda`).
- Quando o cliente escolhe um prestador no **Meu Painel** (`/painel/`), o sistema fecha a demanda no mural e cria automaticamente um `Agendamento` confirmado.

## 3. Quadro Kanban Interativo (`/servicos/kanban/`)
- Organiza o fluxo em 5 colunas: **1. Abertos/Pendentes**, **2. Confirmados**, **3. Confirmação Bilateral**, **4. Concluídos/Avaliar** e **5. Cancelados/Recusados**.
- Possui filtro instantâneo em JavaScript e movimentação por **Drag & Drop (HTML5)** integrada à view `kanban_mover_card` via `fetch()` com token CSRF.
