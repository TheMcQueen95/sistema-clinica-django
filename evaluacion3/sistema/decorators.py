from django.shortcuts import redirect
from functools import wraps

def admin_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')

        if request.user.perfil.rol.nombre != 'Administrador':
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper


def medico_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')

        if request.user.perfil.rol.nombre != 'Medico':
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper


def paciente_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')

        if request.user.perfil.rol.nombre != 'Paciente':
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper
