from django.urls import include, path


urlpatterns = [
    path('', include('transport.urls')),
    path('payments/', include('payments.urls')),
    path('guichet/', include('guichet.urls')),
    path('compagnie/', include('guichet.company_urls')),
    path('ai/', include('ai_assistant.urls')),
]
