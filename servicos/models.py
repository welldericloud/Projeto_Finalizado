from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


# ==============================================================================
# FUNÇÃO AUXILIAR DE REPUTAÇÃO (MÉDIA DAS ÚLTIMAS 100 AVALIAÇÕES)
# ==============================================================================
def calcular_media_ultimas_100(usuario):
    """
    Calcula a média das últimas 100 avaliações recebidas por um usuário
    (cliente ou prestador).
    Retorna: (media_arredondada, quantidade_de_avaliacoes)
    """
    if usuario is None:
        return 0.0, 0
    return usuario.obter_resumo_avaliacoes(limite=100)


# ==============================================================================
# MODELO 1: CATEGORIA DE SERVIÇO
# ==============================================================================
class CategoriaServico(models.Model):
    nome = models.CharField(max_length=100, verbose_name='Nome da Categoria')
    descricao = models.TextField(blank=True, verbose_name='Descrição')

    class Meta:
        verbose_name = 'Categoria de Serviço'
        verbose_name_plural = 'Categorias de Serviços'
        ordering = ['nome']

    def __str__(self):
        return self.nome


# ==============================================================================
# MODELO 2: SERVIÇO DO CATÁLOGO (OFERECIDO PELO PRESTADOR)
# ==============================================================================
class Servico(models.Model):
    prestador = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.CASCADE,
        related_name='servicos',
        verbose_name='Prestador'
    )
    categoria = models.ForeignKey(
        CategoriaServico,
        on_delete=models.PROTECT,
        related_name='servicos',
        verbose_name='Categoria'
    )
    nome = models.CharField(max_length=100, verbose_name='Nome do Serviço')
    descricao = models.TextField(verbose_name='Descrição')
    valor = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Valor (R$)')
    duracao_minutos = models.PositiveIntegerField(
        default=60,
        verbose_name='Duração (minutos)'
    )
    ativo = models.BooleanField(default=True, verbose_name='Ativo')

    class Meta:
        verbose_name = 'Serviço'
        verbose_name_plural = 'Serviços'

    def __str__(self):
        return self.nome

    @property
    def reputacao_prestador(self):
        """Retorna (media, total) das últimas 100 avaliações do prestador."""
        return calcular_media_ultimas_100(self.prestador)


# ==============================================================================
# MODELO 3: DISPONIBILIDADE SEMANAL DO PRESTADOR
# ==============================================================================
class Disponibilidade(models.Model):
    DIAS_SEMANA = [
        (0, 'Segunda-feira'),
        (1, 'Terça-feira'),
        (2, 'Quarta-feira'),
        (3, 'Quinta-feira'),
        (4, 'Sexta-feira'),
        (5, 'Sábado'),
        (6, 'Domingo'),
    ]

    prestador = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.CASCADE,
        related_name='disponibilidades'
    )
    dia_semana = models.IntegerField(choices=DIAS_SEMANA)
    horario_inicio = models.TimeField()
    horario_fim = models.TimeField()
    intervalo_inicio = models.TimeField(null=True, blank=True)
    intervalo_fim = models.TimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.get_dia_semana_display()} - {self.prestador}'


# ==============================================================================
# MODELO 4: DEMANDA DE SERVIÇO CRIADA PELO CLIENTE (MURAL DE DEMANDAS)
# Requisito 2: O cliente descreve o serviço, escolhe a categoria, informa o
# local e dados mínimos e marca a opção para publicar no Mural.
# ==============================================================================
class DemandaServico(models.Model):
    class StatusDemanda(models.TextChoices):
        ABERTA = 'aberta', 'Aberta no Mural'
        PRIVADA = 'privada', 'Privada (Fora do Mural)'
        EM_ANDAMENTO = 'em_andamento', 'Prestador Selecionado'
        CONCLUIDA = 'concluida', 'Concluída'
        CANCELADA = 'cancelada', 'Cancelada'

    class TurnoPreferencial(models.TextChoices):
        MANHA = 'manha', 'Manhã (08h às 12h)'
        TARDE = 'tarde', 'Tarde (13h às 18h)'
        NOITE = 'noite', 'Noite (Após 18h)'
        COMERCIAL = 'comercial', 'Horário Comercial (Flexível)'
        URGENTE = 'urgente', 'Urgente / O quanto antes'

    cliente = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.CASCADE,
        related_name='demandas_criadas',
        verbose_name='Cliente'
    )
    categoria = models.ForeignKey(
        CategoriaServico,
        on_delete=models.PROTECT,
        related_name='demandas',
        verbose_name='Categoria do Serviço'
    )
    titulo = models.CharField(
        max_length=150,
        verbose_name='Título da Solicitação'
    )
    descricao = models.TextField(
        verbose_name='Descrição Detalhada do Serviço'
    )

    # Localização onde o serviço deverá ser executado
    cidade = models.CharField(max_length=100, verbose_name='Cidade')
    bairro = models.CharField(max_length=100, verbose_name='Bairro')
    endereco = models.CharField(max_length=255, verbose_name='Endereço / Referência')

    # Dados mínimos necessários para o prestador avaliar e aceitar a demanda
    data_desejada = models.DateField(verbose_name='Data Desejada')
    horario_preferencial = models.CharField(
        max_length=20,
        choices=TurnoPreferencial.choices,
        default=TurnoPreferencial.COMERCIAL,
        verbose_name='Turno Preferencial'
    )
    telefone_contato = models.CharField(
        max_length=25,
        verbose_name='Telefone / WhatsApp de Contato'
    )
    orcamento_estimado = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Orçamento Estimado (R$ - Opcional)'
    )

    # Checkbox principal do Requisito 2: publicar ou não no Mural público
    publicar_no_mural = models.BooleanField(
        default=True,
        verbose_name='Publicar esta demanda no Mural para prestadores disponíveis'
    )

    status = models.CharField(
        max_length=20,
        choices=StatusDemanda.choices,
        default=StatusDemanda.ABERTA,
        verbose_name='Status da Demanda'
    )

    prestador_selecionado = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='demandas_assumidas',
        verbose_name='Prestador Selecionado'
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-criado_em']
        verbose_name = 'Demanda de Serviço'
        verbose_name_plural = 'Demandas de Serviços'

    def __str__(self):
        return f'{self.titulo} ({self.cidade} - {self.bairro})'

    @property
    def reputacao_cliente(self):
        """Retorna (media, total) das últimas 100 avaliações deste cliente."""
        return calcular_media_ultimas_100(self.cliente)


# ==============================================================================
# MODELO 5: CANDIDATURA DE PRESTADOR A UMA DEMANDA DO MURAL
# ==============================================================================
class CandidaturaDemanda(models.Model):
    demanda = models.ForeignKey(
        DemandaServico,
        on_delete=models.CASCADE,
        related_name='candidaturas'
    )
    prestador = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.CASCADE,
        related_name='candidaturas_enviadas'
    )
    mensagem = models.TextField(verbose_name='Mensagem / Proposta')
    valor_proposto = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Valor Proposto (R$)'
    )
    horario_proposto = models.TimeField(
        default='09:00',
        verbose_name='Horário Sugerido'
    )
    aceita = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-criado_em']
        constraints = [
            models.UniqueConstraint(
                fields=['demanda', 'prestador'],
                name='candidatura_unica_por_prestador'
            )
        ]

    def __str__(self):
        return f'Proposta de {self.prestador.username} -> {self.demanda.titulo}'

    @property
    def reputacao_prestador(self):
        """Retorna (media, total) das últimas 100 avaliações deste prestador."""
        return calcular_media_ultimas_100(self.prestador)


# ==============================================================================
# MODELO 6: AGENDAMENTO (COM CONFIRMAÇÃO BILATERAL E SUPORTE AO KANBAN)
# Requisito 1: Tanto o cliente quanto o prestador precisam informar se o
# serviço foi CONCLUÍDO ou CANCELADO antes da avaliação ser liberada.
# ==============================================================================
class Agendamento(models.Model):
    class Status(models.TextChoices):
        PENDENTE = 'pendente', 'Pendente'
        CONFIRMADO = 'confirmado', 'Confirmado'
        AGUARDANDO_CONFIRMACAO = 'aguardando_confirmacao', 'Aguardando Confirmação'
        CONCLUIDO = 'concluido', 'Concluído'
        RECUSADO = 'recusado', 'Recusado'
        CANCELADO = 'cancelado', 'Cancelado'
        DIVERGENTE = 'divergente', 'Divergente (Verificar)'

    class ConfirmacaoParte(models.TextChoices):
        PENDENTE = 'pendente', 'Ainda não informou'
        CONCLUIDO = 'concluido', 'Informou Concluído'
        CANCELADO = 'cancelado', 'Informou Cancelado'

    cliente = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.PROTECT,
        related_name='agendamentos'
    )
    # Pode vir de um serviço fixo do catálogo...
    servico = models.ForeignKey(
        Servico,
        on_delete=models.PROTECT,
        related_name='agendamentos',
        null=True,
        blank=True
    )
    # ...ou de uma demanda publicada pelo cliente no Mural!
    demanda_origem = models.OneToOneField(
        DemandaServico,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agendamento_gerado'
    )
    # Referência direta ao prestador responsável (facilita consultas unificadas)
    prestador = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.PROTECT,
        related_name='agendamentos_prestados',
        null=True,
        blank=True
    )

    data = models.DateField()
    horario_inicio = models.TimeField()
    horario_fim = models.TimeField(null=True, blank=True)
    observacoes = models.TextField(blank=True)

    status = models.CharField(
        max_length=25,
        choices=Status.choices,
        default=Status.PENDENTE
    )

    # Campos da Confirmação Bilateral (Requisito 1)
    confirmacao_cliente = models.CharField(
        max_length=15,
        choices=ConfirmacaoParte.choices,
        default=ConfirmacaoParte.PENDENTE
    )
    confirmacao_prestador = models.CharField(
        max_length=15,
        choices=ConfirmacaoParte.choices,
        default=ConfirmacaoParte.PENDENTE
    )
    motivo_cancelamento = models.TextField(blank=True, default='')

    criado_em = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        """Garante que o campo 'prestador' esteja sempre preenchido."""
        if not self.prestador and self.servico:
            self.prestador = self.servico.prestador
        elif not self.prestador and self.demanda_origem and self.demanda_origem.prestador_selecionado:
            self.prestador = self.demanda_origem.prestador_selecionado
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.titulo_servico} - {self.data}'

    @property
    def prestador_responsavel(self):
        """Retorna o objeto Usuario do prestador deste agendamento."""
        if self.prestador:
            return self.prestador
        if self.servico:
            return self.servico.prestador
        return None

    @property
    def titulo_servico(self):
        """Retorna o nome do serviço (seja do Catálogo ou do Mural)."""
        if self.servico:
            return self.servico.nome
        if self.demanda_origem:
            return self.demanda_origem.titulo
        return 'Serviço Solicitado'

    @property
    def categoria_nome(self):
        """Retorna o nome da categoria do serviço."""
        if self.servico and self.servico.categoria:
            return self.servico.categoria.nome
        if self.demanda_origem and self.demanda_origem.categoria:
            return self.demanda_origem.categoria.nome
        return 'Geral'

    @property
    def valor_exibicao(self):
        """Retorna o valor do serviço ou o orçamento estimado da demanda."""
        if self.servico:
            return self.servico.valor
        if self.demanda_origem:
            cand_aceita = self.demanda_origem.candidaturas.filter(aceita=True).first()
            if cand_aceita and cand_aceita.valor_proposto:
                return cand_aceita.valor_proposto
            return self.demanda_origem.orcamento_estimado
        return None

    def registrar_confirmacao(self, usuario, decisao, motivo=''):
        """
        Registra a confirmação de conclusão ou cancelamento de uma das partes
        e recalcula o status geral do agendamento:
        - Ambos 'concluido' -> Status = CONCLUIDO (libera avaliação mútua!)
        - Ambos 'cancelado' -> Status = CANCELADO (bloqueia avaliação)
        - Apenas um respondeu -> Status = AGUARDANDO_CONFIRMACAO
        - Respostas opostas   -> Status = DIVERGENTE
        """
        prest = self.prestador_responsavel
        if usuario == self.cliente:
            self.confirmacao_cliente = decisao
        elif prest and usuario == prest:
            self.confirmacao_prestador = decisao
        else:
            raise PermissionError('Usuário não pertence a este agendamento.')

        if decisao == self.ConfirmacaoParte.CANCELADO and motivo:
            self.motivo_cancelamento = motivo

        c = self.confirmacao_cliente
        p = self.confirmacao_prestador

        if c == self.ConfirmacaoParte.CONCLUIDO and p == self.ConfirmacaoParte.CONCLUIDO:
            self.status = self.Status.CONCLUIDO
            if self.demanda_origem:
                self.demanda_origem.status = DemandaServico.StatusDemanda.CONCLUIDA
                self.demanda_origem.save()

        elif c == self.ConfirmacaoParte.CANCELADO and p == self.ConfirmacaoParte.CANCELADO:
            self.status = self.Status.CANCELADO
            if self.demanda_origem:
                self.demanda_origem.status = DemandaServico.StatusDemanda.CANCELADA
                self.demanda_origem.save()

        elif (
            (c == self.ConfirmacaoParte.CONCLUIDO and p == self.ConfirmacaoParte.CANCELADO)
            or (c == self.ConfirmacaoParte.CANCELADO and p == self.ConfirmacaoParte.CONCLUIDO)
        ):
            self.status = self.Status.DIVERGENTE

        else:
            self.status = self.Status.AGUARDANDO_CONFIRMACAO

        self.save()

    @property
    def pode_avaliar(self):
        """
        A avaliação mútua SÓ é permitida quando o serviço estiver CONCLUÍDO
        (ou seja, confirmado como concluído por cliente e prestador).
        """
        return self.status == self.Status.CONCLUIDO

    def usuario_ja_avaliou(self, usuario):
        """Verifica se o usuário já avaliou este agendamento."""
        return self.avaliacoes.filter(avaliador=usuario).exists()

    def obter_outra_parte(self, usuario):
        """Retorna quem é a outra pessoa envolvida neste atendimento."""
        if usuario == self.cliente:
            return self.prestador_responsavel
        return self.cliente


# ==============================================================================
# MODELO 7: AVALIAÇÃO MÚTUA (CLIENTE <-> PRESTADOR)
# ==============================================================================
class Avaliacao(models.Model):
    class PapelAvaliado(models.TextChoices):
        CLIENTE = 'cliente', 'Cliente'
        PRESTADOR = 'prestador', 'Prestador'

    agendamento = models.ForeignKey(
        Agendamento,
        on_delete=models.CASCADE,
        related_name='avaliacoes'
    )
    avaliador = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.PROTECT,
        related_name='avaliacoes_feitas'
    )
    avaliado = models.ForeignKey(
        'usuarios.Usuario',
        on_delete=models.PROTECT,
        related_name='avaliacoes_recebidas',
        null=True,
        blank=True
    )
    papel_avaliado = models.CharField(
        max_length=15,
        choices=PapelAvaliado.choices,
        default=PapelAvaliado.PRESTADOR
    )
    nota = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comentario = models.TextField(blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-criado_em']
        constraints = [
            models.UniqueConstraint(
                fields=['agendamento', 'avaliador'],
                name='avaliacao_unica_por_participante'
            )
        ]

    def __str__(self):
        return f'Avaliação {self.nota}★ ({self.avaliador} -> {self.avaliado})'
