"""Django Admin for integration models"""
from django.contrib import admin
from .models import IntegrationProvider, Connector, Artifact, ConnectorSyncLog, Finding


@admin.register(IntegrationProvider)
class IntegrationProviderAdmin(admin.ModelAdmin):
    list_display = ['name', 'type', 'slug', 'is_active']
    list_filter = ['type', 'is_active']
    search_fields = ['name', 'slug']
    readonly_fields = ['id']


@admin.register(Connector)
class ConnectorAdmin(admin.ModelAdmin):
    list_display = ['name', 'provider', 'status', 'tenant_id', 'health_status', 'created_at']
    list_filter = ['status', 'health_status', 'provider__type', 'sync_enabled']
    search_fields = ['name', 'slug', 'tenant_id']
    readonly_fields = ['id', 'tenant_id', 'created_by_user_id', 'created_at', 'updated_at', 'validated_at']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('id', 'name', 'slug', 'description', 'provider', 'status')
        }),
        ('Tenant Info', {
            'fields': ('tenant_id', 'workspace_id', 'project_id', 'created_by_user_id')
        }),
        ('Configuration', {
            'fields': ('auth_method', 'encrypted_credentials', 'configuration', 'provider_mode', 'evidence_urls')
        }),
        ('Sync Settings', {
            'fields': ('sync_enabled', 'sync_interval_minutes', 'last_sync_at', 'next_sync_at')
        }),
        ('Health', {
            'fields': ('health_status', 'last_health_check_at', 'consecutive_failures')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'validated_at')
        }),
    )


@admin.register(Artifact)
class ArtifactAdmin(admin.ModelAdmin):
    list_display = ['name', 'connector', 'mime_type', 'size', 'created_at']
    list_filter = ['mime_type', 'created_at']
    search_fields = ['name', 'provider_artifact_id', 'checksum']
    readonly_fields = ['id', 'created_at']


@admin.register(ConnectorSyncLog)
class ConnectorSyncLogAdmin(admin.ModelAdmin):
    list_display = ['connector', 'status', 'started_at', 'completed_at', 'records_fetched', 'records_created']
    list_filter = ['status', 'started_at']
    search_fields = ['connector__name', 'error_message']
    readonly_fields = ['id', 'started_at']
    
    def has_add_permission(self, request):
        return False


@admin.register(Finding)
class FindingAdmin(admin.ModelAdmin):
    list_display = ['title', 'severity', 'status', 'connector', 'source_type', 'discovered_at']
    list_filter = ['severity', 'status', 'source_type', 'asset_type', 'discovered_at']
    search_fields = ['title', 'description', 'asset_identifier', 'vuln_signature']
    readonly_fields = ['id', 'vuln_signature', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('id', 'title', 'description', 'severity', 'status')
        }),
        ('Source', {
            'fields': ('connector', 'artifact', 'source_type', 'artifact_uri', 'report_id', 'evidence_refs')
        }),
        ('Asset', {
            'fields': ('asset_type', 'asset_identifier')
        }),
        ('Deduplication', {
            'fields': ('vuln_signature',)
        }),
        ('Timestamps', {
            'fields': ('discovered_at', 'created_at', 'updated_at')
        }),
    )
