from django.urls import path
from . import views

urlpatterns = [
    # Catálogo e gestão de serviços do prestador
    path('', views.catalogo, name='catalogo'),
    path('meus/', views.meus_servicos, name='meus_servicos'),
    path('novo/', views.novo_servico, name='novo_servico'),

    # Disponibilidades do prestador
    path('disponibilidade/nova/', views.nova_disponibilidade, name='nova_disponibilidade'),
    path('disponibilidades/', views.minhas_disponibilidades, name='minhas_disponibilidades'),

    # Confirmação Bilateral e Avaliação Mútua (Requisito 1)
    # IMPORTANTE: devem ficar ANTES de '<str:acao>/'
    path(
        'agendamento/<int:agendamento_id>/confirmar-status/',
        views.confirmar_status_agendamento,
        name='confirmar_status_agendamento'
    ),
    path(
        'agendamento/<int:agendamento_id>/avaliar/',
        views.avaliar_agendamento,
        name='avaliar_agendamento'
    ),

    # Agendamento direto pelo catálogo
    path('agendar/<int:servico_id>/', views.solicitar_agendamento, name='solicitar_agendamento'),
    path('agendamento/<int:agendamento_id>/<str:acao>/', views.atualizar_agendamento, name='atualizar_agendamento'),

    # Mural de Demandas (Requisito 2)
    path('demandas/nova/', views.criar_demanda, name='criar_demanda'),
    path('mural/', views.mural_demandas, name='mural_demandas'),
    path('mural/candidatar/<int:demanda_id>/', views.candidatar_demanda, name='candidatar_demanda'),
    path('mural/aceitar/<int:candidatura_id>/', views.aceitar_candidatura, name='aceitar_candidatura'),

    # Quadro Kanban Interativo
    path('kanban/', views.kanban_servicos, name='kanban_servicos'),
    path('kanban/mover/', views.kanban_mover_card, name='kanban_mover_card'),
]
