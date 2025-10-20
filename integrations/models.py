"""Integration lifecycle management models"""
from django.db import models
from django_fsm import FSMField, transition
import uuid
import hashlib
import json


class UUIDModel(models.Model):
    """Base model with UUID primary key"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    class Meta:
        abstract = True


class IntegrationType(models.TextChoices):
    """Security tool integration types"""
    SAST = "sast", "Static Application Security Testing"
    DAST = "dast", "Dynamic Application Security Testing"
    SCA = "sca", "Software Composition Analysis"
    CLOUD = "cloud", "Cloud Security"
    CONTAINER = "container", "Container Security"
    API_SECURITY = "api_security", "API Security"
    IAC = "iac", "Infrastructure as Code"
    SECRETS = "secrets", "Secret Scanning"
    THREAT_MODELING = "threat_modeling", "Threat Modeling"
    CODE_REVIEW = "code_review", "Code Review"
    PEN_TEST = "pen_test", "Penetration Testing"
    PTAAS = "ptaas", "PTaaS"
    RED_TEAM = "red_team", "Red Teaming"
    BUG_BOUNTY = "bug_bounty", "Bug Bounty/VDP"
    COMMUNICATION = "communication", "ChatOps & Incident Management"
    COMPLIANCE = "compliance", "GRC & Policy Management"
    SIEM = "siem", "SIEM & Detection Systems"


class IntegrationProvider(UUIDModel):
    """Catalog of available integration providers"""
    type = models.CharField(max_length=32, choices=IntegrationType.choices)
    name = models.CharField(max_length=128)
    slug = models.SlugField(unique=True)
    api_base_url = models.URLField(blank=True)
    documentation_url = models.URLField(blank=True)
    supported_auth_methods = models.JSONField(default=list)
    field_mappings = models.JSONField(default=dict)
    default_sync_interval_minutes = models.IntegerField(default=60)
    validation_timeout_seconds = models.IntegerField(default=30)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ('name',)
    
    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"


class Connector(UUIDModel):
    """Integration connector instance"""
    # References to Aegis entities (UUID only, no ForeignKeys)
    tenant_id = models.UUIDField(db_index=True)
    workspace_id = models.UUIDField(null=True, blank=True, db_index=True)
    project_id = models.UUIDField(null=True, blank=True)
    created_by_user_id = models.UUIDField()
    
    # Connector details
    provider = models.ForeignKey(IntegrationProvider, on_delete=models.PROTECT)
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255)
    description = models.TextField(blank=True)
    
    # FSM State
    status = FSMField(default='draft', choices=[
        ('draft', 'Draft'),
        ('validating', 'Validating'),
        ('active', 'Active'),
        ('syncing', 'Syncing'),
        ('healthy', 'Healthy'),
        ('degraded', 'Degraded'),
        ('error', 'Error'),
        ('suspended', 'Suspended'),
        ('rotating_creds', 'Rotating Credentials'),
        ('decommissioning', 'Decommissioning'),
        ('decommissioned', 'Decommissioned'),
    ])
    
    # Configuration
    configuration = models.JSONField(default=dict)
    auth_method = models.CharField(max_length=32)
    encrypted_credentials = models.TextField()
    provider_mode = models.CharField(max_length=32, choices=[
        ('automated', 'Automated'),
        ('manual', 'Manual'),
        ('hybrid', 'Hybrid'),
    ], default='automated')
    evidence_urls = models.JSONField(default=list)
    
    # Sync config
    sync_enabled = models.BooleanField(default=True)
    sync_interval_minutes = models.IntegerField(default=60)
    last_sync_at = models.DateTimeField(null=True, blank=True)
    next_sync_at = models.DateTimeField(null=True, blank=True)
    
    # Health tracking
    health_status = models.CharField(max_length=32, default='unknown')
    last_health_check_at = models.DateTimeField(null=True, blank=True)
    consecutive_failures = models.IntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    validated_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = (('tenant_id', 'slug'),)
        ordering = ('-created_at',)
    
    def __str__(self):
        return f"{self.name} - {self.status}"
    
    @transition(field=status, source='draft', target='validating')
    def validate(self):
        """Trigger validation workflow"""
        from integrations.tasks import validate_connector
        validate_connector.delay(str(self.id))
    
    @transition(field=status, source='validating', target='active')
    def mark_validated(self):
        """Mark connector as validated"""
        from django.utils import timezone
        self.validated_at = timezone.now()
    
    @transition(field=status, source='validating', target='error')
    def mark_validation_failed(self, error_msg):
        """Mark validation as failed"""
        pass
    
    @transition(field=status, source='active', target='syncing')
    def start_sync(self):
        """Start sync workflow"""
        from integrations.tasks import sync_connector_data
        sync_connector_data.delay(str(self.id))
    
    @transition(field=status, source='syncing', target='healthy')
    def mark_sync_complete(self):
        """Mark sync as complete"""
        from django.utils import timezone
        from datetime import timedelta
        self.last_sync_at = timezone.now()
        self.next_sync_at = timezone.now() + timedelta(minutes=self.sync_interval_minutes)


class Artifact(UUIDModel):
    """Raw artifacts downloaded from providers"""
    connector = models.ForeignKey(Connector, on_delete=models.CASCADE, related_name="artifacts")
    provider_artifact_id = models.CharField(max_length=255, db_index=True)
    name = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=64)
    size = models.IntegerField(default=0)
    storage_uri = models.CharField(max_length=512)
    checksum = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = (('connector', 'provider_artifact_id'),)
        ordering = ('-created_at',)
    
    def __str__(self):
        return f"{self.name} ({self.mime_type})"


class ConnectorSyncLog(UUIDModel):
    """Track sync history for audit and debugging"""
    connector = models.ForeignKey(Connector, on_delete=models.CASCADE, related_name="sync_logs")
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=32, default="running")
    records_fetched = models.IntegerField(default=0)
    records_created = models.IntegerField(default=0)
    records_updated = models.IntegerField(default=0)
    records_failed = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)
    
    class Meta:
        ordering = ('-started_at',)
        indexes = [
            models.Index(fields=['connector', '-started_at']),
            models.Index(fields=['status', '-started_at']),
        ]
    
    def __str__(self):
        return f"{self.connector.name} sync - {self.status}"


class ConnectorMapping(UUIDModel):
    """Maps external provider entities to ASPM entities (Plextrac clients→workspaces, reports→projects)"""
    connector = models.ForeignKey(Connector, on_delete=models.CASCADE, related_name='mappings')
    
    # External provider identifiers
    external_client_id = models.CharField(max_length=255, db_index=True)
    external_client_name = models.CharField(max_length=255)
    external_report_id = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    external_report_name = models.CharField(max_length=255, null=True, blank=True)
    
    # ASPM entity identifiers (UUID only, no ForeignKeys - references to Aegis entities)
    aspm_workspace_id = models.UUIDField(db_index=True)
    aspm_workspace_name = models.CharField(max_length=255)
    aspm_project_id = models.UUIDField(null=True, blank=True, db_index=True)
    aspm_project_name = models.CharField(max_length=255, null=True, blank=True)
    
    # Sync configuration
    auto_sync_enabled = models.BooleanField(default=True)
    sync_findings = models.BooleanField(default=True)
    sync_assets = models.BooleanField(default=False)
    
    # Sync tracking
    last_sync_at = models.DateTimeField(null=True, blank=True)
    last_sync_status = models.CharField(max_length=50, default='PENDING')
    total_findings_synced = models.IntegerField(default=0)
    total_findings_stored = models.IntegerField(default=0)
    total_duplicates = models.IntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = [
            ('connector', 'external_client_id', 'external_report_id')
        ]
        ordering = ('-created_at',)
        indexes = [
            models.Index(fields=['connector', 'auto_sync_enabled']),
            models.Index(fields=['aspm_workspace_id', 'aspm_project_id']),
        ]
    
    def __str__(self):
        if self.external_report_id:
            return f"{self.external_client_name} / {self.external_report_name} → {self.aspm_workspace_name} / {self.aspm_project_name}"
        return f"{self.external_client_name} → {self.aspm_workspace_name}"


class ConnectorSyncJob(UUIDModel):
    """Track async sync jobs for connectors"""
    connector = models.ForeignKey(Connector, on_delete=models.CASCADE, related_name='sync_jobs')
    job_id = models.CharField(max_length=255, unique=True, db_index=True)
    
    status = models.CharField(max_length=50, choices=[
        ('INITIATED', 'Initiated'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('CANCELLED', 'Cancelled')
    ], default='INITIATED')
    
    sync_type = models.CharField(max_length=50, choices=[
        ('initial_full_sync', 'Initial Full Sync'),
        ('incremental', 'Incremental Sync'),
        ('push_only', 'Push Only'),
        ('pull_only', 'Pull Only')
    ], default='initial_full_sync')
    
    # Progress tracking
    total_mappings = models.IntegerField(default=0)
    completed_mappings = models.IntegerField(default=0)
    failed_mappings = models.IntegerField(default=0)
    
    # Results
    total_findings_synced = models.IntegerField(default=0)
    total_findings_stored = models.IntegerField(default=0)
    total_duplicates = models.IntegerField(default=0)
    total_errors = models.IntegerField(default=0)
    
    # Metadata
    mappings_data = models.JSONField(default=list, help_text='List of mapping IDs being synced')
    error_details = models.JSONField(default=dict, help_text='Detailed error messages')
    sync_summary = models.JSONField(default=dict, help_text='Per-mapping sync statistics')
    
    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.IntegerField(null=True, blank=True)
    
    class Meta:
        ordering = ('-started_at',)
        indexes = [
            models.Index(fields=['connector', '-started_at']),
            models.Index(fields=['status', '-started_at']),
            models.Index(fields=['job_id']),
        ]
    
    def __str__(self):
        return f"{self.connector.name} - {self.sync_type} - {self.status}"
    
    def calculate_progress(self):
        """Calculate sync progress percentage"""
        if self.total_mappings == 0:
            return 0
        return int((self.completed_mappings / self.total_mappings) * 100)


class Finding(UUIDModel):
    """Normalized security findings from integrations"""
    connector = models.ForeignKey(Connector, on_delete=models.CASCADE, related_name='findings')
    artifact = models.ForeignKey(Artifact, null=True, on_delete=models.SET_NULL)
    
    # Core fields
    title = models.CharField(max_length=512)
    description = models.TextField()
    severity = models.CharField(max_length=32)  # critical, high, medium, low, info
    status = models.CharField(max_length=32)  # open, in_progress, resolved, false_positive
    
    # Source tracking
    source_type = models.CharField(max_length=64)  # sast, pentest, code_review, etc.
    artifact_uri = models.CharField(max_length=512, blank=True)
    report_id = models.CharField(max_length=255, blank=True)
    evidence_refs = models.JSONField(default=list)  # Links to evidence/screenshots
    
    # Asset mapping
    asset_type = models.CharField(max_length=64)  # repo, service, host, etc.
    asset_identifier = models.CharField(max_length=512)
    
    # Idempotency: stable signature for deduplication
    vuln_signature = models.CharField(max_length=512, db_index=True)
    
    # Timestamps
    discovered_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Pioneer export tracking
    exported_to_pioneer = models.BooleanField(
        default=False,
        db_index=True,
        help_text='Whether this finding has been exported to PIONEER'
    )
    exported_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='When this finding was exported to PIONEER'
    )
    pioneer_batch_id = models.CharField(
        max_length=255,
        blank=True,
        help_text='PIONEER batch ID for traceability'
    )
    
    class Meta:
        unique_together = (('connector', 'vuln_signature', 'asset_identifier'),)
        ordering = ('-discovered_at',)
    
    def __str__(self):
        return f"{self.title} - {self.severity}"
    
    def save(self, *args, **kwargs):
        """Auto-generate vuln_signature if not set (idempotency)"""
        if not self.vuln_signature:
            self.vuln_signature = self._generate_signature()
        super().save(*args, **kwargs)
    
    def _generate_signature(self):
        """Generate stable signature for deduplication"""
        sig_data = json.dumps({
            'title': self.title,
            'severity': self.severity,
            'asset_identifier': self.asset_identifier,
            'source_type': self.source_type,
        }, sort_keys=True)
        return hashlib.sha256(sig_data.encode()).hexdigest()


class ConnectorMapping(UUIDModel):
    """Mapping between external tool entities and ASPM entities"""
    connector = models.ForeignKey(Connector, on_delete=models.CASCADE, related_name='mappings')
    
    # External tool identifiers (Plextrac)
    external_client_id = models.CharField(max_length=255, db_index=True)
    external_client_name = models.CharField(max_length=255)
    external_report_id = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    external_report_name = models.CharField(max_length=255, null=True, blank=True)
    
    # ASPM identifiers (UUID only, no ForeignKeys)
    aspm_workspace_id = models.UUIDField(db_index=True)
    aspm_workspace_name = models.CharField(max_length=255)
    aspm_project_id = models.UUIDField(null=True, blank=True, db_index=True)
    aspm_project_name = models.CharField(max_length=255, null=True, blank=True)
    
    # Sync tracking
    auto_sync_enabled = models.BooleanField(default=True)
    last_sync_at = models.DateTimeField(null=True, blank=True)
    last_sync_status = models.CharField(max_length=50, default='PENDING')
    total_findings_synced = models.IntegerField(default=0)
    total_findings_stored = models.IntegerField(default=0)
    
    # Metadata
    mapping_metadata = models.JSONField(default=dict)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = [
            ('connector', 'external_client_id', 'external_report_id')
        ]
        ordering = ('-created_at',)
    
    def __str__(self):
        return f"{self.external_client_name} → {self.aspm_workspace_name}"


class ConnectorSyncJob(UUIDModel):
    """Track sync job progress for orchestration"""
    connector = models.ForeignKey(Connector, on_delete=models.CASCADE, related_name='sync_jobs')
    job_id = models.CharField(max_length=255, unique=True, db_index=True)
    status = models.CharField(max_length=50, choices=[
        ('INITIATED', 'Initiated'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('CANCELLED', 'Cancelled')
    ], default='INITIATED')
    sync_type = models.CharField(max_length=50)  # 'initial_full_sync', 'incremental', 'push_only'
    
    # Progress tracking
    total_mappings = models.IntegerField(default=0)
    completed_mappings = models.IntegerField(default=0)
    failed_mappings = models.IntegerField(default=0)
    
    # Results
    total_findings_synced = models.IntegerField(default=0)
    total_findings_stored = models.IntegerField(default=0)
    total_duplicates = models.IntegerField(default=0)
    
    # Metadata
    mappings_data = models.JSONField(default=list)  # Store which mappings are being synced
    error_details = models.JSONField(default=dict)
    
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.IntegerField(null=True, blank=True)
    
    class Meta:
        ordering = ('-started_at',)
        indexes = [
            models.Index(fields=['connector', '-started_at']),
            models.Index(fields=['status', '-started_at']),
        ]
    
    def __str__(self):
        return f"{self.connector.name} sync job - {self.status}"
    
    def calculate_duration(self):
        """Calculate and update duration in seconds"""
        if self.completed_at and self.started_at:
            self.duration_seconds = int((self.completed_at - self.started_at).total_seconds())
            self.save(update_fields=['duration_seconds'])
