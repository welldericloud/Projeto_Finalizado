from django.db import models
from django.contrib.auth.models import AbstractUser


class Usuario(AbstractUser):
    """
    Modelo customizado de usuário do Conecta Serviços.
    Herda todos os campos padrão do Django (username, first_name, last_name,
    email, password) e adiciona o perfil 'cliente' ou 'prestador'.
    """

    class TipoUsuario(models.TextChoices):
        CLIENTE = 'cliente', 'Cliente'
        PRESTADOR = 'prestador', 'Prestador'

    tipo_usuario = models.CharField(
        max_length=10,
        choices=TipoUsuario.choices,
        verbose_name='Tipo de Usuário'
    )

    def obter_resumo_avaliacoes(self, limite=100):
        """
        Calcula a reputação do usuário (seja cliente ou prestador) com base
        na média aritmética das ÚLTIMAS 100 AVALIAÇÕES recebidas.

        Retorna uma tupla: (media_arredondada, quantidade_considerada)
        Exemplo: (4.8, 35) ou (0.0, 0) caso ainda não tenha avaliações.
        """
        # Busca no banco apenas as 100 avaliações mais recentes recebidas por este usuário
        ultimas_avaliacoes = (
            self.avaliacoes_recebidas
            .order_by('-criado_em', '-id')[:limite]
        )

        # Extrai as notas numéricas (1 a 5) para uma lista Python
        notas = [av.nota for av in ultimas_avaliacoes]

        if not notas:
            return 0.0, 0

        media = round(sum(notas) / len(notas), 1)
        return media, len(notas)

    @property
    def nota_media(self):
        """Atalho para usar direto nos templates HTML: {{ usuario.nota_media }}"""
        media, _ = self.obter_resumo_avaliacoes(limite=100)
        return media

    @property
    def total_avaliacoes_recentes(self):
        """Retorna quantas avaliações (até o máximo de 100) compõem a média."""
        _, total = self.obter_resumo_avaliacoes(limite=100)
        return total

    @property
    def nome_exibicao(self):
        """Retorna o nome completo ou o username se o nome não foi preenchido."""
        nome_completo = f"{self.first_name} {self.last_name}".strip()
        return nome_completo if nome_completo else self.username
