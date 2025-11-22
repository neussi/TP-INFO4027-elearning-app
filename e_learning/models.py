from django.db import models

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin

import uuid



class ChoixRoles(models.TextChoices):
    STUDENT = 'student', 'etudiant'
    PROFESSOR = 'professor', 'professeur'
    ADMIN = 'administrator', 'administrateur'

class Semestres(models.TextChoices):
    SEM1 = 'semester 1', 'semestre 1'
    SEM2 = 'semester 2', 'semestre 2'


class Level(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=True)
    name = models.CharField(max_length=255, null=False, verbose_name="Niveau")

class  Person(AbstractBaseUser, PermissionsMixin):

    # vos champs ...

    groups = models.ManyToManyField(
        'auth.Group',
        related_name='person_set',  # changer le nom pour éviter le conflit avec auth.User
        blank=True,
        help_text='The groups this user belongs to.',
        verbose_name='groups',
    )

    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='person_set',  # changer aussi ici
        blank=True,
        help_text='Specific permissions for this user.',
        verbose_name='user permissions',
    )



    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=True)
    name = models.CharField(max_length=255, verbose_name="Nom")
    prenom = models.CharField(max_length=255, verbose_name="Prenom")
    birthday = models.DateField(null=True, verbose_name="Date")

    role = models.CharField(max_length=255, choices=ChoixRoles.choices, default=ChoixRoles.STUDENT)

    level = models.ForeignKey(Level, on_delete=models.CASCADE, related_name="niveau" )
    phone = models.CharField(max_length=255, default="+237650970526", null=False)
    email = models.EmailField(max_length=200,  unique=True, null=False)
    password = models.CharField(max_length=255, verbose_name="Mot de passe")


class Subject(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=True)
    name = models.CharField(max_length=255, verbose_name="Nom")
    code = models.IntegerField(verbose_name="Code")
    coefficient = models.IntegerField(verbose_name="Coefficient")
    semester = models.CharField(max_length=255, default=Semestres.SEM1 )


class Lesson(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=True)
    intutile = models.CharField(max_length=255, verbose_name="Intitule")
    type_of_document = models.CharField(max_length=255, verbose_name="Type de document")

class Comment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=True)


