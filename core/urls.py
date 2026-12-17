"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
import io
import traceback
from django.core.management import call_command
from django.http import HttpResponse


def criar_tabelas_supabase(request):
    saida = io.StringIO()
    try:
        call_command('migrate', interactive=False, verbosity=2, stdout=saida, stderr=saida)
        return HttpResponse(
            "TABELAS CRIADAS COM SUCESSO!\n\n" + saida.getvalue(),
            content_type="text/plain; charset=utf-8",
        )
    except Exception:
        return HttpResponse(
            "ERRO AO CRIAR TABELAS:\n\n" + saida.getvalue() + "\n" + traceback.format_exc(),
            status=500,
            content_type="text/plain; charset=utf-8",
        )


urlpatterns = [
    path('setup-db-temp/', criar_tabelas_supabase),
    path('admin/', admin.site.urls),
    path('', include('usuarios.urls')),
    path('servicos/', include('servicos.urls')),
]
