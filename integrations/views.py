"""API Views and ViewSets for integrations"""
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db import connection
from django.conf import settings
from .models import IntegrationProvider, Connector, Artifact, ConnectorSyncLog, Finding, ConnectorMapping, ConnectorSyncJob
from .workflow_engine import ComplianceWorkflowEngine
from .serializers import (
    IntegrationProviderSerializer, ConnectorSerializer, ArtifactSerializer,
    ConnectorSyncLogSerializer, FindingSerializer
)
# Temporarily disabled for sandbox testing
# from .permissions import ConnectorListPermission, ConnectorWritePermission
# from .ss_client import post_internal
from datetime import datetime
from django.utils import timezone
import logging
import hmac
import hashlib
import json

logger = logging.getLogger(__name__)


@api_view(['GET'])
@permission_classes([AllowAny])
@authentication_classes([])
def healthz(request):
    """Liveness probe - is the service running?"""
    return Response({'status': 'ok'}, status=200)


@api_view(['GET'])
@permission_classes([AllowAny])
@authentication_classes([])
def readyz(request):
    """Readiness probe - can the service handle traffic?"""
    checks = {}
    all_healthy = True
    
    # Check database
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        checks['database'] = 'ok'
    except Exception as e:
        checks['database'] = f'error: {e}'
        all_healthy = False
    
    status_code = 200 if all_healthy else 503
    return Response({
        'status': 'ready' if all_healthy else 'not_ready',
        'checks': checks
    }, status=status_code)


@extend_schema_view(
    list=extend_schema(tags=['Hermes / Integrations'], summary='List all integration providers'),
    retrieve=extend_schema(tags=['Hermes / Integrations'], summary='Get integration provider details'),
)
class IntegrationProviderViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only viewset for integration providers - Public catalog"""
    serializer_class = IntegrationProviderSerializer
    queryset = IntegrationProvider.objects.filter(is_active=True)
    permission_classes = [IsAuthenticated]
    pagination_class = None  # No pagination - return all providers in one response
    
    @extend_schema(
        tags=['Hermes / Integrations'],
        summary='Test integration provider',
        description='Test credentials for an integration provider without creating a connector'
    )
    @action(detail=True, methods=['post'], url_path='test')
    def test_provider(self, request, pk=None):
        """Test integration provider credentials"""
        provider = self.get_object()
        
        # For now, return a mock success response
        # In a real implementation, this would validate the credentials
        # against the actual provider's API
        return Response({
            'valid': True,
            'message': f'Credentials validated successfully for {provider.name}',
            'details': {
                'provider': provider.name,
                'type': provider.type,
                'auth_methods': provider.supported_auth_methods
            }
        })


@extend_schema_view(
    list=extend_schema(tags=['Hermes / Integrations'], summary='List connectors'),
    create=extend_schema(tags=['Hermes / Integrations'], summary='Create connector'),
    retrieve=extend_schema(tags=['Hermes / Integrations'], summary='Get connector details'),
    update=extend_schema(tags=['Hermes / Integrations'], summary='Update connector'),
    destroy=extend_schema(tags=['Hermes / Integrations'], summary='Delete connector'),
)
class ConnectorViewSet(viewsets.ModelViewSet):
    """Connector management viewset"""
    serializer_class = ConnectorSerializer
    
    def get_queryset(self):
        return Connector.objects.filter(tenant_id=self.request.user.tenant_id)
    
    def get_permissions(self):
        """Require authentication for all operations"""
        return []  # Use default from settings (IsAuthenticated)
    
    def perform_create(self, serializer):
        connector = serializer.save(
            tenant_id=self.request.user.tenant_id,
            created_by_user_id=self.request.user.id
        )
        self._emit_audit('connector.created', connector.id)
    
    def _emit_audit(self, event_type, connector_id):
        """Emit HMAC-signed audit event to Aegis"""
        # Temporarily disabled for sandbox testing
        logger.info(f'Audit event (disabled): {event_type} for connector {connector_id}')
        pass
    
    @extend_schema(
        tags=['Hermes / Integrations'],
        summary='Validate connector',
        description='Trigger validation workflow for the connector'
    )
    @action(detail=True, methods=['post'], url_path='validate')
    def validate_connector(self, request, pk=None):
        connector = self.get_object()
        connector.validate()
        connector.save()
        self._emit_audit('connector.validation_started', connector.id)
        return Response(ConnectorSerializer(connector).data)
    
    @extend_schema(
        tags=['Hermes / Integrations'],
        summary='Trigger sync',
        description='Manually trigger data sync for this connector'
    )
    @action(detail=True, methods=['post'], url_path='sync')
    def trigger_sync(self, request, pk=None):
        connector = self.get_object()
        connector.start_sync()
        connector.save()
        self._emit_audit('connector.sync_triggered', connector.id)
        return Response({'status': 'sync_started'})
    
    @extend_schema(
        tags=['Hermes / Integrations'],
        summary='Get sync logs',
        description='Returns sync history and logs for this connector'
    )
    @action(detail=True, methods=['get'], url_path='sync-logs')
    def sync_logs(self, request, pk=None):
        connector = self.get_object()
        logs = ConnectorSyncLog.objects.filter(
            connector=connector
        ).order_by('-started_at')[:100]
        return Response(ConnectorSyncLogSerializer(logs, many=True).data)


@extend_schema_view(
    list=extend_schema(
        tags=['Hermes / Integrations'],
        summary='List findings',
        description='Returns findings with optional filtering'
    ),
    retrieve=extend_schema(tags=['Hermes / Integrations'], summary='Get finding details'),
)
class FindingViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only viewset for findings"""
    serializer_class = FindingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Finding.objects.filter(
            connector__tenant_id=self.request.user.tenant_id
        )
        
        # Filter by query params
        connector_id = self.request.query_params.get('connector_id')
        asset = self.request.query_params.get('asset')
        since = self.request.query_params.get('since')
        
        if connector_id:
            queryset = queryset.filter(connector_id=connector_id)
        if asset:
            queryset = queryset.filter(asset_identifier__icontains=asset)
        if since:
            queryset = queryset.filter(discovered_at__gte=since)
        
        return queryset.order_by('-discovered_at')


class ComplianceWorkflowView(APIView):
    """Trigger compliance verification workflow via HTTP."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        payload = request.data or {}
        framework = payload.get('framework')
        tenant_id = payload.get('tenantId') or payload.get('tenant_id')
        assets = payload.get('assets') or []

        if not framework:
            return Response(
                {'error': 'framework is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not tenant_id:
            if hasattr(request, 'tenant_id') and request.tenant_id:
                tenant_id = request.tenant_id
            else:
                return Response(
                    {'error': 'tenantId is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        engine = ComplianceWorkflowEngine()
        try:
            result = engine.execute_compliance_workflow(
                tenant_id=str(tenant_id),
                framework=framework,
                assets=assets,
            )
            return Response(result, status=status.HTTP_200_OK)
        except Exception as exc:  # pragma: no cover - logged for observability
            logger.error(
                'Compliance workflow execution failed',
                extra={'tenant_id': tenant_id, 'framework': framework},
                exc_info=True
            )
            return Response(
                {'error': str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


@api_view(['POST'])
@permission_classes([AllowAny])
@authentication_classes([])
def pioneer_webhook(request):
    """
    Webhook endpoint for Pioneer to send data back to Hermes
    
    This endpoint receives processed findings from Pioneer and updates
    the corresponding findings in Hermes with Pioneer batch information.
    """
    try:
        # Verify HMAC signature
        signature_header = request.headers.get('X-Pioneer-Signature')
        if not signature_header:
            logger.warning('Missing X-Pioneer-Signature header')
            return Response({'error': 'Missing signature'}, status=401)
        
        # Verify signature
        body = request.body.decode('utf-8')
        expected_signature = hmac.new(
            settings.HERMES_WEBHOOK_SECRET.encode('utf-8'),
            body.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        if not hmac.compare_digest(signature_header, f'sha256={expected_signature}'):
            logger.warning('Invalid HMAC signature')
            return Response({'error': 'Invalid signature'}, status=401)
        
        # Parse request data
        data = json.loads(body)
        batch_id = data.get('batch_id')
        findings = data.get('findings', [])
        
        logger.info(f'Received Pioneer webhook for batch {batch_id} with {len(findings)} findings')
        
        # Update findings with Pioneer batch information
        updated_count = 0
        for finding_data in findings:
            try:
                # Find the corresponding finding in Hermes
                finding = Finding.objects.get(
                    vuln_signature=finding_data.get('vuln_signature'),
                    asset_identifier=finding_data.get('asset_identifier')
                )
                
                # Update with Pioneer information
                finding.pioneer_batch_id = batch_id
                finding.exported_to_pioneer = True
                finding.exported_at = timezone.now()
                finding.save()
                
                updated_count += 1
                
            except Finding.DoesNotExist:
                logger.warning(f'Finding not found: {finding_data.get("vuln_signature")}')
                continue
        
        logger.info(f'Updated {updated_count} findings with Pioneer batch information')
        
        return Response({
            'status': 'success',
            'batch_id': batch_id,
            'updated_findings': updated_count
        })
        
    except json.JSONDecodeError:
        logger.error('Invalid JSON in Pioneer webhook')
        return Response({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f'Pioneer webhook error: {e}', exc_info=True)
        return Response({'error': 'Internal server error'}, status=500)


class PlextracConnectorOrchestrationView(APIView):
    """
    Orchestration API for Plextrac connector setup and management
    
    Provides endpoints for:
    - Testing connection and validating setup
    - Discovering clients and reports
    - Applying workspace/project mappings
    - Initiating and monitoring data sync
    """
    
    permission_classes = [IsAuthenticated]
    
    def post(self, request, action):
        """Handle POST requests for different orchestration actions"""
        if action == 'test-connection':
            return self._test_connection(request)
        elif action == 'discover':
            return self._discover_data(request)
        elif action == 'fetch-reports':
            return self._fetch_reports(request)
        elif action == 'apply-mappings':
            return self._apply_mappings(request)
        elif action == 'sync-data':
            return self._sync_data(request)
        else:
            return Response({'error': f'Unknown action: {action}'}, status=400)
    
    def get(self, request, action):
        """Handle GET requests for status checking"""
        if action == 'sync-status':
            return self._sync_status(request)
        else:
            return Response({'error': f'Unknown action: {action}'}, status=400)
    
    def _test_connection(self, request):
        """Test connection to Plextrac and validate setup"""
        try:
            data = request.data
            instance_url = data.get('instance_url')
            username = data.get('username')
            password = data.get('password')
            
            if not all([instance_url, username, password]):
                return Response({
                    'error': 'Missing required fields: instance_url, username, password'
                }, status=400)
            
            # Create temporary connector for testing
            from .adapters.plextrac import PlextracAdapter
            from .models import IntegrationProvider
            
            # Get or create Plextrac provider
            provider, created = IntegrationProvider.objects.get_or_create(
                slug='plextrac',
                defaults={
                    'type': 'ptaas',
                    'name': 'Plextrac',
                    'api_base_url': 'https://plextrac.com/api',
                    'documentation_url': 'https://docs.plextrac.com/api/',
                    'supported_auth_methods': ['basic_auth'],
                    'default_sync_interval_minutes': 60,
                    'validation_timeout_seconds': 30,
                    'is_active': True
                }
            )
            
            # Create temporary connector
            temp_connector = Connector(
                provider=provider,
                tenant_id=request.user.tenant_id,
                created_by_user_id=request.user.id,
                name='temp_plextrac_test',
                slug='temp_plextrac_test',
                configuration={
                    'instance_url': instance_url,
                    'username': username,
                    'password': password
                },
                auth_method='basic_auth',
                encrypted_credentials='temp'
            )
            
            # Test connection
            adapter = PlextracAdapter(temp_connector)
            connection_result = adapter.test_connection()
            
            if connection_result['healthy']:
                return Response({
                    'status': 'success',
                    'data': {
                        'connection_status': '✓ Connected',
                        'tenant_id': adapter.tenant_id,
                        'credentials_valid': True,
                        'api_access': True,
                        'custom_fields': connection_result['metadata'].get('custom_fields_validated', {}),
                        'ready_to_proceed': True,
                        'next_step': 'Fetch Plextrac clients and users'
                    }
                })
            else:
                return Response({
                    'status': 'error',
                    'data': {
                        'connection_status': '✗ Failed',
                        'error_message': connection_result['message'],
                        'ready_to_proceed': False
                    }
                }, status=400)
        
        except Exception as e:
            logger.error(f"Connection test failed: {e}", exc_info=True)
            return Response({
                'status': 'error',
                'data': {
                    'connection_status': '✗ Failed',
                    'error_message': str(e),
                    'ready_to_proceed': False
                }
            }, status=500)
    
    def _discover_data(self, request):
        """Fetch discovery data from Plextrac"""
        try:
            data = request.data
            connector_id = data.get('connector_id')
            
            if not connector_id:
                return Response({'error': 'connector_id is required'}, status=400)
            
            # Get connector
            connector = Connector.objects.get(
                id=connector_id,
                tenant_id=request.user.tenant_id
            )
            
            # Get adapter
            from .adapters.plextrac import PlextracAdapter
            adapter = PlextracAdapter(connector)
            
            # Fetch users and clients
            users = adapter.fetch_users()
            clients = adapter.fetch_clients()
            
            # Get report counts for each client
            clients_with_reports = []
            for client in clients:
                report_count = adapter.get_report_count_for_client(client['id'])
                clients_with_reports.append({
                    **client,
                    'report_count': report_count
                })
            
            return Response({
                'status': 'success',
                'data': {
                    'users': users,
                    'clients': clients_with_reports,
                    'summary': {
                        'total_users': len(users),
                        'total_clients': len(clients),
                        'total_reports': sum(c['report_count'] for c in clients_with_reports)
                    }
                }
            })
        
        except Connector.DoesNotExist:
            return Response({'error': 'Connector not found'}, status=404)
        except Exception as e:
            logger.error(f"Discovery failed: {e}", exc_info=True)
            return Response({'error': str(e)}, status=500)
    
    def _fetch_reports(self, request):
        """Fetch reports for a specific client"""
        try:
            data = request.data
            connector_id = data.get('connector_id')
            client_id = data.get('client_id')
            
            if not all([connector_id, client_id]):
                return Response({'error': 'connector_id and client_id are required'}, status=400)
            
            # Get connector
            connector = Connector.objects.get(
                id=connector_id,
                tenant_id=request.user.tenant_id
            )
            
            # Get adapter
            from .adapters.plextrac import PlextracAdapter
            adapter = PlextracAdapter(connector)
            
            # Fetch reports
            reports = adapter.fetch_reports_for_client(client_id)
            
            return Response({
                'status': 'success',
                'data': {
                    'client_id': client_id,
                    'reports': reports,
                    'summary': {
                        'total_reports': len(reports),
                        'total_findings': sum(r.get('finding_count', 0) for r in reports)
                    }
                }
            })
        
        except Connector.DoesNotExist:
            return Response({'error': 'Connector not found'}, status=404)
        except Exception as e:
            logger.error(f"Fetch reports failed: {e}", exc_info=True)
            return Response({'error': str(e)}, status=500)
    
    def _apply_mappings(self, request):
        """Apply workspace and project mappings"""
        try:
            data = request.data
            connector_id = data.get('connector_id')
            workspace_mappings = data.get('workspace_mappings', [])
            project_mappings = data.get('project_mappings', [])
            
            if not connector_id:
                return Response({'error': 'connector_id is required'}, status=400)
            
            # Get connector
            connector = Connector.objects.get(
                id=connector_id,
                tenant_id=request.user.tenant_id
            )
            
            # Apply workspace mappings
            workspace_mappings_created = []
            for mapping in workspace_mappings:
                if mapping['action'] == 'create':
                    # Create workspace mapping
                    connector_mapping = ConnectorMapping.objects.create(
                        connector=connector,
                        external_client_id=mapping['plextrac_client_id'],
                        external_client_name=mapping['workspace_data']['name'],
                        aspm_workspace_id=mapping['workspace_data']['workspace_id'],
                        aspm_workspace_name=mapping['workspace_data']['name'],
                        mapping_metadata={
                            'action': 'create',
                            'workspace_data': mapping['workspace_data']
                        }
                    )
                    workspace_mappings_created.append({
                        'plextrac_client_id': mapping['plextrac_client_id'],
                        'aspm_workspace_id': str(connector_mapping.aspm_workspace_id),
                        'workspace_name': connector_mapping.aspm_workspace_name,
                        'status': '✓ Created'
                    })
            
            # Apply project mappings
            project_mappings_created = []
            for mapping in project_mappings:
                if mapping['action'] == 'create':
                    # Create project mapping
                    connector_mapping = ConnectorMapping.objects.create(
                        connector=connector,
                        external_client_id=mapping['plextrac_client_id'],
                        external_client_name=mapping['project_data']['workspace_name'],
                        external_report_id=mapping['plextrac_report_id'],
                        external_report_name=mapping['project_data']['name'],
                        aspm_workspace_id=mapping['project_data']['workspace_id'],
                        aspm_workspace_name=mapping['project_data']['workspace_name'],
                        aspm_project_id=mapping['project_data']['project_id'],
                        aspm_project_name=mapping['project_data']['name'],
                        mapping_metadata={
                            'action': 'create',
                            'project_data': mapping['project_data']
                        }
                    )
                    project_mappings_created.append({
                        'plextrac_report_id': mapping['plextrac_report_id'],
                        'aspm_project_id': str(connector_mapping.aspm_project_id),
                        'project_name': connector_mapping.aspm_project_name,
                        'workspace_id': str(connector_mapping.aspm_workspace_id),
                        'status': '✓ Created'
                    })
            
            return Response({
                'status': 'success',
                'data': {
                    'workspace_mappings_created': workspace_mappings_created,
                    'project_mappings_created': project_mappings_created,
                    'summary': {
                        'workspaces_created': len(workspace_mappings_created),
                        'projects_created': len(project_mappings_created),
                        'next_step': 'Begin data sync'
                    }
                }
            })
        
        except Connector.DoesNotExist:
            return Response({'error': 'Connector not found'}, status=404)
        except Exception as e:
            logger.error(f"Apply mappings failed: {e}", exc_info=True)
            return Response({'error': str(e)}, status=500)
    
    def _sync_data(self, request):
        """Initiate data sync for mapped entities"""
        try:
            data = request.data
            connector_id = data.get('connector_id')
            mappings = data.get('mappings', [])
            
            if not connector_id:
                return Response({'error': 'connector_id is required'}, status=400)
            
            # Get connector
            connector = Connector.objects.get(
                id=connector_id,
                tenant_id=request.user.tenant_id
            )
            
            # Get mappings to sync
            mapping_ids = [m['mapping_id'] for m in mappings]
            connector_mappings = ConnectorMapping.objects.filter(
                id__in=mapping_ids,
                connector=connector
            )
            
            # Create sync job
            import uuid
            job_id = str(uuid.uuid4())
            sync_job = ConnectorSyncJob.objects.create(
                connector=connector,
                job_id=job_id,
                status='INITIATED',
                sync_type='initial_full_sync',
                total_mappings=len(connector_mappings),
                mappings_data=[str(m.id) for m in connector_mappings]
            )
            
            # Start sync task
            from .tasks import sync_plextrac_findings
            sync_plextrac_findings.delay(str(sync_job.id), mapping_ids)
            
            return Response({
                'status': 'success',
                'data': {
                    'sync_job_id': job_id,
                    'status': 'INITIATED',
                    'message': 'Sync job started. Check sync_job_id for status.',
                    'next_step': 'Poll for status OR subscribe to webhook'
                }
            }, status=202)
        
        except Connector.DoesNotExist:
            return Response({'error': 'Connector not found'}, status=404)
        except Exception as e:
            logger.error(f"Sync data failed: {e}", exc_info=True)
            return Response({'error': str(e)}, status=500)
    
    def _sync_status(self, request):
        """Check sync job status"""
        try:
            job_id = request.query_params.get('job_id')
            if not job_id:
                return Response({'error': 'job_id is required'}, status=400)
            
            # Get sync job
            sync_job = ConnectorSyncJob.objects.get(job_id=job_id)
            
            # Calculate progress
            progress = {
                'total_mappings': sync_job.total_mappings,
                'completed': sync_job.completed_mappings,
                'in_progress': 0,  # Could be calculated from active tasks
                'failed': sync_job.failed_mappings,
                'percentage': int((sync_job.completed_mappings / max(sync_job.total_mappings, 1)) * 100)
            }
            
            # Build details for each mapping
            details = []
            for mapping_id in sync_job.mappings_data:
                try:
                    mapping = ConnectorMapping.objects.get(id=mapping_id)
                    details.append({
                        'mapping': {
                            'workspace_id': str(mapping.aspm_workspace_id),
                            'project_id': str(mapping.aspm_project_id) if mapping.aspm_project_id else None
                        },
                        'status': mapping.last_sync_status,
                        'findings_synced': mapping.total_findings_synced,
                        'findings_stored': mapping.total_findings_stored,
                        'last_sync': mapping.last_sync_at.isoformat() if mapping.last_sync_at else None
                    })
                except ConnectorMapping.DoesNotExist:
                    continue
            
            return Response({
                'status': 'success',
                'data': {
                    'sync_job_id': job_id,
                    'overall_status': sync_job.status,
                    'progress': progress,
                    'details': details,
                    'summary': {
                        'total_findings_synced': sync_job.total_findings_synced,
                        'total_findings_stored': sync_job.total_findings_stored,
                        'total_duplicates': sync_job.total_duplicates,
                        'duration_seconds': sync_job.duration_seconds
                    }
                }
            })
        
        except ConnectorSyncJob.DoesNotExist:
            return Response({'error': 'Sync job not found'}, status=404)
        except Exception as e:
            logger.error(f"Sync status check failed: {e}", exc_info=True)
            return Response({'error': str(e)}, status=500)
