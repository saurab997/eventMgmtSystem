"""
URL configuration for EMS project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.models import User
from django.contrib import messages
from django.shortcuts import redirect


class CustomPasswordResetView(auth_views.PasswordResetView):
    """
    Extends Django's built-in view to:
    1. Show a friendly error when the email isn't registered (instead of silent nothing).
    2. Ensure the reset link uses the correct host:port from the request.
    """
    template_name = 'password_reset.html'

    def form_valid(self, form):
        email = form.cleaned_data.get('email', '').strip()
        if not User.objects.filter(email__iexact=email, is_active=True).exists():
            messages.error(
                self.request,
                "No account is registered with that email address."
            )
            return redirect('password_reset')
        # Pass domain explicitly so the link always has the right host:port
        opts = {
            'use_https': self.request.is_secure(),
            'domain_override': self.request.get_host(),  # e.g. localhost:8000
            'from_email': None,
            'request': self.request,
            'email_template_name': 'registration/password_reset_email.html',
            'subject_template_name': 'registration/password_reset_subject.txt',
            'html_email_template_name': None,
            'extra_email_context': None,
        }
        form.save(**opts)
        return super(auth_views.PasswordResetView, self).form_valid(form)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('home.urls')),
    path('tinymce/', include('tinymce.urls')),
    path('accounts/', include('accounts.urls')),

    # Django built-in password reset flow
    path('accounts/password-reset/',
         CustomPasswordResetView.as_view(),
         name='password_reset'),
    path('accounts/password-reset/done/',
         auth_views.PasswordResetDoneView.as_view(template_name='password_reset_done.html'),
         name='password_reset_done'),
    path('accounts/password-reset-confirm/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(template_name='password_reset_confirm.html'),
         name='password_reset_confirm'),
    path('accounts/password-reset-complete/',
         auth_views.PasswordResetCompleteView.as_view(template_name='password_reset_complete.html'),
         name='password_reset_complete'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
