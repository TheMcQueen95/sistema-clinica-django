# ===========================
# IMPORTS
# ===========================
from datetime import date, time, timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import models
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.template.loader import render_to_string

from .decorators import admin_required, medico_required, paciente_required
from .models import Bitacora, Perfil, Reserva, Rol


# ===========================
# INICIO / LOGIN / LOGOUT
# ===========================
def inicio(request):
    if not request.user.is_authenticated:
        return redirect("login")

    rol = request.user.perfil.rol.nombre

    if rol == "Administrador":
        return redirect("admin_inicio")
    elif rol == "Medico":
        return redirect("medico_inicio")
    return redirect("paciente_inicio")


def login_view(request):
    if request.method == "POST":
        usuario = request.POST.get("username")
        clave = request.POST.get("password")

        user = authenticate(request, username=usuario, password=clave)

        if user:
            login(request, user)
            rol = user.perfil.rol.nombre
            if rol == "Administrador":
                return redirect("admin_inicio")
            elif rol == "Medico":
                return redirect("medico_inicio")
            return redirect("paciente_inicio")

        return render(request, "paginas/login.html", {
            "error": "Usuario o contraseña incorrectos"
        })

    return render(request, "paginas/login.html")


def logout_view(request):
    logout(request)
    return redirect("login")


# ===========================
# INICIOS POR ROL
# ===========================
@admin_required
def admin_inicio(request):
    return render(request, "paginas/inicios/admin_inicio.html")


@medico_required
def medico_inicio(request):
    return render(request, "paginas/inicios/medico_inicio.html")


@paciente_required
def paciente_inicio(request):
    return render(request, "paginas/inicios/paciente_inicio.html")


# ===========================
# USUARIOS
# ===========================
@admin_required
def usuarios_listar(request):
    usuarios = User.objects.select_related("perfil__rol").all()

    rol = request.GET.get("rol")
    buscar = request.GET.get("buscar")
    ordenar = request.GET.get("orden")

    # Filtro por rol
    if rol:
        usuarios = usuarios.filter(perfil__rol_id=rol)

    # Buscar
    if buscar:
        usuarios = usuarios.filter(
            models.Q(username__icontains=buscar) |
            models.Q(email__icontains=buscar)
        )

    # Ordenamiento
    opciones_orden = {
    "id_asc": "id",
    "id_desc": "-id",

    "username_asc": "username",
    "username_desc": "-username",

    "email_asc": "email",
    "email_desc": "-email",

    "rol_asc": "perfil__rol__nombre",
    "rol_desc": "-perfil__rol__nombre",
}


    if ordenar in opciones_orden:
        usuarios = usuarios.order_by(opciones_orden[ordenar])

    roles = Rol.objects.all()

    return render(request, "paginas/usuarios/usuarios_listar.html", {
        "usuarios": usuarios,
        "roles": roles,
        "f_rol": rol,
        "f_buscar": buscar,
        "f_orden": ordenar,
    })


@admin_required
def usuarios_crear(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        rol_id = request.POST.get("rol")

        user = User.objects.create_user(username=username, email=email, password=password)

        rol = Rol.objects.get(id=rol_id)
        user.perfil.rol = rol
        user.perfil.save()

        Bitacora.objects.create(
            usuario=request.user,
            reserva=None,
            accion=f"Crear usuario {username}"
        )

        messages.success(request, "Usuario creado correctamente.")
        return redirect("usuarios_listar")

    return render(request, "paginas/usuarios/usuarios_crear.html", {
        "roles": Rol.objects.all()
    })


@admin_required
def usuarios_editar(request, id):
    user = User.objects.get(id=id)
    roles = Rol.objects.all()

    if request.method == "POST":
        old_username = user.username
        nuevo_username = request.POST["username"]
        nuevo_email = request.POST["email"]
        rol_id = request.POST["rol"]
        nuevo_rol = Rol.objects.get(id=rol_id)

        # NO permitir eliminar el último administrador
        if user == request.user and user.perfil.rol.nombre == "Administrador":
            admins_count = User.objects.filter(perfil__rol__nombre="Administrador").count()
            if admins_count == 1 and nuevo_rol.nombre != "Administrador":
                messages.error(request, "No puedes quitarte el rol de Administrador porque eres el único.")
                return redirect("usuarios_editar", id=id)

        user.username = nuevo_username
        user.email = nuevo_email
        user.save()

        user.perfil.rol = nuevo_rol
        user.perfil.save()

        Bitacora.objects.create(
            usuario=request.user,
            reserva=None,
            accion=f"Editar usuario {old_username} → {user.username}"
        )

        messages.info(request, "Usuario actualizado correctamente.")
        return redirect("usuarios_listar")

    return render(request, "paginas/usuarios/usuarios_editar.html", {
        "usuario": user,
        "roles": roles,
    })


@admin_required
def usuarios_eliminar(request, id):
    user = User.objects.get(id=id)
    username = user.username

    Bitacora.objects.create(
        usuario=request.user,
        reserva=None,
        accion=f"Eliminar usuario {username}"
    )

    user.delete()
    messages.warning(request, "Usuario eliminado correctamente.")
    return redirect("usuarios_listar")


# ===========================
# RESERVAS
# ===========================

@paciente_required
def reserva_crear(request):
    medicos = User.objects.filter(perfil__rol__nombre='Medico')

    if request.method == 'POST':
        medico_id = request.POST.get('medico')
        fecha = request.POST.get('fecha')
        hora = request.POST.get('hora')
        especialidad = request.POST.get('especialidad')

        # --- Validaciones ---

        # Médico válido
        try:
            medico = User.objects.get(id=medico_id, perfil__rol__nombre="Medico")
        except User.DoesNotExist:
            messages.error(request, "El médico seleccionado no existe.")
            return redirect('reserva_crear')

        # Fecha válida y no pasada
        try:
            fecha_obj = date.fromisoformat(fecha)
            if fecha_obj < date.today():
                messages.error(request, "La fecha no puede ser en el pasado.")
                return redirect('reserva_crear')
        except:
            messages.error(request, "Fecha inválida.")
            return redirect('reserva_crear')

        # Hora válida
        try:
            time.fromisoformat(hora)
        except:
            messages.error(request, "Hora inválida.")
            return redirect('reserva_crear')

        # Médico libre en ese horario
        if Reserva.objects.filter(medico=medico, fecha=fecha, hora=hora).exists():
            messages.error(request, "El médico ya tiene una reserva asignada en ese horario.")
            return redirect('reserva_crear')

        # --- Crear reserva ---
        reserva = Reserva.objects.create(
            paciente=request.user,
            medico=medico,
            fecha=fecha,
            hora=hora,
            especialidad=especialidad,
            estado='Pendiente'
        )

        Bitacora.objects.create(usuario=request.user, reserva=reserva, accion="Crear")
        messages.success(request, "Reserva creada correctamente.")
        return redirect('reserva_listar')

    return render(request, 'paginas/reservas/reserva_crear.html', {
        'medicos': medicos,
        'especialidades': Reserva.ESPECIALIDADES
    })


def reserva_listar(request):
    rol = request.user.perfil.rol.nombre

    # Base queryset
    if rol == "Administrador":
        reservas = Reserva.objects.all()
    elif rol == "Medico":
        reservas = Reserva.objects.filter(medico=request.user)
    else:
        reservas = Reserva.objects.filter(paciente=request.user)

    estado = request.GET.get("estado")
    especialidad = request.GET.get("especialidad")
    medico = request.GET.get("medico")
    ordenar = request.GET.get("orden")

    if estado:
        reservas = reservas.filter(estado=estado)
    if especialidad:
        reservas = reservas.filter(especialidad=especialidad)
    if medico and rol == "Administrador":
        reservas = reservas.filter(medico_id=medico)

    opciones_orden = {
    "id_asc": "id",
    "id_desc": "-id",
    "paciente_asc": "paciente__username",
    "paciente_desc": "-paciente__username",
    "medico_asc": "medico__username",
    "medico_desc": "-medico__username",
    "especialidad_asc": "especialidad",
    "especialidad_desc": "-especialidad",
    "fecha_asc": "fecha",
    "fecha_desc": "-fecha",
    "hora_asc": "hora",
    "hora_desc": "-hora",
    "estado_asc": "estado",
    "estado_desc": "-estado",
}


    reservas = reservas.order_by(opciones_orden.get(ordenar, "fecha"))

    return render(request, "paginas/reservas/reserva_listar.html", {
        "reservas": reservas,
        "medicos": User.objects.filter(perfil__rol__nombre="Medico"),
        "especialidades": Reserva.ESPECIALIDADES,
        "Reserva": Reserva,   # ← IMPORTANTE PARA MOSTRAR ESTADOS
        "rol": rol,
        "f_estado": estado,
        "f_especialidad": especialidad,
        "f_medico": medico,
        "f_orden": ordenar,
    })


def reserva_editar(request, id):
    reserva = Reserva.objects.get(id=id)
    rol = request.user.perfil.rol.nombre

    # =====================================================
    # PERMISOS SEGÚN ROL
    # =====================================================
    if rol == 'Paciente' and reserva.paciente != request.user:
        messages.error(request, "No puedes editar reservas de otro usuario.")
        return redirect('reserva_listar')

    if rol == 'Medico' and reserva.medico != request.user:
        messages.error(request, "No puedes editar reservas de otro médico.")
        return redirect('reserva_listar')

    medicos = User.objects.filter(perfil__rol__nombre='Medico')

    # =====================================================
    # MÉTODO POST
    # =====================================================
    if request.method == 'POST':

        # =====================================================
        # 1) MÉDICO SOLO CAMBIA EL ESTADO
        # =====================================================
        if rol == 'Medico':
            nuevo_estado = request.POST.get('estado')

            if not nuevo_estado:
                messages.error(request, "Debes seleccionar un estado válido.")
                return redirect('reserva_editar', id=id)

            reserva.estado = nuevo_estado
            reserva.save()

            Bitacora.objects.create(
                usuario=request.user,
                reserva=reserva,
                accion="Editar estado (médico)"
            )

            messages.success(request, "Estado actualizado correctamente.")
            return redirect('reserva_listar')

        # =====================================================
        # 2) PACIENTE o ADMINISTRADOR (editar todo)
        # =====================================================
        medico_id = request.POST.get('medico')
        fecha = request.POST.get('fecha')
        hora = request.POST.get('hora')
        especialidad = request.POST.get('especialidad')

        # ----------------------------------
        # VALIDAR MÉDICO
        # ----------------------------------
        try:
            medico = User.objects.get(id=medico_id, perfil__rol__nombre="Medico")
        except User.DoesNotExist:
            messages.error(request, "El médico seleccionado no existe.")
            return redirect('reserva_editar', id=id)

        # ----------------------------------
        # VALIDAR FECHA
        # ----------------------------------
        try:
            fecha_obj = date.fromisoformat(fecha)
            if fecha_obj < date.today():
                messages.error(request, "La fecha no puede ser en el pasado.")
                return redirect('reserva_editar', id=id)
        except:
            messages.error(request, "La fecha ingresada no es válida.")
            return redirect('reserva_editar', id=id)

        # ----------------------------------
        # VALIDAR HORA
        # ----------------------------------
        try:
            hora_obj = time.fromisoformat(hora)
        except:
            messages.error(request, "La hora ingresada no es válida.")
            return redirect('reserva_editar', id=id)

        # ----------------------------------
        # VALIDAR CHOQUE DE HORARIO
        # ----------------------------------
        choque = Reserva.objects.filter(
            medico=medico,
            fecha=fecha,
            hora=hora
        ).exclude(id=reserva.id)

        if choque.exists():
            messages.error(request, "El médico ya tiene una reserva en ese horario.")
            return redirect('reserva_editar', id=id)

        # =====================================================
        # GUARDAR CAMBIOS
        # =====================================================
        reserva.medico = medico
        reserva.fecha = fecha
        reserva.hora = hora
        reserva.especialidad = especialidad

        # Admin puede cambiar estado adicionalmente
        if rol == 'Administrador':
            nuevo_estado = request.POST.get('estado', reserva.estado)
            reserva.estado = nuevo_estado

        reserva.save()

        Bitacora.objects.create(
            usuario=request.user,
            reserva=reserva,
            accion="Editar reserva"
        )

        messages.success(request, "Reserva actualizada correctamente.")
        return redirect('reserva_listar')

    # =====================================================
    # GET - CARGAR FORMULARIO
    # =====================================================
    return render(request, 'paginas/reservas/reserva_editar.html', {
        'reserva': reserva,
        'medicos': medicos,
        'rol': rol,
        'especialidades': Reserva.ESPECIALIDADES,
        'hoy': date.today().isoformat(),  # 🟢 evitar fechas pasadas
    })



def reserva_eliminar(request, id):
    reserva = Reserva.objects.get(id=id)
    rol = request.user.perfil.rol.nombre

    if rol == "Paciente" and reserva.paciente != request.user:
        return redirect("reserva_listar")
    if rol == "Medico":
        return redirect("reserva_listar")
    if reserva.estado != "Cancelada":
        messages.error(request, "Solo se pueden eliminar reservas canceladas.")
        return redirect("reserva_listar")

    Bitacora.objects.create(
        usuario=request.user,
        reserva=reserva,
        accion="Eliminar"
    )

    reserva.delete()
    messages.warning(request, "Reserva eliminada correctamente.")
    return redirect("reserva_listar")

@paciente_required
def reserva_cancelar(request, id):
    """
    Cancela una reserva:
    - Paciente puede cancelar SOLO sus propias reservas.
    - Administrador puede cancelar cualquier reserva.
    - Médico NO puede cancelar desde aquí.
    """
    reserva = get_object_or_404(Reserva, id=id)
    rol = request.user.perfil.rol.nombre

    # Solo paciente (dueño) o admin pueden cancelar
    if rol == "Paciente":
        if reserva.paciente != request.user:
            messages.error(request, "No puedes cancelar una reserva que no es tuya.")
            return redirect('reserva_listar')

    elif rol == "Medico":
        # Médicos NO cancelan aquí
        messages.error(request, "No tienes permiso para cancelar reservas aquí.")
        return redirect('reserva_listar')

    # Si ya está cancelada, avisar y redirigir
    if reserva.estado == "Cancelada":
        messages.info(request, "La reserva ya está cancelada.")
        return redirect('reserva_listar')

    # Cambiar estado a "Cancelada" y guardar
    reserva.estado = "Cancelada"
    reserva.save()

    # Registrar en bitácora
    Bitacora.objects.create(
        usuario=request.user,
        reserva=reserva,
        accion="Cancelar"
    )

    messages.warning(request, "Reserva cancelada correctamente.")
    return redirect('reserva_listar')

# ===========================
# DASHBOARD
# ===========================
def dashboard(request):

    total_reservas = Reserva.objects.count()

    reservas_por_estado = Reserva.objects.values("estado").annotate(total=Count("id"))

    medicos_citas = (
        User.objects.filter(perfil__rol__nombre="Medico")
        .annotate(total=Count("reservas_medico"))
        .order_by("-total")[:5]
    )

    ultimo_7 = date.today() - timedelta(days=7)
    reservas_7_dias = Reserva.objects.filter(fecha__gte=ultimo_7).count()
    promedio_dia = reservas_7_dias / 7

    reservas = Reserva.objects.all().order_by("fecha", "hora")

    return render(request, "paginas/dashboard.html", {
        "total_reservas": total_reservas,
        "reservas_por_estado": reservas_por_estado,
        "medicos_citas": medicos_citas,
        "promedio_dia": round(promedio_dia, 1),
        "medicos_all": User.objects.filter(perfil__rol__nombre="Medico"),
        "reservas": reservas,
        "Reserva": Reserva,
    })


# ===========================
# AJAX FILTRO
# ===========================
def reservas_filter_ajax(request):

    rol = request.user.perfil.rol.nombre

    # ======== BASE SEGÚN ROL ========
    if rol == "Administrador":
        qs = Reserva.objects.select_related("paciente", "medico").all()
    elif rol == "Medico":
        qs = Reserva.objects.select_related("paciente", "medico").filter(medico=request.user)
    else:  # Paciente
        qs = Reserva.objects.select_related("paciente", "medico").filter(paciente=request.user)

    # ======== PARÁMETROS DE FILTRO ========
    medico = request.GET.get('medico')
    estado = request.GET.get('estado')
    especialidad = request.GET.get('especialidad')
    fecha_desde = request.GET.get('fecha_desde')
    fecha_hasta = request.GET.get('fecha_hasta')
    q = request.GET.get('q')

    # ======== FILTROS ========
    if rol == "Administrador" and medico:  # solo admin puede ver todos
        qs = qs.filter(medico_id=medico)

    if estado:
        qs = qs.filter(estado=estado)

    if especialidad:
        qs = qs.filter(especialidad=especialidad)

    if fecha_desde:
        qs = qs.filter(fecha__gte=fecha_desde)

    if fecha_hasta:
        qs = qs.filter(fecha__lte=fecha_hasta)

    if q:
        qs = qs.filter(
            models.Q(paciente__username__icontains=q) |
            models.Q(medico__username__icontains=q) |
            models.Q(especialidad__icontains=q)
        )

    qs = qs.order_by('fecha', 'hora')[:200]  # límite por seguridad

    html = render_to_string('paginas/partials/_reserva_table_body.html', {'reservas': qs})
    return JsonResponse({'ok': True, 'html': html})



# ===========================
# BITÁCORA
# ===========================
def bitacora_listar(request):
    if request.user.perfil.rol.nombre != "Administrador":
        return redirect("inicio")

    logs = Bitacora.objects.select_related("usuario", "reserva").order_by("-fecha")

    return render(request, "paginas/bitacora_listar.html", {
        "logs": logs
    })
