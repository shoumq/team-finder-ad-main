from http import HTTPStatus

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from team_finder.utils import paginate_queryset

from .forms import ProjectForm
from .models import Project


def project_list(request):
    queryset = Project.objects.select_related("owner").prefetch_related(
        "participants",
        "favorited_by",
    )
    projects = paginate_queryset(request, queryset)
    return render(request, "projects/project_list.html", {"projects": projects})


def project_detail(request, project_id):
    queryset = Project.objects.select_related("owner").prefetch_related(
        "participants",
        "favorited_by",
    )
    project = get_object_or_404(queryset, id=project_id)
    return render(request, "projects/project-details.html", {"project": project})


@login_required
def favorite_projects(request):
    queryset = request.user.favorites.select_related("owner").prefetch_related(
        "participants",
        "favorited_by",
    )
    projects = paginate_queryset(request, queryset)
    return render(request, "projects/favorite_projects.html", {"projects": projects})


@login_required
def create_project(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            return redirect("projects:detail", project_id=project.id)
    else:
        form = ProjectForm()
    return render(request, "projects/create-project.html", {"form": form, "is_edit": False})


@login_required
def edit_project(request, project_id):
    project = get_object_or_404(Project, id=project_id, owner=request.user)
    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            return redirect("projects:detail", project_id=project.id)
    else:
        form = ProjectForm(instance=project)
    return render(request, "projects/create-project.html", {"form": form, "is_edit": True})


@login_required
@require_POST
def complete_project(request, project_id):
    project = Project.objects.filter(id=project_id, owner=request.user).first()
    if project is None:
        return JsonResponse({"error": "Project not found"}, status=HTTPStatus.NOT_FOUND)

    project.status = Project.STATUS_CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok"})


@login_required
@require_POST
def toggle_participate(request, project_id):
    project = Project.objects.filter(id=project_id).first()
    if project is None:
        return JsonResponse({"error": "Project not found"}, status=HTTPStatus.NOT_FOUND)

    user = request.user
    if user == project.owner:
        return JsonResponse(
            {"status": "error", "message": "Owner cannot join their own project"},
            status=HTTPStatus.BAD_REQUEST,
        )
    if project.status == Project.STATUS_CLOSED:
        return JsonResponse(
            {"status": "error", "message": "Cannot join a completed project"},
            status=HTTPStatus.BAD_REQUEST,
        )

    is_participant = project.participants.filter(id=user.id).exists()
    if is_participant:
        project.participants.remove(user)
    else:
        project.participants.add(user)
    return JsonResponse({"status": "ok", "participant": not is_participant})


@login_required
@require_POST
def toggle_favorite(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    is_favorite = project.favorited_by.filter(id=request.user.id).exists()
    if is_favorite:
        project.favorited_by.remove(request.user)
    else:
        project.favorited_by.add(request.user)
    return JsonResponse({"status": "ok", "favorite": not is_favorite})
