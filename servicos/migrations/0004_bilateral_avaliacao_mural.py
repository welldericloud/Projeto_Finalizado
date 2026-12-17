# Migração gerada para adicionar:
# - Intervalos na Disponibilidade
# - Mural de Demandas (DemandaServico e CandidaturaDemanda)
# - Confirmação Bilateral no Agendamento (confirmacao_cliente, confirmacao_prestador)
# - Avaliação Mútua (avaliador e avaliado)

import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('servicos', '0003_servico_duracao_minutos'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='disponibilidade',
            name='intervalo_fim',
            field=models.TimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='disponibilidade',
            name='intervalo_inicio',
            field=models.TimeField(blank=True, null=True),
        ),
        migrations.CreateModel(
            name='DemandaServico',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('titulo', models.CharField(max_length=150, verbose_name='Título da Solicitação')),
                ('descricao', models.TextField(verbose_name='Descrição Detalhada do Serviço')),
                ('cidade', models.CharField(max_length=100, verbose_name='Cidade')),
                ('bairro', models.CharField(max_length=100, verbose_name='Bairro')),
                ('endereco', models.CharField(max_length=255, verbose_name='Endereço / Referência')),
                ('data_desejada', models.DateField(verbose_name='Data Desejada')),
                ('horario_preferencial', models.CharField(choices=[('manha', 'Manhã (08h às 12h)'), ('tarde', 'Tarde (13h às 18h)'), ('noite', 'Noite (Após 18h)'), ('comercial', 'Horário Comercial (Flexível)'), ('urgente', 'Urgente / O quanto antes')], default='comercial', max_length=20, verbose_name='Turno Preferencial')),
                ('telefone_contato', models.CharField(max_length=25, verbose_name='Telefone / WhatsApp de Contato')),
                ('orcamento_estimado', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, verbose_name='Orçamento Estimado (R$ - Opcional)')),
                ('publicar_no_mural', models.BooleanField(default=True, verbose_name='Publicar esta demanda no Mural para prestadores disponíveis')),
                ('status', models.CharField(choices=[('aberta', 'Aberta no Mural'), ('privada', 'Privada (Fora do Mural)'), ('em_andamento', 'Prestador Selecionado'), ('concluida', 'Concluída'), ('cancelada', 'Cancelada')], default='aberta', max_length=20, verbose_name='Status da Demanda')),
                ('criado_em', models.DateTimeField(auto_now_add=True)),
                ('categoria', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='demandas', to='servicos.categoriaservico', verbose_name='Categoria do Serviço')),
                ('cliente', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='demandas_criadas', to=settings.AUTH_USER_MODEL, verbose_name='Cliente')),
                ('prestador_selecionado', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='demandas_assumidas', to=settings.AUTH_USER_MODEL, verbose_name='Prestador Selecionado')),
            ],
            options={
                'verbose_name': 'Demanda de Serviço',
                'verbose_name_plural': 'Demandas de Serviços',
                'ordering': ['-criado_em'],
            },
        ),
        migrations.CreateModel(
            name='CandidaturaDemanda',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('mensagem', models.TextField(verbose_name='Mensagem / Proposta')),
                ('valor_proposto', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, verbose_name='Valor Proposto (R$)')),
                ('horario_proposto', models.TimeField(default='09:00', verbose_name='Horário Sugerido')),
                ('aceita', models.BooleanField(default=False)),
                ('criado_em', models.DateTimeField(auto_now_add=True)),
                ('demanda', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='candidaturas', to='servicos.demandaservico')),
                ('prestador', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='candidaturas_enviadas', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-criado_em'],
                'constraints': [models.UniqueConstraint(fields=('demanda', 'prestador'), name='candidatura_unica_por_prestador')],
            },
        ),
        migrations.AddField(
            model_name='agendamento',
            name='confirmacao_cliente',
            field=models.CharField(choices=[('pendente', 'Ainda não informou'), ('concluido', 'Informou Concluído'), ('cancelado', 'Informou Cancelado')], default='pendente', max_length=15),
        ),
        migrations.AddField(
            model_name='agendamento',
            name='confirmacao_prestador',
            field=models.CharField(choices=[('pendente', 'Ainda não informou'), ('concluido', 'Informou Concluído'), ('cancelado', 'Informou Cancelado')], default='pendente', max_length=15),
        ),
        migrations.AddField(
            model_name='agendamento',
            name='demanda_origem',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='agendamento_gerado', to='servicos.demandaservico'),
        ),
        migrations.AddField(
            model_name='agendamento',
            name='motivo_cancelamento',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='agendamento',
            name='prestador',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='agendamentos_prestados', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AlterField(
            model_name='agendamento',
            name='horario_fim',
            field=models.TimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name='agendamento',
            name='servico',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='agendamentos', to='servicos.servico'),
        ),
        migrations.AlterField(
            model_name='agendamento',
            name='status',
            field=models.CharField(choices=[('pendente', 'Pendente'), ('confirmado', 'Confirmado'), ('aguardando_confirmacao', 'Aguardando Confirmação'), ('concluido', 'Concluído'), ('recusado', 'Recusado'), ('cancelado', 'Cancelado'), ('divergente', 'Divergente (Verificar)')], default='pendente', max_length=25),
        ),
        migrations.AddField(
            model_name='avaliacao',
            name='avaliado',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='avaliacoes_recebidas', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='avaliacao',
            name='avaliador',
            field=models.ForeignKey(default=1, on_delete=django.db.models.deletion.PROTECT, related_name='avaliacoes_feitas', to=settings.AUTH_USER_MODEL),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='avaliacao',
            name='papel_avaliado',
            field=models.CharField(choices=[('cliente', 'Cliente'), ('prestador', 'Prestador')], default='prestador', max_length=15),
        ),
        migrations.AlterField(
            model_name='avaliacao',
            name='agendamento',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='avaliacoes', to='servicos.agendamento'),
        ),
        migrations.AlterField(
            model_name='avaliacao',
            name='nota',
            field=models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(5)]),
        ),
        migrations.AddConstraint(
            model_name='avaliacao',
            constraint=models.UniqueConstraint(fields=('agendamento', 'avaliador'), name='avaliacao_unica_por_participante'),
        ),
    ]
