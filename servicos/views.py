import json
from datetime import datetime, timedelta
from django.http import JsonResponse, HttpResponse

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse

from .models import (
    Servico,
    Agendamento,
    Disponibilidade,
    CategoriaServico,
    DemandaServico,
    CandidaturaDemanda,
    Avaliacao,
)
from .forms import (
    ServicoForm,
    AgendamentoForm,
    DisponibilidadeForm,
    DemandaServicoForm,
    CandidaturaDemandaForm,
    AvaliacaoForm,
)
from usuarios.models import Usuario


# ==============================================================================
# 1. GESTÃO DE SERVIÇOS DO PRESTADOR (CATÁLOGO)
# ==============================================================================
@login_required
def meus_servicos(request):
    """Lista todos os serviços cadastrados pelo prestador logado."""
    if request.user.tipo_usuario != 'prestador':
        raise PermissionDenied

    servicos = Servico.objects.filter(prestador=request.user).select_related('categoria')
    return render(request, 'servicos/meus_servicos.html', {'servicos': servicos})


@login_required
def novo_servico(request):
    """Permite ao prestador cadastrar um novo serviço no catálogo."""
    if request.user.tipo_usuario != 'prestador':
        raise PermissionDenied

    if request.method == 'POST':
        form = ServicoForm(request.POST)
        if form.is_valid():
            servico = form.save(commit=False)
            servico.prestador = request.user
            servico.save()
            messages.success(request, 'Serviço cadastrado com sucesso no catálogo!')
            return redirect('meus_servicos')
    else:
        form = ServicoForm()

    return render(request, 'servicos/novo_servico.html', {'form': form})


def catalogo(request):
    """
    Catálogo público de serviços oferecidos pelos prestadores, com filtros
    por nome, categoria e prestador, exibindo a nota média (últimas 100 avaliações).
    """
    servicos = Servico.objects.filter(ativo=True).select_related('categoria', 'prestador')

    nome = request.GET.get('nome', '').strip()
    categoria_id = request.GET.get('categoria', '')
    prestador_id = request.GET.get('prestador', '')

    if nome:
        servicos = servicos.filter(Q(nome__icontains=nome) | Q(descricao__icontains=nome))
    if categoria_id:
        servicos = servicos.filter(categoria_id=categoria_id)
    if prestador_id:
        servicos = servicos.filter(prestador_id=prestador_id)

    categorias = CategoriaServico.objects.all()
    prestadores = Usuario.objects.filter(tipo_usuario='prestador')

    return render(
        request,
        'servicos/catalogo.html',
        {
            'servicos': servicos,
            'categorias': categorias,
            'prestadores': prestadores,
            'filtro_nome': nome,
            'filtro_categoria': categoria_id,
            'filtro_prestador': prestador_id,
        }
    )


# ==============================================================================
# 2. SOLICITAÇÃO DE AGENDAMENTO DIRETO PELO CATÁLOGO
# ==============================================================================
@login_required
def solicitar_agendamento(request, servico_id):
    """Cria um agendamento direto a partir de um serviço do catálogo."""
    if request.user.tipo_usuario != 'cliente':
        raise PermissionDenied

    servico = get_object_or_404(Servico, id=servico_id, ativo=True)

    if request.method == 'POST':
        form = AgendamentoForm(request.POST)
        if form.is_valid():
            agendamento = form.save(commit=False)
            agendamento.cliente = request.user
            agendamento.servico = servico
            agendamento.prestador = servico.prestador

            inicio = datetime.combine(agendamento.data, agendamento.horario_inicio)
            fim = inicio + timedelta(minutes=servico.duracao_minutos)

            if agendamento.data < timezone.localdate():
                form.add_error('data', 'Não é possível agendar em uma data passada.')
            elif fim.date() != agendamento.data:
                form.add_error('horario_inicio', 'O serviço precisa terminar no mesmo dia.')
            elif (
                agendamento.data == timezone.localdate()
                and agendamento.horario_inicio <= timezone.localtime().time()
            ):
                form.add_error('horario_inicio', 'Escolha um horário futuro.')
            else:
                disponibilidades_dia = Disponibilidade.objects.filter(
                    prestador=servico.prestador,
                    dia_semana=agendamento.data.weekday(),
                    horario_inicio__lte=agendamento.horario_inicio,
                    horario_fim__gte=fim.time()
                )

                disponivel = False
                for disp in disponibilidades_dia:
                    if not disp.intervalo_inicio or not disp.intervalo_fim:
                        disponivel = True
                        break
                    if fim.time() <= disp.intervalo_inicio or agendamento.horario_inicio >= disp.intervalo_fim:
                        disponivel = True
                        break

                if not disponivel:
                    form.add_error(
                        None,
                        'O prestador não possui disponibilidade para esse dia e horário (ou coincide com o intervalo).'
                    )
                else:
                    conflito = Agendamento.objects.filter(
                        Q(servico__prestador=servico.prestador) | Q(prestador=servico.prestador),
                        data=agendamento.data,
                        status=Agendamento.Status.CONFIRMADO,
                        horario_inicio__lt=fim.time(),
                        horario_fim__gt=agendamento.horario_inicio
                    ).exists()

                    if conflito:
                        form.add_error(None, 'Esse horário já está ocupado. Escolha outro horário.')
                    else:
                        agendamento.horario_fim = fim.time()
                        agendamento.save()
                        messages.success(request, 'Solicitação de agendamento enviada ao prestador!')
                        return redirect('painel')
    else:
        form = AgendamentoForm()

    return render(
        request,
        'servicos/solicitar_agendamento.html',
        {'form': form, 'servico': servico}
    )


@login_required
def atualizar_agendamento(request, agendamento_id, acao):
    """Permite ao prestador confirmar ou recusar uma solicitação pendente."""
    if request.user.tipo_usuario != 'prestador':
        raise PermissionDenied

    agendamento = get_object_or_404(
        Agendamento,
        Q(servico__prestador=request.user) | Q(prestador=request.user),
        id=agendamento_id
    )

    if request.method != 'POST' or agendamento.status != Agendamento.Status.PENDENTE:
        raise PermissionDenied

    if acao == 'confirmar':
        if agendamento.horario_fim:
            conflito = Agendamento.objects.filter(
                Q(servico__prestador=request.user) | Q(prestador=request.user),
                data=agendamento.data,
                status=Agendamento.Status.CONFIRMADO,
                horario_inicio__lt=agendamento.horario_fim,
                horario_fim__gt=agendamento.horario_inicio
            ).exclude(id=agendamento.id).exists()

            if conflito:
                messages.error(request, 'Não foi possível confirmar. Esse horário já está reservado.')
                return redirect('painel')

        agendamento.status = Agendamento.Status.CONFIRMADO
        messages.success(request, 'Agendamento confirmado! Ele já aparece na coluna Confirmados do Kanban.')
    elif acao == 'recusar':
        agendamento.status = Agendamento.Status.RECUSADO
        messages.info(request, 'Agendamento recusado.')
    else:
        raise PermissionDenied

    agendamento.save()
    return redirect(request.POST.get('next') or 'painel')


# ==============================================================================
# 3. DISPONIBILIDADES DO PRESTADOR
# ==============================================================================
@login_required
def nova_disponibilidade(request):
    if request.user.tipo_usuario != 'prestador':
        raise PermissionDenied

    erros = []
    dias_selecionados = request.POST.getlist('dias') if request.method == 'POST' else []

    if request.method == 'POST':
        if not dias_selecionados:
            erros.append('Selecione pelo menos um dia da semana.')

        registros_validos = []
        for dia in dias_selecionados:
            nome_dia = dict(Disponibilidade.DIAS_SEMANA).get(int(dia), dia)
            inicio_str = request.POST.get(f'inicio_{dia}', '').strip()
            fim_str = request.POST.get(f'fim_{dia}', '').strip()
            int_inicio_str = request.POST.get(f'intervalo_inicio_{dia}', '').strip()
            int_fim_str = request.POST.get(f'intervalo_fim_{dia}', '').strip()

            if not inicio_str or not fim_str:
                erros.append(f'{nome_dia}: preencha o horário de início e de fim.')
                continue

            inicio = datetime.strptime(inicio_str, '%H:%M').time()
            fim = datetime.strptime(fim_str, '%H:%M').time()

            if fim <= inicio:
                erros.append(f'{nome_dia}: o horário de fim deve ser maior que o de início.')
                continue

            int_inicio = None
            int_fim = None
            if bool(int_inicio_str) != bool(int_fim_str):
                erros.append(f'{nome_dia}: preencha início e fim do intervalo, ou deixe ambos vazios.')
                continue

            if int_inicio_str and int_fim_str:
                int_inicio = datetime.strptime(int_inicio_str, '%H:%M').time()
                int_fim = datetime.strptime(int_fim_str, '%H:%M').time()
                if int_fim <= int_inicio:
                    erros.append(f'{nome_dia}: o fim do intervalo deve ser maior que o início.')
                    continue
                if not (inicio < int_inicio and int_fim < fim):
                    erros.append(f'{nome_dia}: o intervalo deve estar dentro do horário de expediente.')
                    continue

            registros_validos.append({
                'dia_semana': int(dia),
                'horario_inicio': inicio,
                'horario_fim': fim,
                'intervalo_inicio': int_inicio,
                'intervalo_fim': int_fim,
            })

        if not erros:
            for item in registros_validos:
                Disponibilidade.objects.filter(
                    prestador=request.user,
                    dia_semana=item['dia_semana']
                ).delete()
                Disponibilidade.objects.create(prestador=request.user, **item)

            messages.success(request, 'Disponibilidades salvas com sucesso!')
            return redirect('minhas_disponibilidades')

    linhas_dias = []
    for valor, nome in Disponibilidade.DIAS_SEMANA:
        valor_str = str(valor)
        linhas_dias.append({
            'valor': valor_str,
            'nome': nome,
            'marcado': valor_str in dias_selecionados,
            'inicio': request.POST.get(f'inicio_{valor_str}', '') if request.method == 'POST' else '',
            'fim': request.POST.get(f'fim_{valor_str}', '') if request.method == 'POST' else '',
            'intervalo_inicio': request.POST.get(f'intervalo_inicio_{valor_str}', '') if request.method == 'POST' else '',
            'intervalo_fim': request.POST.get(f'intervalo_fim_{valor_str}', '') if request.method == 'POST' else '',
        })

    return render(
        request,
        'servicos/nova_disponibilidade.html',
        {'linhas_dias': linhas_dias, 'erros': erros}
    )


@login_required
def minhas_disponibilidades(request):
    if request.user.tipo_usuario != 'prestador':
        raise PermissionDenied

    disponibilidades = Disponibilidade.objects.filter(
        prestador=request.user
    ).order_by('dia_semana', 'horario_inicio')

    return render(
        request,
        'servicos/minhas_disponibilidades.html',
        {'disponibilidades': disponibilidades}
    )


# ==============================================================================
# 4. MURAL DE DEMANDAS (REQUISITO 2)
# ==============================================================================
@login_required
def criar_demanda(request):
    """
    Permite ao cliente criar uma solicitação de serviço informando categoria,
    descrição, local, dados mínimos e marcando se deseja postar no Mural.
    """
    if request.user.tipo_usuario != 'cliente':
        messages.warning(request, 'Apenas contas do tipo Cliente podem publicar demandas.')
        return redirect('mural_demandas')

    if request.method == 'POST':
        form = DemandaServicoForm(request.POST)
        if form.is_valid():
            demanda = form.save(commit=False)
            demanda.cliente = request.user

            if demanda.publicar_no_mural:
                demanda.status = DemandaServico.StatusDemanda.ABERTA
                msg = 'Demanda publicada com sucesso no Mural! Prestadores já podem visualizar e enviar propostas.'
            else:
                demanda.status = DemandaServico.StatusDemanda.PRIVADA
                msg = 'Solicitação salva como privada no seu painel.'

            demanda.save()
            messages.success(request, msg)
            return redirect('painel')
    else:
        form = DemandaServicoForm()

    return render(request, 'servicos/nova_demanda.html', {'form': form})


@login_required
def mural_demandas(request):
    """
    Mural público onde os prestadores visualizam todas as demandas abertas
    postadas pelos clientes, filtram por categoria/cidade/termo e se candidatam.
    """
    demandas = (
        DemandaServico.objects
        .filter(publicar_no_mural=True, status=DemandaServico.StatusDemanda.ABERTA)
        .select_related('cliente', 'categoria')
        .prefetch_related('candidaturas')
    )

    categoria_id = request.GET.get('categoria', '').strip()
    local = request.GET.get('local', '').strip()
    busca = request.GET.get('busca', '').strip()

    if categoria_id:
        demandas = demandas.filter(categoria_id=categoria_id)
    if local:
        demandas = demandas.filter(Q(cidade__icontains=local) | Q(bairro__icontains=local))
    if busca:
        demandas = demandas.filter(Q(titulo__icontains=busca) | Q(descricao__icontains=busca))

    ids_candidatados = set(
        CandidaturaDemanda.objects
        .filter(prestador=request.user)
        .values_list('demanda_id', flat=True)
    )

    contexto = {
        'demandas': demandas,
        'categorias': CategoriaServico.objects.all(),
        'categoria_atual': categoria_id,
        'local_atual': local,
        'busca_atual': busca,
        'ids_candidatados': ids_candidatados,
    }
    return render(request, 'servicos/mural_demandas.html', contexto)


@login_required
def candidatar_demanda(request, demanda_id):
    """Registra a candidatura/proposta de um prestador em uma demanda do Mural."""
    if request.user.tipo_usuario != 'prestador':
        messages.error(request, 'Apenas prestadores de serviço podem se candidatar às demandas do mural.')
        return redirect('mural_demandas')

    demanda = get_object_or_404(
        DemandaServico,
        id=demanda_id,
        publicar_no_mural=True,
        status=DemandaServico.StatusDemanda.ABERTA
    )

    if demanda.cliente == request.user:
        messages.error(request, 'Você não pode se candidatar à sua própria demanda.')
        return redirect('mural_demandas')

    if request.method == 'POST':
        form = CandidaturaDemandaForm(request.POST)
        if form.is_valid():
            if CandidaturaDemanda.objects.filter(demanda=demanda, prestador=request.user).exists():
                messages.warning(request, 'Você já enviou uma proposta para esta demanda.')
                return redirect('mural_demandas')

            candidatura = form.save(commit=False)
            candidatura.demanda = demanda
            candidatura.prestador = request.user
            candidatura.save()
            messages.success(
                request,
                f'Proposta enviada com sucesso para "{demanda.titulo}"! Acompanhe no Painel ou Kanban.'
            )
    return redirect('mural_demandas')


@login_required
def aceitar_candidatura(request, candidatura_id):
    """
    Cliente aceita a proposta de um prestador no Mural:
    1. Fecha a demanda no Mural (status='em_andamento');
    2. Gera automaticamente um Agendamento confirmado entre cliente e prestador;
    3. O serviço entra direto no fluxo do Kanban e da Confirmação Bilateral.
    """
    candidatura = get_object_or_404(CandidaturaDemanda, id=candidatura_id)
    demanda = candidatura.demanda

    if demanda.cliente != request.user:
        raise PermissionDenied

    if request.method == 'POST':
        if demanda.status != DemandaServico.StatusDemanda.ABERTA:
            messages.warning(request, 'Esta demanda já possui um prestador selecionado.')
            return redirect('painel')

        candidatura.aceita = True
        candidatura.save()

        demanda.status = DemandaServico.StatusDemanda.EM_ANDAMENTO
        demanda.prestador_selecionado = candidatura.prestador
        demanda.save()

        Agendamento.objects.create(
            cliente=demanda.cliente,
            prestador=candidatura.prestador,
            demanda_origem=demanda,
            data=demanda.data_desejada,
            horario_inicio=candidatura.horario_proposto,
            observacoes=(
                f"Local: {demanda.endereco} - {demanda.bairro}, {demanda.cidade} | "
                f"Contato: {demanda.telefone_contato} | {demanda.descricao}"
            ),
            status=Agendamento.Status.CONFIRMADO,
        )

        messages.success(
            request,
            f'Prestador {candidatura.prestador.nome_exibicao} escolhido! '
            f'O atendimento foi criado e movido para "Confirmados" no Kanban.'
        )
    return redirect('painel')


# ==============================================================================
# 5. CONFIRMAÇÃO BILATERAL E AVALIAÇÃO MÚTUA (REQUISITO 1)
# ==============================================================================
@login_required
@login_required
def confirmar_status_agendamento(request, agendamento_id):
    """
    Registra a confirmação do cliente OU do prestador informando se o serviço
    foi 'concluido' ou 'cancelado'.
    """
    agendamento = get_object_or_404(
        Agendamento.objects.select_related('cliente', 'prestador', 'servico', 'servico__prestador'),
        id=agendamento_id
    )

    prestador_ids = set()
    if agendamento.prestador_id:
        prestador_ids.add(agendamento.prestador_id)
    if agendamento.servico_id and agendamento.servico.prestador_id:
        prestador_ids.add(agendamento.servico.prestador_id)

    is_cliente = (request.user.id == agendamento.cliente_id)
    is_prestador = (request.user.id in prestador_ids)

    if not (is_cliente or is_prestador):
        raise PermissionDenied

    if request.method == 'POST':
        decisao = request.POST.get('decisao')
        motivo = request.POST.get('motivo_cancelamento', '').strip()

        if decisao not in ('concluido', 'cancelado'):
            messages.error(request, 'Opção inválida.')
            return redirect(request.POST.get('next') or 'painel')

        agendamento.registrar_confirmacao(request.user, decisao, motivo=motivo)

        if agendamento.status == Agendamento.Status.CONCLUIDO:
            messages.success(
                request,
                'Serviço CONCLUÍDO por ambas as partes! A avaliação mútua está liberada.'
            )
            return redirect('avaliar_agendamento', agendamento_id=agendamento.id)
        elif agendamento.status == Agendamento.Status.CANCELADO:
            messages.info(request, 'Cancelamento/exclusão confirmado por ambas as partes.')
        elif agendamento.status == Agendamento.Status.DIVERGENTE:
            messages.warning(
                request,
                'Atenção: uma parte marcou como Concluído e a outra como Cancelado. '
                'Ambos precisam alinhar a mesma decisão para encerrar corretamente.'
            )
        else:
            messages.info(
                request,
                'Sua confirmação foi registrada! Agora a outra parte precisa confirmar também '
                'para concluir o serviço e liberar a avaliação.'
            )

    return redirect(request.POST.get('next') or 'painel')


@login_required
def avaliar_agendamento(request, agendamento_id):
    """
    Tela de avaliação mútua:
    - Cliente avalia Prestador;
    - Prestador avalia Cliente;
    - Só abre se ambos confirmaram a conclusão do serviço.
    """
    agendamento = get_object_or_404(Agendamento, id=agendamento_id)
    prestador = agendamento.prestador_responsavel

    if request.user != agendamento.cliente and request.user != prestador:
        raise PermissionDenied

    if not agendamento.pode_avaliar:
        messages.warning(
            request,
            'A avaliação só é liberada após cliente e prestador confirmarem a conclusão do serviço.'
        )
        return redirect('painel')

    if agendamento.usuario_ja_avaliou(request.user):
        messages.info(request, 'Você já avaliou este serviço.')
        return redirect('painel')

    if request.user == agendamento.cliente:
        usuario_avaliado = prestador
        papel_avaliado = Avaliacao.PapelAvaliado.PRESTADOR
    else:
        usuario_avaliado = agendamento.cliente
        papel_avaliado = Avaliacao.PapelAvaliado.CLIENTE

    if request.method == 'POST':
        form = AvaliacaoForm(request.POST)
        if form.is_valid():
            avaliacao = form.save(commit=False)
            avaliacao.agendamento = agendamento
            avaliacao.avaliador = request.user
            avaliacao.avaliado = usuario_avaliado
            avaliacao.papel_avaliado = papel_avaliado
            avaliacao.save()

            nova_media, total = usuario_avaliado.obter_resumo_avaliacoes(limite=100)
            messages.success(
                request,
                f'Avaliação enviada! A média de {usuario_avaliado.nome_exibicao} '
                f'(últimas {total} avaliações) agora é {nova_media} ★.'
            )
            return redirect('painel')
    else:
        form = AvaliacaoForm()

    media_atual, total_atual = usuario_avaliado.obter_resumo_avaliacoes(limite=100)

    return render(
        request,
        'servicos/avaliar_servico.html',
        {
            'agendamento': agendamento,
            'form': form,
            'usuario_avaliado': usuario_avaliado,
            'papel_avaliado': papel_avaliado,
            'media_atual': media_atual,
            'total_atual': total_atual,
        }
    )


# ==============================================================================
# 6. QUADRO KANBAN INTERATIVO DE SERVIÇOS E DEMANDAS
# ==============================================================================
@login_required
def kanban_servicos(request):
    """
    Organiza visualmente todo o fluxo de trabalho do usuário logado em 5 colunas
    Kanban (Abertos/Pendentes -> Confirmados -> Aguardando Confirmação ->
    Concluídos/Avaliar -> Cancelados/Recusados).
    """
    usuario = request.user

    if usuario.tipo_usuario == 'cliente':
        agendamentos = list(
            Agendamento.objects
            .filter(cliente=usuario)
            .select_related('servico', 'servico__categoria', 'prestador', 'demanda_origem', 'demanda_origem__categoria')
            .order_by('-data', '-id')
        )
        demandas_abertas = list(
            DemandaServico.objects
            .filter(cliente=usuario, status__in=['aberta', 'privada'])
            .select_related('categoria')
            .prefetch_related('candidaturas')
        )
        candidaturas_pendentes = []
    else:
        agendamentos = list(
            Agendamento.objects
            .filter(Q(servico__prestador=usuario) | Q(prestador=usuario))
            .select_related('cliente', 'servico', 'servico__categoria', 'demanda_origem', 'demanda_origem__categoria')
            .order_by('-data', '-id')
        )
        demandas_abertas = []
        candidaturas_pendentes = list(
            CandidaturaDemanda.objects
            .filter(prestador=usuario, aceita=False, demanda__status='aberta')
            .select_related('demanda', 'demanda__categoria', 'demanda__cliente')
        )

    for ag in agendamentos:
        ag.ja_avaliei = ag.usuario_ja_avaliou(usuario)
        ag.outra_parte = ag.obter_outra_parte(usuario)

    col_pendentes = [a for a in agendamentos if a.status == 'pendente']
    col_confirmados = [a for a in agendamentos if a.status == 'confirmado']
    col_aguardando = [a for a in agendamentos if a.status in ('aguardando_confirmacao', 'divergente')]
    col_concluidos = [a for a in agendamentos if a.status == 'concluido']
    col_cancelados = [a for a in agendamentos if a.status in ('cancelado', 'recusado')]

    contexto = {
        'demandas_abertas': demandas_abertas,
        'candidaturas_pendentes': candidaturas_pendentes,
        'col_pendentes': col_pendentes,
        'col_confirmados': col_confirmados,
        'col_aguardando': col_aguardando,
        'col_concluidos': col_concluidos,
        'col_cancelados': col_cancelados,
        'total_col_1': len(col_pendentes) + len(demandas_abertas) + len(candidaturas_pendentes),
    }
    return render(request, 'servicos/kanban.html', contexto)


@login_required
def kanban_mover_card(request):
    """
    Endpoint AJAX (POST JSON) chamado quando o usuário arrasta (Drag & Drop)
    um cartão de agendamento para outra coluna do Kanban.
    Valida todas as regras de negócio antes de aplicar a transição.
    """
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'erro': 'Método não permitido.'}, status=405)

    try:
        dados = json.loads(request.body.decode('utf-8'))
        agendamento_id = int(dados.get('agendamento_id'))
        coluna_destino = dados.get('coluna_destino')
    except (ValueError, TypeError, json.JSONDecodeError):
        return JsonResponse({'ok': False, 'erro': 'Dados inválidos.'}, status=400)

    agendamento = get_object_or_404(Agendamento, id=agendamento_id)
    prestador = agendamento.prestador_responsavel
    is_cliente = (request.user == agendamento.cliente)
    is_prestador = (request.user == prestador)

    if not (is_cliente or is_prestador):
        return JsonResponse({'ok': False, 'erro': 'Sem permissão neste card.'}, status=403)

    if coluna_destino == 'confirmados':
        if is_prestador and agendamento.status == Agendamento.Status.PENDENTE:
            agendamento.status = Agendamento.Status.CONFIRMADO
            agendamento.save()
            return JsonResponse({
                'ok': True,
                'mensagem': 'Agendamento confirmado com sucesso!'
            })
        return JsonResponse({
            'ok': False,
            'erro': 'Apenas o prestador pode aceitar um agendamento pendente.'
        }, status=400)

    if coluna_destino in ('aguardando', 'concluidos'):
        if agendamento.status in ('confirmado', 'aguardando_confirmacao', 'divergente'):
            agendamento.registrar_confirmacao(request.user, Agendamento.ConfirmacaoParte.CONCLUIDO)
            if agendamento.status == Agendamento.Status.CONCLUIDO:
                return JsonResponse({
                    'ok': True,
                    'mensagem': 'Ambos confirmaram a conclusão! Avaliação mútua liberada.'
                })
            return JsonResponse({
                'ok': True,
                'mensagem': 'Sua confirmação de conclusão foi registrada! Aguardando a outra parte.'
            })
        return JsonResponse({
            'ok': False,
            'erro': 'Este card precisa estar Confirmado antes de ser concluído.'
        }, status=400)

    if coluna_destino == 'cancelados':
        if is_prestador and agendamento.status == Agendamento.Status.PENDENTE:
            agendamento.status = Agendamento.Status.RECUSADO
            agendamento.save()
            return JsonResponse({'ok': True, 'mensagem': 'Solicitação recusada.'})
        if agendamento.status in ('confirmado', 'aguardando_confirmacao', 'divergente'):
            agendamento.registrar_confirmacao(request.user, Agendamento.ConfirmacaoParte.CANCELADO)
            return JsonResponse({
                'ok': True,
                'mensagem': 'Seu pedido de cancelamento foi registrado.'
            })
        return JsonResponse({
            'ok': False,
            'erro': 'Não é possível mover este card para Cancelados.'
        }, status=400)

    return JsonResponse({'ok': False, 'erro': 'Movimento não permitido entre essas colunas.'}, status=400)
