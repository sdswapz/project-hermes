"""
Management command to test Pioneer integration
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from integrations.models import IntegrationProvider, Connector, Finding
from integrations.pioneer_client import get_pioneer_client
import json


class Command(BaseCommand):
    help = 'Test Pioneer integration by creating test data and sending to Pioneer'

    def add_arguments(self, parser):
        parser.add_argument(
            '--connector-id',
            type=str,
            help='Test with existing connector ID'
        )
        parser.add_argument(
            '--create-test-data',
            action='store_true',
            help='Create test data before testing'
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🚀 Testing Pioneer Integration...')
        )

        if options['create_test_data']:
            self.create_test_data()

        if options['connector_id']:
            connector = Connector.objects.get(id=options['connector_id'])
        else:
            # Get the first available connector
            connector = Connector.objects.first()
            if not connector:
                self.stdout.write(
                    self.style.ERROR('❌ No connectors found. Use --create-test-data to create test data.')
                )
                return

        self.test_pioneer_integration(connector)

    def create_test_data(self):
        """Create test data for Pioneer integration"""
        self.stdout.write('📊 Creating test data...')

        # Get or create SonarQube provider
        provider, created = IntegrationProvider.objects.get_or_create(
            slug='sonarqube',
            defaults={
                'name': 'SonarQube',
                'integration_type': 'SAST',
                'description': 'Static Application Security Testing with SonarQube',
                'website_url': 'https://sonarqube.org',
                'logo_url': 'https://sonarqube.org/logo.png',
                'is_active': True
            }
        )
        self.stdout.write(f"  ✓ Provider: {provider.name} ({'created' if created else 'exists'})")

        # Create test connector
        connector, created = Connector.objects.get_or_create(
            name='Test SonarQube Connector',
            defaults={
                'provider': provider,
                'tenant_id': '00000000-0000-0000-0000-000000000001',
                'workspace_id': '00000000-0000-0000-0000-000000000002',
                'created_by_user_id': '00000000-0000-0000-0000-000000000003',
                'slug': 'test-sonarqube-connector',
                'configuration': {
                    'api_url': 'https://sonarcloud.io',
                    'project_key': 'test-project',
                    'api_key': 'test-api-key',
                    'version': '9.0'
                },
                'auth_method': 'api_key',
                'encrypted_credentials': 'encrypted-test-credentials',
                'sync_interval_minutes': 60,
                'sync_enabled': True
            }
        )
        self.stdout.write(f"  ✓ Connector: {connector.name} ({'created' if created else 'exists'})")

        # Create test findings
        test_findings = [
            {
                'title': 'SQL Injection Vulnerability',
                'description': 'Potential SQL injection vulnerability detected in user input handling',
                'severity': 'high',
                'status': 'open',
                'source_type': 'sast',
                'artifact_uri': 'https://sonarcloud.io/project/issues?id=test-project&open=AX123456',
                'report_id': 'report-001',
                'asset_type': 'repository',
                'asset_identifier': 'github.com/test/repo',
                'vuln_signature': 'sql-injection-user-input-123',
                'discovered_at': timezone.now()
            },
            {
                'title': 'Cross-Site Scripting (XSS)',
                'description': 'Reflected XSS vulnerability in search functionality',
                'severity': 'medium',
                'status': 'open',
                'source_type': 'sast',
                'artifact_uri': 'https://sonarcloud.io/project/issues?id=test-project&open=AX123457',
                'report_id': 'report-001',
                'asset_type': 'repository',
                'asset_identifier': 'github.com/test/repo',
                'vuln_signature': 'xss-search-functionality-456',
                'discovered_at': timezone.now()
            },
            {
                'title': 'Hardcoded Password',
                'description': 'Hardcoded password found in configuration file',
                'severity': 'critical',
                'status': 'open',
                'source_type': 'sast',
                'artifact_uri': 'https://sonarcloud.io/project/issues?id=test-project&open=AX123458',
                'report_id': 'report-001',
                'asset_type': 'repository',
                'asset_identifier': 'github.com/test/repo',
                'vuln_signature': 'hardcoded-password-config-789',
                'discovered_at': timezone.now()
            }
        ]

        findings = []
        for finding_data in test_findings:
            finding, created = Finding.objects.get_or_create(
                connector=connector,
                vuln_signature=finding_data['vuln_signature'],
                asset_identifier=finding_data['asset_identifier'],
                defaults={
                    **finding_data,
                    'exported_to_pioneer': False
                }
            )
            findings.append(finding)
            self.stdout.write(f"  ✓ Finding: {finding.title} ({'created' if created else 'exists'})")

        self.stdout.write(
            self.style.SUCCESS(f'✅ Created {len(findings)} test findings')
        )

    def test_pioneer_integration(self, connector):
        """Test Pioneer integration with the given connector"""
        self.stdout.write(f'🔗 Testing Pioneer integration for connector: {connector.name}')

        # Get findings to export
        findings = Finding.objects.filter(
            connector=connector,
            exported_to_pioneer=False
        )

        if not findings.exists():
            self.stdout.write(
                self.style.WARNING('⚠️  No unexported findings found for this connector')
            )
            return

        self.stdout.write(f'📤 Found {findings.count()} findings to export')

        try:
            # Test Pioneer client
            pioneer_client = get_pioneer_client()
            self.stdout.write('✅ Pioneer client initialized successfully')

            # Test finding transformation
            test_finding = findings.first()
            core_record = pioneer_client._finding_to_core_record(test_finding, connector)
            self.stdout.write('✅ Finding transformation successful')
            self.stdout.write(f'📋 Core record preview: {json.dumps(core_record, indent=2)[:200]}...')

            # Test HMAC signature generation
            test_payload = {'records': [core_record]}
            test_body = json.dumps(test_payload, separators=(',', ':'))
            signature = pioneer_client._generate_signature(test_body)
            self.stdout.write(f'✅ HMAC signature generated: sha256={signature[:16]}...')

            # Test Pioneer connection
            self.stdout.write('🌐 Testing Pioneer connection...')
            import requests
            response = requests.get(f"{pioneer_client.base_url}/healthz", timeout=5)
            if response.status_code == 200:
                self.stdout.write('✅ Pioneer service is accessible')
            else:
                self.stdout.write(
                    self.style.WARNING(f'⚠️  Pioneer service returned status {response.status_code}')
                )

            # Test actual export (if Pioneer is running)
            if response.status_code == 200:
                self.stdout.write('📤 Attempting to export findings to Pioneer...')
                result = pioneer_client.ingest_findings(connector, findings)
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'✅ Successfully exported findings to Pioneer!\n'
                        f'   Batch ID: {result.get("batch_id")}\n'
                        f'   Accepted: {result.get("accepted", 0)}\n'
                        f'   Rejected: {result.get("rejected", 0)}'
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        '⚠️  Skipping actual export - Pioneer service not accessible'
                    )
                )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Pioneer integration test failed: {e}')
            )
            import traceback
            self.stdout.write(traceback.format_exc())

        self.stdout.write(
            self.style.SUCCESS('🎉 Pioneer integration test completed!')
        )
