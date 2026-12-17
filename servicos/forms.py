from django import forms
from django.utils import timezone
from .models import (
    Servico,
    Agendamento,
    Disponibilidade,
    DemandaServico,
    CandidaturaDemanda,
    Avaliacao,
)


class ServicoForm(forms.ModelForm):
    """Formulário para o prestador cadastrar serviços no Catálogo."""
    class Meta:
        model = Servico
        fields = ['categoria', 'nome', 'descricao', 'valor', 'duracao_minutos']
        labels = {
            'categoria': 'Categoria do Serviço',
            'nome': 'Nome do Serviço',
            'descricao': 'Descrição Detalhada',
            'valor': 'Valor Base (R$)',
            'duracao_minutos': 'Duração Estimada (minutos)',
        }
        widgets = {
            'categoria': forms.Select(attrs={'class': 'form-select'}),
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex.: Instalação de chuveiro elétrico'}),
            'descricao': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Descreva o que está incluso no serviço...'}),
            'valor': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': 'Ex.: 120.00'}),
            'duracao_minutos': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'placeholder': 'Ex.: 60'}),
        }


class AgendamentoForm(forms.ModelForm):
    """Formulário para o cliente solicitar agendamento direto do Catálogo."""
    class Meta:
        model = Agendamento
        fields = ['data', 'horario_inicio', 'observacoes']
        labels = {
            'data': 'Data Desejada',
            'horario_inicio': 'Horário de Início',
            'observacoes': 'Observações e Endereço do Atendimento',
        }
        widgets = {
            'data': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'horario_inicio': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'observacoes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Informe endereço, ponto de referência e detalhes...'}),
        }


class DisponibilidadeForm(forms.ModelForm):
    class Meta:
        model = Disponibilidade
        fields = ['dia_semana', 'horario_inicio', 'horario_fim']
        widgets = {
            'horario_inicio': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'horario_fim': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
        }


class DemandaServicoForm(forms.ModelForm):
    """
    Requisito 2: Formulário para o cliente descrever sua demanda, selecionar
    a categoria, informar local e dados mínimos e marcar se deseja publicar no Mural.
    """
    class Meta:
        model = DemandaServico
        fields = [
            'categoria',
            'titulo',
            'descricao',
            'cidade',
            'bairro',
            'endereco',
            'data_desejada',
            'horario_preferencial',
            'telefone_contato',
            'orcamento_estimado',
            'publicar_no_mural',
        ]
        widgets = {
            'categoria': forms.Select(attrs={'class': 'form-select'}),
            'titulo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex.: Troca de fiação e disjuntor da cozinha'
            }),
            'descricao': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Descreva o problema, o que precisa ser feito e se já possui materiais...'
            }),
            'cidade': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex.: Petrolina'
            }),
            'bairro': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex.: Centro'
            }),
            'endereco': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Rua, número e ponto de referência'
            }),
            'data_desejada': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'horario_preferencial': forms.Select(attrs={'class': 'form-select'}),
            'telefone_contato': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '(87) 99999-9999'
            }),
            'orcamento_estimado': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Opcional (Ex.: 150.00)'
            }),
            'publicar_no_mural': forms.CheckboxInput(attrs={
                'class': 'toggle-mural-input',
                'id': 'id_publicar_no_mural'
            }),
        }

    def clean_data_desejada(self):
        """Impede a criação de demanda com data anterior ao dia atual."""
        data = self.cleaned_data.get('data_desejada')
        if data and data < timezone.localdate():
            raise forms.ValidationError('A data desejada não pode estar no passado.')
        return data


class CandidaturaDemandaForm(forms.ModelForm):
    """Formulário para o prestador enviar sua proposta em uma demanda do Mural."""
    class Meta:
        model = CandidaturaDemanda
        fields = ['mensagem', 'valor_proposto', 'horario_proposto']
        widgets = {
            'mensagem': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Explique sua experiência e disponibilidade para atender esta demanda...'
            }),
            'valor_proposto': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Valor R$ (opcional)'
            }),
            'horario_proposto': forms.TimeInput(attrs={
                'class': 'form-control',
                'type': 'time'
            }),
        }


class AvaliacaoForm(forms.ModelForm):
    """Requisito 1: Formulário de avaliação mútua (1 a 5 estrelas + comentário)."""
    class Meta:
        model = Avaliacao
        fields = ['nota', 'comentario']
        widgets = {
            'nota': forms.HiddenInput(attrs={'id': 'id_nota_estrela'}),
            'comentario': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Conte como foi o atendimento, pontualidade e comunicação...'
            }),
        }

    def clean_nota(self):
        nota = self.cleaned_data.get('nota')
        if nota is None or nota < 1 or nota > 5:
            raise forms.ValidationError('Selecione uma nota entre 1 e 5 estrelas.')
        return nota
