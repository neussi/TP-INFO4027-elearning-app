from django.shortcuts import render

# Create your views here.
def fonction(request):
    return render(request,"hello.html")


def INF311(request):
    return render(request,"pages/INF311.html")


def niveau1(request):
    return render(request,"pages/niveau1.html")
def niveau2(request):
    return render(request,"pages/niveau2.html")
def niveau3(request):
    return render(request,"pages/niveau3.html")
def semestre1(request):
    return render(request,"pages/semestre1.html")
def semestre2(request):
    return render(request,"pages/semestre2.html")
def informatique(request):
    return render(request,"pages/informatique.html")

def utilisateur(request):
    return render(request,"pages/utilisateur.html")
def accueil(request):
    return render(request,"pages/accueil.html")
