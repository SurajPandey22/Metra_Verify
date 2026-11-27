"""Authentication views for MetraVerify."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from verification.utils import log_audit

from .forms import ApplicantRegistrationForm, LoginForm


def login_view(request):
    if request.user.is_authenticated:
        return redirect("verification:dashboard_redirect")

    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        if not form.cleaned_data.get("remember_me"):
            request.session.set_expiry(0)
        log_audit(request, user, "LOGIN", "User", user.pk, f"{user.username} signed in.")
        messages.success(request, f"Welcome back, {user.display_name}.")
        next_url = request.POST.get("next") or request.GET.get("next")
        if next_url:
            return redirect(next_url)
        return redirect("verification:dashboard_redirect")

    return render(request, "accounts/login.html", {"form": form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("verification:dashboard_redirect")

    form = ApplicantRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        log_audit(request, user, "REGISTER", "User", user.pk, f"New applicant registered: {user.username}")
        messages.success(request, "Account created successfully. Welcome to MetraVerify!")
        return redirect("verification:applicant_dashboard")

    return render(request, "accounts/register.html", {"form": form})


@require_POST
def logout_view(request):
    if request.user.is_authenticated:
        log_audit(request, request.user, "LOGOUT", "User", request.user.pk, f"{request.user.username} signed out.")
    logout(request)
    messages.info(request, "You have been signed out securely.")
    return redirect("verification:landing")
