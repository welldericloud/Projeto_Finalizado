from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from .forms import CadastroUsuarioForm
from servicos.models import (
    Agendamento,
    CategoriaServico,
    DemandaServico,
    CandidaturaDemanda,
)


def inicio(request):
    """
    Página inicial pública do Conecta Serviços.
    Exibe as categorias cadastradas e as últimas demandas abertas no Mural
    para demonstrar o dinamismo da plataforma logo na entrada.
    """
    categorias = CategoriaServico.objects.all()
    demandas_recentes = (
        DemandaServico.objects
        .filter(publicar_no_mural=True, status=DemandaServico.StatusDemanda.ABERTA)
        .select_related('categoria', 'cliente')[:3]
    )
    return render(
        request,
        'usuarios/inicio.html',
        {
            'categorias': categorias,
            'demandas_recentes': demandas_recentes,
        }
    )


def cadastro(request):
    """
    Tela de cadastro de novos usuários (Cliente ou Prestador).
    """
    if request.method == 'POST':
        form = CadastroUsuarioForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                'Conta criada com sucesso! Agora faça login para acessar o sistema.'
            )
            return redirect('login')
    else:
        form = CadastroUsuarioForm()

    return render(request, 'usuarios/cadastro.html', {'form': form})


@login_required
def painel(request):
    """
    Dashboard central do usuário logado.
    Adapta as informações conforme o tipo de conta ('cliente' ou 'prestador'):
    - Exibe a reputação do próprio usuário (média das últimas 100 avaliações);
    - Lista agendamentos (do catálogo e do mural) com botões de confirmação
      bilateral ('Concluído' ou 'Cancelado') e botão 'Avaliar' após conclusão;
    - Para Clientes: exibe suas demandas criadas e propostas de prestadores;
    - Para Prestadores: exibe solicitações recebidas e candidaturas enviadas.
    """
    if request.user.is_staff and not request.user.tipo_usuario:
        return redirect('admin:index')

    usuario = request.user
    minha_media, total_avaliacoes = usuario.obter_resumo_avaliacoes(limite=100)

    agendamentos = []
    minhas_demandas = []
    minhas_candidaturas = []

    if usuario.tipo_usuario == 'cliente':
        # Busca todos os agendamentos em que o usuário é o cliente
        agendamentos = list(
            Agendamento.objects
            .filter(cliente=usuario)
            .select_related('servico', 'servico__prestador', 'prestador', 'demanda_origem')
            .order_by('-data', '-horario_inicio', '-id')
        )

        # Busca demandas criadas pelo cliente (tanto as do Mural quanto as privadas)
        minhas_demandas = (
            DemandaServico.objects
            .filter(cliente=usuario)
            .select_related('categoria', 'prestador_selecionado')
            .prefetch_related('candidaturas__prestador')
            .order_by('-criado_em')
        )

    elif usuario.tipo_usuario == 'prestador':
        # Busca agendamentos vinculados a serviços do prestador OU assumidos via Mural
        agendamentos = list(
            Agendamento.objects
            .filter(Q(servico__prestador=usuario) | Q(prestador=usuario))
            .select_related('cliente', 'servico', 'demanda_origem')
            .order_by('-data', '-horario_inicio', '-id')
        )

        # Busca candidaturas que o prestador enviou no Mural de Demandas
        minhas_candidaturas = (
            CandidaturaDemanda.objects
            .filter(prestador=usuario)
            .select_related('demanda', 'demanda__categoria', 'demanda__cliente')
            .order_by('-criado_em')
        )

    # Anota em cada agendamento se o usuário logado já registrou sua avaliação
    for ag in agendamentos:
        ag.ja_avaliei = ag.usuario_ja_avaliou(usuario)
        ag.outra_parte = ag.obter_outra_parte(usuario)

    # Estatísticas rápidas para os cards de resumo no topo do Painel
    resumo_kpi = {
        'total_agendamentos': len(agendamentos),
        'em_andamento': sum(
            1 for a in agendamentos
            if a.status in ('pendente', 'confirmado', 'aguardando_confirmacao')
        ),
        'concluidos': sum(1 for a in agendamentos if a.status == 'concluido'),
        'pendentes_avaliacao': sum(
            1 for a in agendamentos if a.pode_avaliar and not a.ja_avaliei
        ),
    }

    contexto = {
        'agendamentos': agendamentos,
        'minhas_demandas': minhas_demandas,
        'minhas_candidaturas': minhas_candidaturas,
        'minha_media': minha_media,
        'total_avaliacoes': total_avaliacoes,
        'resumo_kpi': resumo_kpi,
    }
    return render(request, 'usuarios/painel.html', contexto)
