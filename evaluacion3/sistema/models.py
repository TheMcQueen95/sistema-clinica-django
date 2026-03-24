from django.db import models
from django.contrib.auth.models import User

# Create your models here.
class Rol(models.Model):
    nombre = models.CharField(max_length=50)

class Perfil(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    rol = models.ForeignKey(Rol, on_delete=models.CASCADE)

class Reserva(models.Model):
    ESTADOS = [
        ('Pendiente', 'Pendiente'),
        ('Confirmada', 'Confirmada'),
        ('En atención', 'En atención'),
        ('Completada', 'Completada'),
        ('Cancelada', 'Cancelada'),
    ]
    ESPECIALIDADES = [
        ('Medicina General', 'Medicina General'),
        ('Odontología', 'Odontología'),
        ('Pediatría', 'Pediatría'),
        ('Cardiología', 'Cardiología'),
        ('Dermatología', 'Dermatología'),
        ('Otorrinolaringología', 'Otorrinolaringología'),
        ('Ginecología', 'Ginecología'),
        ('Traumatología', 'Traumatología'),
        ('Neurología', 'Neurología'),
    ]

    
    paciente = models.ForeignKey(User, related_name='reservas_paciente', on_delete=models.CASCADE)
    medico = models.ForeignKey(User, related_name='reservas_medico', on_delete=models.CASCADE)
    fecha = models.DateField()
    hora = models.TimeField()
    especialidad = models.CharField(
        max_length=100,
        choices=ESPECIALIDADES,
        default='Medicina General'
    )
    estado = models.CharField(max_length=20, choices=ESTADOS, default='Pendiente')

class Bitacora(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    reserva = models.ForeignKey(
    Reserva,
    on_delete=models.SET_NULL,
    null=True,
    blank=True
)

    accion = models.CharField(max_length=50)  # Ej: "Editar", "Eliminar"
    fecha = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.usuario} - {self.accion} - {self.fecha}"
