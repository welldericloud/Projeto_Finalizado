from django import forms
from .models import Usuario


class CadastroUsuarioForm(forms.ModelForm):

    senha = forms.CharField(
        widget=forms.PasswordInput(),
        label='Senha'
    )

    class Meta:
        model = Usuario
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'tipo_usuario'
        ]

        labels = {
        'username': 'Nome de usuário',
        'first_name': 'Nome',
        'last_name': 'Sobrenome',
        'email': 'E-mail',
        'tipo_usuario': 'Tipo de conta'
        }

    def save(self, commit=True):
        usuario = super().save(commit=False)

        usuario.set_password(self.cleaned_data['senha'])

        if commit:
            usuario.save()

        return usuario