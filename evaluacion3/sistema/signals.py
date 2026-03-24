from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Perfil, Rol

@receiver(post_save, sender=User)
def crear_perfil(sender, instance, created, **kwargs):
    if created:
        rol_default = Rol.objects.get(nombre='Paciente')
        Perfil.objects.create(user=instance, rol=rol_default)
