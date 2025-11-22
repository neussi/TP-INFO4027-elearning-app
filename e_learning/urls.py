from django.urls import path
from .views import *
urlpatterns = [
    path('JP/',fonction),
    path('INF311/',INF311),
    path('informatique/',informatique),
    path('niveau1/',niveau1),
    path('niveau2/',niveau2),
    path('niveau3/',niveau3),
    path('semestre1/',semestre1),
    path('semestre2/',semestre2),
    path('utilisateur/',utilisateur),
    path('',accueil),
]
