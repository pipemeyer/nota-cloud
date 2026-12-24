from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST


@login_required
def lista(request):
    pagina = Paginator(request.user.avisos.all(), 30).get_page(request.GET.get("pagina"))
    return render(request, "avisos/lista.html", {"pagina": pagina})


@login_required
def abrir(request, pk):
    """Marca el aviso como leído y lleva a lo que pasó. Es el enlace del correo."""
    aviso = get_object_or_404(request.user.avisos, pk=pk)
    if aviso.leido is None:
        aviso.leido = timezone.now()
        aviso.save(update_fields=["leido"])
    return redirect(aviso.destino)


@require_POST
@login_required
def leer_todos(request):
    request.user.avisos.filter(leido=None).update(leido=timezone.now())
    return redirect("avisos:lista")
