from django.contrib import admin
from .models import (
    CategoriaServico,
    Servico,
    Disponibilidade,
    DemandaServico,
    CandidaturaDemanda,
    Agendamento,
    Avaliacao,
)

admin.site.register(CategoriaServico)
admin.site.register(Servico)
admin.site.register(Disponibilidade)
admin.site.register(DemandaServico)
admin.site.register(CandidaturaDemanda)
admin.site.register(Agendamento)
admin.site.register(Avaliacao)
