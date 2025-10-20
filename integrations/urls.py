"""URL Configuration for integrations app"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'integration-providers', views.IntegrationProviderViewSet, basename='integration-provider')
router.register(r'connectors', views.ConnectorViewSet, basename='connector')
router.register(r'findings', views.FindingViewSet, basename='finding')

urlpatterns = [
    path('healthz', views.healthz, name='healthz'),
    path('readyz', views.readyz, name='readyz'),
    path('pioneer/webhook', views.pioneer_webhook, name='pioneer-webhook'),
    path('compliance/workflow', views.ComplianceWorkflowView.as_view(), name='compliance-workflow'),
    path('connector-orchestration/plextrac/<str:action>', views.PlextracConnectorOrchestrationView.as_view(), name='plextrac-orchestration'),
    path('', include(router.urls)),
]
