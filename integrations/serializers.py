"""DRF Serializers for integration models"""
from rest_framework import serializers
from .models import IntegrationProvider, Connector, Artifact, ConnectorSyncLog, Finding


class IntegrationProviderSerializer(serializers.ModelSerializer):
    """Serializer for integration providers"""
    class Meta:
        model = IntegrationProvider
        fields = [
            'id', 'type', 'name', 'slug', 'api_base_url', 'documentation_url',
            'supported_auth_methods', 'field_mappings', 'default_sync_interval_minutes',
            'validation_timeout_seconds', 'is_active'
        ]
        read_only_fields = ['id']


class ConnectorSerializer(serializers.ModelSerializer):
    """Serializer for connectors"""
    provider_name = serializers.CharField(source='provider.name', read_only=True)
    provider_type = serializers.CharField(source='provider.type', read_only=True)
    
    class Meta:
        model = Connector
        fields = [
            'id', 'tenant_id', 'workspace_id', 'project_id', 'created_by_user_id',
            'provider', 'provider_name', 'provider_type', 'name', 'slug', 'description',
            'status', 'configuration', 'auth_method', 'encrypted_credentials',
            'provider_mode', 'evidence_urls', 'sync_enabled', 'sync_interval_minutes',
            'last_sync_at', 'next_sync_at', 'health_status', 'last_health_check_at',
            'consecutive_failures', 'created_at', 'updated_at', 'validated_at'
        ]
        read_only_fields = ['id', 'tenant_id', 'created_by_user_id', 'status', 'last_sync_at',
                           'next_sync_at', 'health_status', 'last_health_check_at',
                           'consecutive_failures', 'created_at', 'updated_at', 'validated_at']


class ArtifactSerializer(serializers.ModelSerializer):
    """Serializer for artifacts"""
    class Meta:
        model = Artifact
        fields = [
            'id', 'connector', 'provider_artifact_id', 'name', 'mime_type',
            'size', 'storage_uri', 'checksum', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class ConnectorSyncLogSerializer(serializers.ModelSerializer):
    """Serializer for sync logs"""
    duration_seconds = serializers.SerializerMethodField()
    
    class Meta:
        model = ConnectorSyncLog
        fields = [
            'id', 'connector', 'started_at', 'completed_at', 'duration_seconds',
            'status', 'records_fetched', 'records_created', 'records_updated',
            'records_failed', 'error_message'
        ]
        read_only_fields = ['id', 'started_at']
    
    def get_duration_seconds(self, obj):
        if obj.completed_at and obj.started_at:
            return int((obj.completed_at - obj.started_at).total_seconds())
        return None


class FindingSerializer(serializers.ModelSerializer):
    """Serializer for findings"""
    connector_name = serializers.CharField(source='connector.name', read_only=True)
    
    class Meta:
        model = Finding
        fields = [
            'id', 'connector', 'connector_name', 'artifact', 'title', 'description',
            'severity', 'status', 'source_type', 'artifact_uri', 'report_id',
            'evidence_refs', 'asset_type', 'asset_identifier', 'vuln_signature',
            'discovered_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'vuln_signature', 'created_at', 'updated_at']

