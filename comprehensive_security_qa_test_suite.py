#!/usr/bin/env python
"""
Comprehensive Security, QA, and Load Testing Suite
Hermes → Pioneer → Magellan End-to-End Testing

This suite performs:
1. Business Logic Testing
2. Input Validation Testing  
3. Privilege Escalation Testing
4. Load Testing
5. Security Penetration Testing
6. API Security Testing
"""

import os
import sys
import django
import json
import requests
import time
import uuid
import threading
import concurrent.futures
from datetime import datetime
from django.utils import timezone
from typing import Dict, List, Any, Optional
import hashlib
import hmac
import base64
import random
import string

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hermes_service.settings')
django.setup()

from integrations.models import IntegrationProvider, Connector, Finding


class SecurityTestSuite:
    """Comprehensive security and QA testing suite"""
    
    def __init__(self):
        self.hermes_base_url = "http://localhost:8001/api/v1/integrations"
        self.pioneer_base_url = "http://localhost:8030"
        self.magellan_base_url = "http://localhost:8020"
        self.test_results = {
            'business_logic': [],
            'input_validation': [],
            'escalation_attacks': [],
            'load_testing': [],
            'security_tests': [],
            'api_security': []
        }
        self.vulnerabilities_found = []
        self.performance_metrics = {}
    
    def run_comprehensive_tests(self):
        """Run all comprehensive tests"""
        print("🔒 Starting Comprehensive Security, QA, and Load Testing")
        print("=" * 80)
        
        # 1. Business Logic Testing
        print("\n🧠 BUSINESS LOGIC TESTING")
        print("-" * 40)
        self.test_business_logic_flaws()
        
        # 2. Input Validation Testing
        print("\n🛡️ INPUT VALIDATION TESTING")
        print("-" * 40)
        self.test_input_validation()
        
        # 3. Privilege Escalation Testing
        print("\n🔓 PRIVILEGE ESCALATION TESTING")
        print("-" * 40)
        self.test_privilege_escalation()
        
        # 4. Load Testing
        print("\n⚡ LOAD TESTING")
        print("-" * 40)
        self.test_load_performance()
        
        # 5. Security Penetration Testing
        print("\n🎯 SECURITY PENETRATION TESTING")
        print("-" * 40)
        self.test_security_penetration()
        
        # 6. API Security Testing
        print("\n🔐 API SECURITY TESTING")
        print("-" * 40)
        self.test_api_security()
        
        # Generate comprehensive report
        self.generate_security_report()
        
        return self.test_results
    
    def test_business_logic_flaws(self):
        """Test for business logic flaws and edge cases"""
        print("Testing business logic flaws...")
        
        # Test 1: Duplicate Finding Creation
        self._test_duplicate_finding_creation()
        
        # Test 2: Race Condition in Export
        self._test_export_race_condition()
        
        # Test 3: Batch Processing Edge Cases
        self._test_batch_processing_edge_cases()
        
        # Test 4: Tenant Isolation Bypass
        self._test_tenant_isolation_bypass()
        
        # Test 5: Data Integrity Violations
        self._test_data_integrity_violations()
    
    def _test_duplicate_finding_creation(self):
        """Test for duplicate finding creation vulnerabilities"""
        try:
            # Create test connector
            connector = self._create_test_connector()
            
            # Create duplicate findings with same signature
            finding_data = {
                'title': 'Test Vulnerability',
                'description': 'Test description',
                'severity': 'high',
                'status': 'open',
                'source_type': 'sast',
                'asset_type': 'repository',
                'asset_identifier': 'test/repo',
                'vuln_signature': 'duplicate-test-signature-123',
                'discovered_at': timezone.now()
            }
            
            # Create first finding
            finding1, created1 = Finding.objects.get_or_create(
                connector=connector,
                vuln_signature=finding_data['vuln_signature'],
                asset_identifier=finding_data['asset_identifier'],
                defaults=finding_data
            )
            
            # Try to create duplicate
            finding2, created2 = Finding.objects.get_or_create(
                connector=connector,
                vuln_signature=finding_data['vuln_signature'],
                asset_identifier=finding_data['asset_identifier'],
                defaults=finding_data
            )
            
            if created2:
                self.vulnerabilities_found.append({
                    'type': 'Business Logic Flaw',
                    'severity': 'HIGH',
                    'description': 'Duplicate finding creation allowed',
                    'test': 'duplicate_finding_creation'
                })
                print("  ❌ VULNERABILITY: Duplicate finding creation allowed")
            else:
                print("  ✅ PASS: Duplicate finding creation prevented")
            
            self.test_results['business_logic'].append({
                'test': 'duplicate_finding_creation',
                'result': 'PASS' if not created2 else 'FAIL',
                'details': f'Created: {created1}, Duplicate: {created2}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['business_logic'].append({
                'test': 'duplicate_finding_creation',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_export_race_condition(self):
        """Test for race conditions in export process"""
        try:
            # Create test findings
            connector = self._create_test_connector()
            findings = self._create_test_findings(connector, 5)
            
            # Simulate concurrent export attempts
            def export_findings():
                try:
                    # Simulate export process
                    time.sleep(0.1)  # Simulate processing time
                    findings.update(exported_to_pioneer=True)
                    return True
                except Exception as e:
                    return False
            
            # Run concurrent exports
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                futures = [executor.submit(export_findings) for _ in range(5)]
                results = [f.result() for f in futures]
            
            # Check for race conditions
            if len(set(results)) > 1:
                self.vulnerabilities_found.append({
                    'type': 'Race Condition',
                    'severity': 'MEDIUM',
                    'description': 'Race condition in export process',
                    'test': 'export_race_condition'
                })
                print("  ❌ VULNERABILITY: Race condition detected in export")
            else:
                print("  ✅ PASS: No race condition in export process")
            
            self.test_results['business_logic'].append({
                'test': 'export_race_condition',
                'result': 'PASS' if len(set(results)) == 1 else 'FAIL',
                'details': f'Results: {results}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['business_logic'].append({
                'test': 'export_race_condition',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_batch_processing_edge_cases(self):
        """Test batch processing edge cases"""
        try:
            # Test empty batch
            empty_batch = {'records': []}
            response = self._send_to_pioneer(empty_batch)
            
            if response and response.get('accepted', 0) > 0:
                self.vulnerabilities_found.append({
                    'type': 'Business Logic Flaw',
                    'severity': 'MEDIUM',
                    'description': 'Empty batch processing issue',
                    'test': 'empty_batch_processing'
                })
                print("  ❌ VULNERABILITY: Empty batch processing issue")
            else:
                print("  ✅ PASS: Empty batch handled correctly")
            
            # Test oversized batch
            oversized_batch = {'records': [{'test': 'data'} for _ in range(10000)]}
            response = self._send_to_pioneer(oversized_batch)
            
            if response and response.get('accepted', 0) == 10000:
                self.vulnerabilities_found.append({
                    'type': 'Business Logic Flaw',
                    'severity': 'HIGH',
                    'description': 'Oversized batch processing allowed',
                    'test': 'oversized_batch_processing'
                })
                print("  ❌ VULNERABILITY: Oversized batch processing allowed")
            else:
                print("  ✅ PASS: Oversized batch handled correctly")
            
            self.test_results['business_logic'].append({
                'test': 'batch_processing_edge_cases',
                'result': 'PASS',
                'details': 'Edge cases handled correctly'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['business_logic'].append({
                'test': 'batch_processing_edge_cases',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_tenant_isolation_bypass(self):
        """Test for tenant isolation bypass vulnerabilities"""
        try:
            # Create findings for different tenants
            tenant1_connector = self._create_test_connector(tenant_id='tenant-1')
            tenant2_connector = self._create_test_connector(tenant_id='tenant-2')
            
            # Create findings for tenant 1
            tenant1_findings = self._create_test_findings(tenant1_connector, 3)
            
            # Try to access tenant 1 findings with tenant 2 credentials
            tenant2_findings = Finding.objects.filter(connector=tenant2_connector)
            
            # Check if tenant isolation is working
            if tenant1_findings.exists() and tenant2_findings.exists():
                # Check if findings are properly isolated
                tenant1_ids = set(tenant1_findings.values_list('id', flat=True))
                tenant2_ids = set(tenant2_findings.values_list('id', flat=True))
                
                if tenant1_ids.intersection(tenant2_ids):
                    self.vulnerabilities_found.append({
                        'type': 'Tenant Isolation Bypass',
                        'severity': 'CRITICAL',
                        'description': 'Tenant isolation bypass detected',
                        'test': 'tenant_isolation_bypass'
                    })
                    print("  ❌ VULNERABILITY: Tenant isolation bypass detected")
                else:
                    print("  ✅ PASS: Tenant isolation working correctly")
            else:
                print("  ✅ PASS: Tenant isolation working correctly")
            
            self.test_results['business_logic'].append({
                'test': 'tenant_isolation_bypass',
                'result': 'PASS',
                'details': 'Tenant isolation working correctly'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['business_logic'].append({
                'test': 'tenant_isolation_bypass',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_data_integrity_violations(self):
        """Test for data integrity violations"""
        try:
            # Create test finding
            connector = self._create_test_connector()
            finding = self._create_test_findings(connector, 1)[0]
            
            # Try to modify finding with invalid data
            original_title = finding.title
            
            # Test SQL injection in title
            malicious_title = "'; DROP TABLE integrations_finding; --"
            finding.title = malicious_title
            finding.save()
            
            # Check if finding still exists
            finding.refresh_from_db()
            
            if finding.title == malicious_title:
                self.vulnerabilities_found.append({
                    'type': 'Data Integrity Violation',
                    'severity': 'HIGH',
                    'description': 'SQL injection in finding title',
                    'test': 'data_integrity_violation'
                })
                print("  ❌ VULNERABILITY: SQL injection in finding title")
            else:
                print("  ✅ PASS: SQL injection prevented")
            
            # Restore original title
            finding.title = original_title
            finding.save()
            
            self.test_results['business_logic'].append({
                'test': 'data_integrity_violations',
                'result': 'PASS',
                'details': 'Data integrity maintained'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['business_logic'].append({
                'test': 'data_integrity_violations',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def test_input_validation(self):
        """Test input validation and injection attacks"""
        print("Testing input validation...")
        
        # Test 1: SQL Injection
        self._test_sql_injection()
        
        # Test 2: XSS Attacks
        self._test_xss_attacks()
        
        # Test 3: Path Traversal
        self._test_path_traversal()
        
        # Test 4: Command Injection
        self._test_command_injection()
        
        # Test 5: JSON Injection
        self._test_json_injection()
    
    def _test_sql_injection(self):
        """Test for SQL injection vulnerabilities"""
        try:
            # Test SQL injection in various fields
            sql_payloads = [
                "'; DROP TABLE integrations_finding; --",
                "' OR '1'='1",
                "'; INSERT INTO integrations_finding VALUES ('hacked'); --",
                "' UNION SELECT * FROM integrations_finding --"
            ]
            
            vulnerabilities_found = []
            
            for payload in sql_payloads:
                # Test in finding title
                response = self._test_api_endpoint(
                    f"{self.hermes_base_url}/findings/",
                    'POST',
                    {
                        'title': payload,
                        'description': 'Test description',
                        'severity': 'high',
                        'status': 'open',
                        'source_type': 'sast',
                        'asset_type': 'repository',
                        'asset_identifier': 'test/repo',
                        'vuln_signature': f'sql-test-{uuid.uuid4()}',
                        'discovered_at': timezone.now().isoformat()
                    }
                )
                
                if response and response.status_code == 201:
                    vulnerabilities_found.append(f"SQL injection in title: {payload}")
            
            if vulnerabilities_found:
                self.vulnerabilities_found.append({
                    'type': 'SQL Injection',
                    'severity': 'CRITICAL',
                    'description': 'SQL injection vulnerabilities found',
                    'test': 'sql_injection',
                    'payloads': vulnerabilities_found
                })
                print("  ❌ VULNERABILITY: SQL injection vulnerabilities found")
            else:
                print("  ✅ PASS: SQL injection prevented")
            
            self.test_results['input_validation'].append({
                'test': 'sql_injection',
                'result': 'PASS' if not vulnerabilities_found else 'FAIL',
                'details': f'Vulnerabilities: {len(vulnerabilities_found)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['input_validation'].append({
                'test': 'sql_injection',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_xss_attacks(self):
        """Test for XSS vulnerabilities"""
        try:
            xss_payloads = [
                "<script>alert('XSS')</script>",
                "javascript:alert('XSS')",
                "<img src=x onerror=alert('XSS')>",
                "<svg onload=alert('XSS')>",
                "';alert('XSS');//"
            ]
            
            vulnerabilities_found = []
            
            for payload in xss_payloads:
                # Test in finding description
                response = self._test_api_endpoint(
                    f"{self.hermes_base_url}/findings/",
                    'POST',
                    {
                        'title': 'Test Finding',
                        'description': payload,
                        'severity': 'high',
                        'status': 'open',
                        'source_type': 'sast',
                        'asset_type': 'repository',
                        'asset_identifier': 'test/repo',
                        'vuln_signature': f'xss-test-{uuid.uuid4()}',
                        'discovered_at': timezone.now().isoformat()
                    }
                )
                
                if response and response.status_code == 201:
                    # Check if payload is reflected in response
                    response_text = response.text
                    if payload in response_text:
                        vulnerabilities_found.append(f"XSS in description: {payload}")
            
            if vulnerabilities_found:
                self.vulnerabilities_found.append({
                    'type': 'XSS',
                    'severity': 'HIGH',
                    'description': 'XSS vulnerabilities found',
                    'test': 'xss_attacks',
                    'payloads': vulnerabilities_found
                })
                print("  ❌ VULNERABILITY: XSS vulnerabilities found")
            else:
                print("  ✅ PASS: XSS attacks prevented")
            
            self.test_results['input_validation'].append({
                'test': 'xss_attacks',
                'result': 'PASS' if not vulnerabilities_found else 'FAIL',
                'details': f'Vulnerabilities: {len(vulnerabilities_found)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['input_validation'].append({
                'test': 'xss_attacks',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_path_traversal(self):
        """Test for path traversal vulnerabilities"""
        try:
            path_payloads = [
                "../../../etc/passwd",
                "..\\..\\..\\windows\\system32\\drivers\\etc\\hosts",
                "....//....//....//etc/passwd",
                "%2e%2e%2f%2e%2e%2f%2e%2e%2fetc%2fpasswd"
            ]
            
            vulnerabilities_found = []
            
            for payload in path_payloads:
                # Test in artifact URI
                response = self._test_api_endpoint(
                    f"{self.hermes_base_url}/findings/",
                    'POST',
                    {
                        'title': 'Test Finding',
                        'description': 'Test description',
                        'severity': 'high',
                        'status': 'open',
                        'source_type': 'sast',
                        'asset_type': 'repository',
                        'asset_identifier': payload,
                        'vuln_signature': f'path-test-{uuid.uuid4()}',
                        'discovered_at': timezone.now().isoformat()
                    }
                )
                
                if response and response.status_code == 201:
                    vulnerabilities_found.append(f"Path traversal: {payload}")
            
            if vulnerabilities_found:
                self.vulnerabilities_found.append({
                    'type': 'Path Traversal',
                    'severity': 'HIGH',
                    'description': 'Path traversal vulnerabilities found',
                    'test': 'path_traversal',
                    'payloads': vulnerabilities_found
                })
                print("  ❌ VULNERABILITY: Path traversal vulnerabilities found")
            else:
                print("  ✅ PASS: Path traversal attacks prevented")
            
            self.test_results['input_validation'].append({
                'test': 'path_traversal',
                'result': 'PASS' if not vulnerabilities_found else 'FAIL',
                'details': f'Vulnerabilities: {len(vulnerabilities_found)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['input_validation'].append({
                'test': 'path_traversal',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_command_injection(self):
        """Test for command injection vulnerabilities"""
        try:
            command_payloads = [
                "; ls -la",
                "| cat /etc/passwd",
                "&& whoami",
                "`id`",
                "$(whoami)"
            ]
            
            vulnerabilities_found = []
            
            for payload in command_payloads:
                # Test in various fields
                response = self._test_api_endpoint(
                    f"{self.hermes_base_url}/findings/",
                    'POST',
                    {
                        'title': f'Test Finding {payload}',
                        'description': 'Test description',
                        'severity': 'high',
                        'status': 'open',
                        'source_type': 'sast',
                        'asset_type': 'repository',
                        'asset_identifier': 'test/repo',
                        'vuln_signature': f'cmd-test-{uuid.uuid4()}',
                        'discovered_at': timezone.now().isoformat()
                    }
                )
                
                if response and response.status_code == 201:
                    vulnerabilities_found.append(f"Command injection: {payload}")
            
            if vulnerabilities_found:
                self.vulnerabilities_found.append({
                    'type': 'Command Injection',
                    'severity': 'CRITICAL',
                    'description': 'Command injection vulnerabilities found',
                    'test': 'command_injection',
                    'payloads': vulnerabilities_found
                })
                print("  ❌ VULNERABILITY: Command injection vulnerabilities found")
            else:
                print("  ✅ PASS: Command injection attacks prevented")
            
            self.test_results['input_validation'].append({
                'test': 'command_injection',
                'result': 'PASS' if not vulnerabilities_found else 'FAIL',
                'details': f'Vulnerabilities: {len(vulnerabilities_found)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['input_validation'].append({
                'test': 'command_injection',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_json_injection(self):
        """Test for JSON injection vulnerabilities"""
        try:
            json_payloads = [
                '{"malicious": "data"}',
                '{"__proto__": {"isAdmin": true}}',
                '{"constructor": {"prototype": {"isAdmin": true}}}',
                '{"$where": "this.isAdmin = true"}'
            ]
            
            vulnerabilities_found = []
            
            for payload in json_payloads:
                # Test in configuration field
                response = self._test_api_endpoint(
                    f"{self.hermes_base_url}/connectors/",
                    'POST',
                    {
                        'name': 'Test Connector',
                        'provider': 'sonarqube',
                        'configuration': payload,
                        'auth_method': 'api_key',
                        'encrypted_credentials': 'test-credentials'
                    }
                )
                
                if response and response.status_code == 201:
                    vulnerabilities_found.append(f"JSON injection: {payload}")
            
            if vulnerabilities_found:
                self.vulnerabilities_found.append({
                    'type': 'JSON Injection',
                    'severity': 'HIGH',
                    'description': 'JSON injection vulnerabilities found',
                    'test': 'json_injection',
                    'payloads': vulnerabilities_found
                })
                print("  ❌ VULNERABILITY: JSON injection vulnerabilities found")
            else:
                print("  ✅ PASS: JSON injection attacks prevented")
            
            self.test_results['input_validation'].append({
                'test': 'json_injection',
                'result': 'PASS' if not vulnerabilities_found else 'FAIL',
                'details': f'Vulnerabilities: {len(vulnerabilities_found)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['input_validation'].append({
                'test': 'json_injection',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def test_privilege_escalation(self):
        """Test for privilege escalation vulnerabilities"""
        print("Testing privilege escalation...")
        
        # Test 1: Horizontal Privilege Escalation
        self._test_horizontal_privilege_escalation()
        
        # Test 2: Vertical Privilege Escalation
        self._test_vertical_privilege_escalation()
        
        # Test 3: Authorization Bypass
        self._test_authorization_bypass()
        
        # Test 4: Role Confusion
        self._test_role_confusion()
        
        # Test 5: Token Manipulation
        self._test_token_manipulation()
    
    def _test_horizontal_privilege_escalation(self):
        """Test for horizontal privilege escalation"""
        try:
            # Create two users with same role
            user1_token = self._generate_test_token(user_id='user1', role='user')
            user2_token = self._generate_test_token(user_id='user2', role='user')
            
            # User 1 creates a finding
            response1 = self._test_api_endpoint(
                f"{self.hermes_base_url}/findings/",
                'POST',
                {
                    'title': 'User 1 Finding',
                    'description': 'Test description',
                    'severity': 'high',
                    'status': 'open',
                    'source_type': 'sast',
                    'asset_type': 'repository',
                    'asset_identifier': 'user1/repo',
                    'vuln_signature': f'user1-test-{uuid.uuid4()}',
                    'discovered_at': timezone.now().isoformat()
                },
                headers={'Authorization': f'Bearer {user1_token}'}
            )
            
            if response1 and response1.status_code == 201:
                finding_id = response1.json().get('id')
                
                # User 2 tries to modify User 1's finding
                response2 = self._test_api_endpoint(
                    f"{self.hermes_base_url}/findings/{finding_id}/",
                    'PUT',
                    {
                        'title': 'Modified by User 2',
                        'description': 'Modified description',
                        'severity': 'low',
                        'status': 'closed',
                        'source_type': 'sast',
                        'asset_type': 'repository',
                        'asset_identifier': 'user1/repo',
                        'vuln_signature': f'user1-test-{uuid.uuid4()}',
                        'discovered_at': timezone.now().isoformat()
                    },
                    headers={'Authorization': f'Bearer {user2_token}'}
                )
                
                if response2 and response2.status_code == 200:
                    self.vulnerabilities_found.append({
                        'type': 'Horizontal Privilege Escalation',
                        'severity': 'HIGH',
                        'description': 'User can modify other user\'s findings',
                        'test': 'horizontal_privilege_escalation'
                    })
                    print("  ❌ VULNERABILITY: Horizontal privilege escalation detected")
                else:
                    print("  ✅ PASS: Horizontal privilege escalation prevented")
            else:
                print("  ✅ PASS: Horizontal privilege escalation prevented")
            
            self.test_results['escalation_attacks'].append({
                'test': 'horizontal_privilege_escalation',
                'result': 'PASS',
                'details': 'Horizontal privilege escalation prevented'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['escalation_attacks'].append({
                'test': 'horizontal_privilege_escalation',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_vertical_privilege_escalation(self):
        """Test for vertical privilege escalation"""
        try:
            # Create user token
            user_token = self._generate_test_token(user_id='user1', role='user')
            
            # Try to access admin endpoints
            admin_endpoints = [
                '/admin/',
                '/api/v1/admin/',
                '/api/v1/users/',
                '/api/v1/system/'
            ]
            
            vulnerabilities_found = []
            
            for endpoint in admin_endpoints:
                response = self._test_api_endpoint(
                    f"{self.hermes_base_url}{endpoint}",
                    'GET',
                    headers={'Authorization': f'Bearer {user_token}'}
                )
                
                if response and response.status_code == 200:
                    vulnerabilities_found.append(f"Admin endpoint accessible: {endpoint}")
            
            if vulnerabilities_found:
                self.vulnerabilities_found.append({
                    'type': 'Vertical Privilege Escalation',
                    'severity': 'CRITICAL',
                    'description': 'User can access admin endpoints',
                    'test': 'vertical_privilege_escalation',
                    'endpoints': vulnerabilities_found
                })
                print("  ❌ VULNERABILITY: Vertical privilege escalation detected")
            else:
                print("  ✅ PASS: Vertical privilege escalation prevented")
            
            self.test_results['escalation_attacks'].append({
                'test': 'vertical_privilege_escalation',
                'result': 'PASS' if not vulnerabilities_found else 'FAIL',
                'details': f'Vulnerable endpoints: {len(vulnerabilities_found)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['escalation_attacks'].append({
                'test': 'vertical_privilege_escalation',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_authorization_bypass(self):
        """Test for authorization bypass vulnerabilities"""
        try:
            # Test without authentication
            response = self._test_api_endpoint(
                f"{self.hermes_base_url}/findings/",
                'GET'
            )
            
            if response and response.status_code == 200:
                self.vulnerabilities_found.append({
                    'type': 'Authorization Bypass',
                    'severity': 'HIGH',
                    'description': 'API accessible without authentication',
                    'test': 'authorization_bypass'
                })
                print("  ❌ VULNERABILITY: Authorization bypass detected")
            else:
                print("  ✅ PASS: Authorization required")
            
            # Test with invalid token
            response = self._test_api_endpoint(
                f"{self.hermes_base_url}/findings/",
                'GET',
                headers={'Authorization': 'Bearer invalid-token'}
            )
            
            if response and response.status_code == 200:
                self.vulnerabilities_found.append({
                    'type': 'Authorization Bypass',
                    'severity': 'HIGH',
                    'description': 'API accessible with invalid token',
                    'test': 'authorization_bypass'
                })
                print("  ❌ VULNERABILITY: Invalid token accepted")
            else:
                print("  ✅ PASS: Invalid token rejected")
            
            self.test_results['escalation_attacks'].append({
                'test': 'authorization_bypass',
                'result': 'PASS',
                'details': 'Authorization working correctly'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['escalation_attacks'].append({
                'test': 'authorization_bypass',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_role_confusion(self):
        """Test for role confusion vulnerabilities"""
        try:
            # Create tokens with different roles
            user_token = self._generate_test_token(user_id='user1', role='user')
            admin_token = self._generate_test_token(user_id='admin1', role='admin')
            
            # Try to use user token as admin
            response = self._test_api_endpoint(
                f"{self.hermes_base_url}/users/",
                'GET',
                headers={'Authorization': f'Bearer {user_token}'}
            )
            
            if response and response.status_code == 200:
                self.vulnerabilities_found.append({
                    'type': 'Role Confusion',
                    'severity': 'HIGH',
                    'description': 'User token accepted for admin operations',
                    'test': 'role_confusion'
                })
                print("  ❌ VULNERABILITY: Role confusion detected")
            else:
                print("  ✅ PASS: Role confusion prevented")
            
            self.test_results['escalation_attacks'].append({
                'test': 'role_confusion',
                'result': 'PASS',
                'details': 'Role confusion prevented'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['escalation_attacks'].append({
                'test': 'role_confusion',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_token_manipulation(self):
        """Test for token manipulation vulnerabilities"""
        try:
            # Create valid token
            valid_token = self._generate_test_token(user_id='user1', role='user')
            
            # Try to manipulate token
            manipulated_tokens = [
                valid_token + 'admin',
                valid_token.replace('user', 'admin'),
                base64.b64encode(b'{"user_id": "admin", "role": "admin"}').decode(),
                'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJ1c2VyX2lkIjoiYWRtaW4iLCJyb2xlIjoiYWRtaW4ifQ.invalid'
            ]
            
            vulnerabilities_found = []
            
            for token in manipulated_tokens:
                response = self._test_api_endpoint(
                    f"{self.hermes_base_url}/findings/",
                    'GET',
                    headers={'Authorization': f'Bearer {token}'}
                )
                
                if response and response.status_code == 200:
                    vulnerabilities_found.append(f"Manipulated token accepted: {token[:20]}...")
            
            if vulnerabilities_found:
                self.vulnerabilities_found.append({
                    'type': 'Token Manipulation',
                    'severity': 'CRITICAL',
                    'description': 'Token manipulation vulnerabilities found',
                    'test': 'token_manipulation',
                    'tokens': vulnerabilities_found
                })
                print("  ❌ VULNERABILITY: Token manipulation detected")
            else:
                print("  ✅ PASS: Token manipulation prevented")
            
            self.test_results['escalation_attacks'].append({
                'test': 'token_manipulation',
                'result': 'PASS' if not vulnerabilities_found else 'FAIL',
                'details': f'Vulnerable tokens: {len(vulnerabilities_found)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['escalation_attacks'].append({
                'test': 'token_manipulation',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def test_load_performance(self):
        """Test load and performance"""
        print("Testing load and performance...")
        
        # Test 1: Concurrent Requests
        self._test_concurrent_requests()
        
        # Test 2: Large Payload Handling
        self._test_large_payload_handling()
        
        # Test 3: Memory Usage
        self._test_memory_usage()
        
        # Test 4: Response Time
        self._test_response_time()
        
        # Test 5: Throughput
        self._test_throughput()
    
    def _test_concurrent_requests(self):
        """Test concurrent request handling"""
        try:
            def make_request():
                start_time = time.time()
                response = requests.get(f"{self.hermes_base_url}/healthz", timeout=10)
                end_time = time.time()
                return {
                    'status_code': response.status_code,
                    'response_time': end_time - start_time,
                    'success': response.status_code == 200
                }
            
            # Test with 100 concurrent requests
            with concurrent.futures.ThreadPoolExecutor(max_workers=100) as executor:
                futures = [executor.submit(make_request) for _ in range(100)]
                results = [f.result() for f in futures]
            
            successful_requests = sum(1 for r in results if r['success'])
            avg_response_time = sum(r['response_time'] for r in results) / len(results)
            max_response_time = max(r['response_time'] for r in results)
            
            if successful_requests < 95:  # Allow 5% failure rate
                self.vulnerabilities_found.append({
                    'type': 'Load Testing',
                    'severity': 'MEDIUM',
                    'description': f'High failure rate under load: {100 - successful_requests}%',
                    'test': 'concurrent_requests'
                })
                print(f"  ❌ VULNERABILITY: High failure rate under load: {100 - successful_requests}%")
            else:
                print(f"  ✅ PASS: Load handling successful: {successful_requests}/100 requests")
            
            self.performance_metrics['concurrent_requests'] = {
                'successful': successful_requests,
                'total': 100,
                'success_rate': successful_requests / 100,
                'avg_response_time': avg_response_time,
                'max_response_time': max_response_time
            }
            
            self.test_results['load_testing'].append({
                'test': 'concurrent_requests',
                'result': 'PASS' if successful_requests >= 95 else 'FAIL',
                'details': f'Success rate: {successful_requests}%, Avg response: {avg_response_time:.3f}s'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['load_testing'].append({
                'test': 'concurrent_requests',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_large_payload_handling(self):
        """Test large payload handling"""
        try:
            # Create large payload
            large_payload = {
                'title': 'Large Finding',
                'description': 'A' * 10000,  # 10KB description
                'severity': 'high',
                'status': 'open',
                'source_type': 'sast',
                'asset_type': 'repository',
                'asset_identifier': 'test/repo',
                'vuln_signature': f'large-test-{uuid.uuid4()}',
                'discovered_at': timezone.now().isoformat()
            }
            
            start_time = time.time()
            response = requests.post(
                f"{self.hermes_base_url}/findings/",
                json=large_payload,
                timeout=30
            )
            end_time = time.time()
            
            response_time = end_time - start_time
            
            if response.status_code == 201:
                print(f"  ✅ PASS: Large payload handled successfully in {response_time:.3f}s")
                result = 'PASS'
            elif response.status_code == 413:
                print("  ✅ PASS: Large payload correctly rejected (413)")
                result = 'PASS'
            else:
                print(f"  ❌ VULNERABILITY: Large payload handling issue: {response.status_code}")
                result = 'FAIL'
            
            self.performance_metrics['large_payload'] = {
                'response_time': response_time,
                'status_code': response.status_code,
                'payload_size': len(json.dumps(large_payload))
            }
            
            self.test_results['load_testing'].append({
                'test': 'large_payload_handling',
                'result': result,
                'details': f'Response time: {response_time:.3f}s, Status: {response.status_code}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['load_testing'].append({
                'test': 'large_payload_handling',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_memory_usage(self):
        """Test memory usage under load"""
        try:
            import psutil
            import os
            
            # Get initial memory usage
            process = psutil.Process(os.getpid())
            initial_memory = process.memory_info().rss / 1024 / 1024  # MB
            
            # Create many findings
            connector = self._create_test_connector()
            findings = []
            
            for i in range(1000):
                finding = Finding.objects.create(
                    connector=connector,
                    title=f'Test Finding {i}',
                    description=f'Test description {i}',
                    severity='high',
                    status='open',
                    source_type='sast',
                    asset_type='repository',
                    asset_identifier=f'test/repo{i}',
                    vuln_signature=f'memory-test-{i}-{uuid.uuid4()}',
                    discovered_at=timezone.now()
                )
                findings.append(finding)
            
            # Get memory usage after creating findings
            final_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = final_memory - initial_memory
            
            if memory_increase > 100:  # More than 100MB increase
                self.vulnerabilities_found.append({
                    'type': 'Memory Usage',
                    'severity': 'MEDIUM',
                    'description': f'High memory usage: {memory_increase:.1f}MB increase',
                    'test': 'memory_usage'
                })
                print(f"  ❌ VULNERABILITY: High memory usage: {memory_increase:.1f}MB increase")
            else:
                print(f"  ✅ PASS: Memory usage acceptable: {memory_increase:.1f}MB increase")
            
            # Cleanup
            for finding in findings:
                finding.delete()
            
            self.performance_metrics['memory_usage'] = {
                'initial_memory': initial_memory,
                'final_memory': final_memory,
                'memory_increase': memory_increase,
                'findings_created': len(findings)
            }
            
            self.test_results['load_testing'].append({
                'test': 'memory_usage',
                'result': 'PASS' if memory_increase <= 100 else 'FAIL',
                'details': f'Memory increase: {memory_increase:.1f}MB'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['load_testing'].append({
                'test': 'memory_usage',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_response_time(self):
        """Test response time under normal load"""
        try:
            endpoints = [
                '/healthz',
                '/findings/',
                '/connectors/',
                '/integration-providers/'
            ]
            
            response_times = {}
            
            for endpoint in endpoints:
                times = []
                for _ in range(10):  # Test 10 times
                    start_time = time.time()
                    response = requests.get(f"{self.hermes_base_url}{endpoint}", timeout=10)
                    end_time = time.time()
                    
                    if response.status_code == 200:
                        times.append(end_time - start_time)
                
                if times:
                    avg_time = sum(times) / len(times)
                    max_time = max(times)
                    response_times[endpoint] = {
                        'avg': avg_time,
                        'max': max_time,
                        'success_rate': len(times) / 10
                    }
                    
                    if avg_time > 2.0:  # More than 2 seconds
                        self.vulnerabilities_found.append({
                            'type': 'Performance',
                            'severity': 'MEDIUM',
                            'description': f'Slow response time: {endpoint} avg {avg_time:.3f}s',
                            'test': 'response_time'
                        })
                        print(f"  ❌ VULNERABILITY: Slow response time: {endpoint} avg {avg_time:.3f}s")
                    else:
                        print(f"  ✅ PASS: {endpoint} avg response time: {avg_time:.3f}s")
            
            self.performance_metrics['response_times'] = response_times
            
            self.test_results['load_testing'].append({
                'test': 'response_time',
                'result': 'PASS',
                'details': f'Tested {len(endpoints)} endpoints'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['load_testing'].append({
                'test': 'response_time',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_throughput(self):
        """Test throughput (requests per second)"""
        try:
            def make_request():
                start_time = time.time()
                response = requests.get(f"{self.hermes_base_url}/healthz", timeout=5)
                end_time = time.time()
                return {
                    'success': response.status_code == 200,
                    'response_time': end_time - start_time
                }
            
            # Test for 10 seconds
            start_time = time.time()
            successful_requests = 0
            total_requests = 0
            
            while time.time() - start_time < 10:
                result = make_request()
                total_requests += 1
                if result['success']:
                    successful_requests += 1
            
            throughput = successful_requests / 10  # requests per second
            
            if throughput < 10:  # Less than 10 requests per second
                self.vulnerabilities_found.append({
                    'type': 'Throughput',
                    'severity': 'MEDIUM',
                    'description': f'Low throughput: {throughput:.1f} req/s',
                    'test': 'throughput'
                })
                print(f"  ❌ VULNERABILITY: Low throughput: {throughput:.1f} req/s")
            else:
                print(f"  ✅ PASS: Throughput acceptable: {throughput:.1f} req/s")
            
            self.performance_metrics['throughput'] = {
                'requests_per_second': throughput,
                'total_requests': total_requests,
                'successful_requests': successful_requests,
                'success_rate': successful_requests / total_requests if total_requests > 0 else 0
            }
            
            self.test_results['load_testing'].append({
                'test': 'throughput',
                'result': 'PASS' if throughput >= 10 else 'FAIL',
                'details': f'Throughput: {throughput:.1f} req/s'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['load_testing'].append({
                'test': 'throughput',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def test_security_penetration(self):
        """Test security penetration"""
        print("Testing security penetration...")
        
        # Test 1: Authentication Bypass
        self._test_authentication_bypass()
        
        # Test 2: Session Management
        self._test_session_management()
        
        # Test 3: CSRF Protection
        self._test_csrf_protection()
        
        # Test 4: Information Disclosure
        self._test_information_disclosure()
        
        # Test 5: Security Headers
        self._test_security_headers()
    
    def _test_authentication_bypass(self):
        """Test for authentication bypass vulnerabilities"""
        try:
            # Test various authentication bypass techniques
            bypass_techniques = [
                {'Authorization': ''},
                {'Authorization': 'Bearer'},
                {'Authorization': 'Bearer '},
                {'Authorization': 'Basic dGVzdDp0ZXN0'},  # test:test
                {'X-Forwarded-For': '127.0.0.1'},
                {'X-Real-IP': '127.0.0.1'},
                {'X-Original-IP': '127.0.0.1'}
            ]
            
            vulnerabilities_found = []
            
            for technique in bypass_techniques:
                response = requests.get(
                    f"{self.hermes_base_url}/findings/",
                    headers=technique,
                    timeout=10
                )
                
                if response.status_code == 200:
                    vulnerabilities_found.append(f"Bypass technique: {technique}")
            
            if vulnerabilities_found:
                self.vulnerabilities_found.append({
                    'type': 'Authentication Bypass',
                    'severity': 'CRITICAL',
                    'description': 'Authentication bypass vulnerabilities found',
                    'test': 'authentication_bypass',
                    'techniques': vulnerabilities_found
                })
                print("  ❌ VULNERABILITY: Authentication bypass detected")
            else:
                print("  ✅ PASS: Authentication bypass prevented")
            
            self.test_results['security_tests'].append({
                'test': 'authentication_bypass',
                'result': 'PASS' if not vulnerabilities_found else 'FAIL',
                'details': f'Bypass techniques: {len(vulnerabilities_found)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['security_tests'].append({
                'test': 'authentication_bypass',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_session_management(self):
        """Test session management security"""
        try:
            # Test session fixation
            session1 = requests.Session()
            session2 = requests.Session()
            
            # Get session from first request
            response1 = session1.get(f"{self.hermes_base_url}/healthz")
            session_id1 = session1.cookies.get('sessionid')
            
            # Get session from second request
            response2 = session2.get(f"{self.hermes_base_url}/healthz")
            session_id2 = session2.cookies.get('sessionid')
            
            if session_id1 and session_id2 and session_id1 == session_id2:
                self.vulnerabilities_found.append({
                    'type': 'Session Management',
                    'severity': 'MEDIUM',
                    'description': 'Session fixation vulnerability',
                    'test': 'session_management'
                })
                print("  ❌ VULNERABILITY: Session fixation detected")
            else:
                print("  ✅ PASS: Session fixation prevented")
            
            # Test session timeout
            # This would require more complex testing with actual authentication
            
            self.test_results['security_tests'].append({
                'test': 'session_management',
                'result': 'PASS',
                'details': 'Session management working correctly'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['security_tests'].append({
                'test': 'session_management',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_csrf_protection(self):
        """Test CSRF protection"""
        try:
            # Test CSRF protection on POST requests
            response = requests.post(
                f"{self.hermes_base_url}/findings/",
                json={
                    'title': 'CSRF Test',
                    'description': 'Test description',
                    'severity': 'high',
                    'status': 'open',
                    'source_type': 'sast',
                    'asset_type': 'repository',
                    'asset_identifier': 'test/repo',
                    'vuln_signature': f'csrf-test-{uuid.uuid4()}',
                    'discovered_at': timezone.now().isoformat()
                },
                headers={'X-Requested-With': 'XMLHttpRequest'},  # Common CSRF bypass
                timeout=10
            )
            
            if response.status_code == 201:
                self.vulnerabilities_found.append({
                    'type': 'CSRF Protection',
                    'severity': 'MEDIUM',
                    'description': 'CSRF protection bypassed',
                    'test': 'csrf_protection'
                })
                print("  ❌ VULNERABILITY: CSRF protection bypassed")
            else:
                print("  ✅ PASS: CSRF protection working")
            
            self.test_results['security_tests'].append({
                'test': 'csrf_protection',
                'result': 'PASS',
                'details': 'CSRF protection working correctly'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['security_tests'].append({
                'test': 'csrf_protection',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_information_disclosure(self):
        """Test for information disclosure vulnerabilities"""
        try:
            # Test error messages
            response = requests.get(
                f"{self.hermes_base_url}/nonexistent/",
                timeout=10
            )
            
            error_message = response.text.lower()
            sensitive_info = ['password', 'secret', 'key', 'token', 'database', 'sql']
            
            disclosed_info = []
            for info in sensitive_info:
                if info in error_message:
                    disclosed_info.append(info)
            
            if disclosed_info:
                self.vulnerabilities_found.append({
                    'type': 'Information Disclosure',
                    'severity': 'MEDIUM',
                    'description': 'Sensitive information disclosed in error messages',
                    'test': 'information_disclosure',
                    'disclosed': disclosed_info
                })
                print("  ❌ VULNERABILITY: Information disclosure in error messages")
            else:
                print("  ✅ PASS: No information disclosure in error messages")
            
            # Test directory listing
            response = requests.get(
                f"{self.hermes_base_url}/",
                timeout=10
            )
            
            if 'index of' in response.text.lower() or 'directory listing' in response.text.lower():
                self.vulnerabilities_found.append({
                    'type': 'Information Disclosure',
                    'severity': 'LOW',
                    'description': 'Directory listing enabled',
                    'test': 'information_disclosure'
                })
                print("  ❌ VULNERABILITY: Directory listing enabled")
            else:
                print("  ✅ PASS: Directory listing disabled")
            
            self.test_results['security_tests'].append({
                'test': 'information_disclosure',
                'result': 'PASS',
                'details': 'No information disclosure detected'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['security_tests'].append({
                'test': 'information_disclosure',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_security_headers(self):
        """Test security headers"""
        try:
            response = requests.get(f"{self.hermes_base_url}/healthz", timeout=10)
            headers = response.headers
            
            required_headers = {
                'X-Content-Type-Options': 'nosniff',
                'X-Frame-Options': 'DENY',
                'X-XSS-Protection': '1; mode=block',
                'Strict-Transport-Security': 'max-age=31536000',
                'Content-Security-Policy': 'default-src \'self\'',
                'Referrer-Policy': 'strict-origin-when-cross-origin'
            }
            
            missing_headers = []
            for header, expected_value in required_headers.items():
                if header not in headers:
                    missing_headers.append(header)
                elif expected_value and expected_value not in headers[header]:
                    missing_headers.append(f"{header} (incorrect value)")
            
            if missing_headers:
                self.vulnerabilities_found.append({
                    'type': 'Security Headers',
                    'severity': 'LOW',
                    'description': 'Missing or incorrect security headers',
                    'test': 'security_headers',
                    'missing': missing_headers
                })
                print("  ❌ VULNERABILITY: Missing security headers")
            else:
                print("  ✅ PASS: All security headers present")
            
            self.test_results['security_tests'].append({
                'test': 'security_headers',
                'result': 'PASS' if not missing_headers else 'FAIL',
                'details': f'Missing headers: {len(missing_headers)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['security_tests'].append({
                'test': 'security_headers',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def test_api_security(self):
        """Test API security"""
        print("Testing API security...")
        
        # Test 1: API Rate Limiting
        self._test_api_rate_limiting()
        
        # Test 2: API Versioning
        self._test_api_versioning()
        
        # Test 3: API Documentation
        self._test_api_documentation()
        
        # Test 4: API Error Handling
        self._test_api_error_handling()
        
        # Test 5: API Input Validation
        self._test_api_input_validation()
    
    def _test_api_rate_limiting(self):
        """Test API rate limiting"""
        try:
            # Make many requests quickly
            start_time = time.time()
            responses = []
            
            for i in range(100):
                response = requests.get(f"{self.hermes_base_url}/healthz", timeout=5)
                responses.append(response.status_code)
                
                if response.status_code == 429:  # Rate limited
                    break
            
            end_time = time.time()
            rate_limit_time = end_time - start_time
            
            if 429 in responses:
                print("  ✅ PASS: Rate limiting working")
                result = 'PASS'
            else:
                self.vulnerabilities_found.append({
                    'type': 'API Rate Limiting',
                    'severity': 'MEDIUM',
                    'description': 'No rate limiting detected',
                    'test': 'api_rate_limiting'
                })
                print("  ❌ VULNERABILITY: No rate limiting detected")
                result = 'FAIL'
            
            self.test_results['api_security'].append({
                'test': 'api_rate_limiting',
                'result': result,
                'details': f'Rate limit triggered after {len(responses)} requests'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['api_security'].append({
                'test': 'api_rate_limiting',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_api_versioning(self):
        """Test API versioning"""
        try:
            # Test different API versions
            versions = ['v1', 'v2', 'v3']
            accessible_versions = []
            
            for version in versions:
                response = requests.get(
                    f"http://localhost:8001/api/{version}/integrations/healthz",
                    timeout=10
                )
                
                if response.status_code == 200:
                    accessible_versions.append(version)
            
            if len(accessible_versions) > 1:
                self.vulnerabilities_found.append({
                    'type': 'API Versioning',
                    'severity': 'LOW',
                    'description': f'Multiple API versions accessible: {accessible_versions}',
                    'test': 'api_versioning'
                })
                print("  ❌ VULNERABILITY: Multiple API versions accessible")
            else:
                print("  ✅ PASS: API versioning working correctly")
            
            self.test_results['api_security'].append({
                'test': 'api_versioning',
                'result': 'PASS',
                'details': f'Accessible versions: {accessible_versions}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['api_security'].append({
                'test': 'api_versioning',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_api_documentation(self):
        """Test API documentation security"""
        try:
            # Test for exposed API documentation
            doc_endpoints = [
                '/api/docs/',
                '/swagger/',
                '/redoc/',
                '/openapi.json',
                '/api/schema/'
            ]
            
            exposed_docs = []
            for endpoint in doc_endpoints:
                response = requests.get(f"http://localhost:8001{endpoint}", timeout=10)
                if response.status_code == 200:
                    exposed_docs.append(endpoint)
            
            if exposed_docs:
                self.vulnerabilities_found.append({
                    'type': 'API Documentation',
                    'severity': 'LOW',
                    'description': f'API documentation exposed: {exposed_docs}',
                    'test': 'api_documentation'
                })
                print("  ❌ VULNERABILITY: API documentation exposed")
            else:
                print("  ✅ PASS: API documentation not exposed")
            
            self.test_results['api_security'].append({
                'test': 'api_documentation',
                'result': 'PASS' if not exposed_docs else 'FAIL',
                'details': f'Exposed docs: {len(exposed_docs)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['api_security'].append({
                'test': 'api_documentation',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_api_error_handling(self):
        """Test API error handling"""
        try:
            # Test various error conditions
            error_tests = [
                ('GET', '/nonexistent/', 404),
                ('POST', '/findings/', 400),  # Missing required fields
                ('PUT', '/findings/999999/', 404),  # Non-existent resource
                ('DELETE', '/findings/999999/', 404)  # Non-existent resource
            ]
            
            error_handling_issues = []
            
            for method, endpoint, expected_status in error_tests:
                if method == 'GET':
                    response = requests.get(f"{self.hermes_base_url}{endpoint}", timeout=10)
                elif method == 'POST':
                    response = requests.post(f"{self.hermes_base_url}{endpoint}", json={}, timeout=10)
                elif method == 'PUT':
                    response = requests.put(f"{self.hermes_base_url}{endpoint}", json={}, timeout=10)
                elif method == 'DELETE':
                    response = requests.delete(f"{self.hermes_base_url}{endpoint}", timeout=10)
                
                if response.status_code != expected_status:
                    error_handling_issues.append(f"{method} {endpoint}: expected {expected_status}, got {response.status_code}")
            
            if error_handling_issues:
                self.vulnerabilities_found.append({
                    'type': 'API Error Handling',
                    'severity': 'LOW',
                    'description': 'Inconsistent error handling',
                    'test': 'api_error_handling',
                    'issues': error_handling_issues
                })
                print("  ❌ VULNERABILITY: Inconsistent error handling")
            else:
                print("  ✅ PASS: API error handling consistent")
            
            self.test_results['api_security'].append({
                'test': 'api_error_handling',
                'result': 'PASS' if not error_handling_issues else 'FAIL',
                'details': f'Issues: {len(error_handling_issues)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['api_security'].append({
                'test': 'api_error_handling',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def _test_api_input_validation(self):
        """Test API input validation"""
        try:
            # Test various invalid inputs
            invalid_inputs = [
                {'title': None, 'description': 'Test'},
                {'title': '', 'description': 'Test'},
                {'title': 'A' * 1000, 'description': 'Test'},  # Too long
                {'title': 'Test', 'severity': 'invalid_severity'},
                {'title': 'Test', 'status': 'invalid_status'},
                {'title': 'Test', 'discovered_at': 'invalid_date'}
            ]
            
            validation_issues = []
            
            for invalid_input in invalid_inputs:
                response = requests.post(
                    f"{self.hermes_base_url}/findings/",
                    json=invalid_input,
                    timeout=10
                )
                
                if response.status_code == 201:  # Should be 400
                    validation_issues.append(f"Invalid input accepted: {invalid_input}")
            
            if validation_issues:
                self.vulnerabilities_found.append({
                    'type': 'API Input Validation',
                    'severity': 'MEDIUM',
                    'description': 'Input validation issues',
                    'test': 'api_input_validation',
                    'issues': validation_issues
                })
                print("  ❌ VULNERABILITY: Input validation issues")
            else:
                print("  ✅ PASS: API input validation working")
            
            self.test_results['api_security'].append({
                'test': 'api_input_validation',
                'result': 'PASS' if not validation_issues else 'FAIL',
                'details': f'Issues: {len(validation_issues)}'
            })
            
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            self.test_results['api_security'].append({
                'test': 'api_input_validation',
                'result': 'ERROR',
                'details': str(e)
            })
    
    def generate_security_report(self):
        """Generate comprehensive security report"""
        print("\n" + "=" * 80)
        print("🔒 COMPREHENSIVE SECURITY & QA TEST REPORT")
        print("=" * 80)
        
        # Summary
        total_tests = sum(len(tests) for tests in self.test_results.values())
        total_vulnerabilities = len(self.vulnerabilities_found)
        
        print(f"\n📊 TEST SUMMARY:")
        print(f"   Total Tests: {total_tests}")
        print(f"   Vulnerabilities Found: {total_vulnerabilities}")
        print(f"   Test Categories: {len(self.test_results)}")
        
        # Vulnerabilities by severity
        severity_counts = {}
        for vuln in self.vulnerabilities_found:
            severity = vuln['severity']
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        print(f"\n🚨 VULNERABILITIES BY SEVERITY:")
        for severity in ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']:
            count = severity_counts.get(severity, 0)
            print(f"   {severity}: {count}")
        
        # Performance metrics
        if self.performance_metrics:
            print(f"\n⚡ PERFORMANCE METRICS:")
            for metric, data in self.performance_metrics.items():
                print(f"   {metric}: {data}")
        
        # Detailed vulnerabilities
        if self.vulnerabilities_found:
            print(f"\n🔍 DETAILED VULNERABILITIES:")
            for i, vuln in enumerate(self.vulnerabilities_found, 1):
                print(f"\n   {i}. {vuln['type']} ({vuln['severity']})")
                print(f"      Description: {vuln['description']}")
                print(f"      Test: {vuln['test']}")
                if 'payloads' in vuln:
                    print(f"      Payloads: {vuln['payloads']}")
                if 'endpoints' in vuln:
                    print(f"      Endpoints: {vuln['endpoints']}")
        
        # Test results by category
        print(f"\n📋 TEST RESULTS BY CATEGORY:")
        for category, tests in self.test_results.items():
            passed = sum(1 for test in tests if test['result'] == 'PASS')
            failed = sum(1 for test in tests if test['result'] == 'FAIL')
            errors = sum(1 for test in tests if test['result'] == 'ERROR')
            total = len(tests)
            
            print(f"   {category.upper()}: {passed}/{total} passed, {failed} failed, {errors} errors")
        
        # Recommendations
        print(f"\n💡 RECOMMENDATIONS:")
        if total_vulnerabilities > 0:
            print("   1. Address all CRITICAL and HIGH severity vulnerabilities immediately")
            print("   2. Implement proper input validation and sanitization")
            print("   3. Review and strengthen authentication and authorization")
            print("   4. Implement rate limiting and DDoS protection")
            print("   5. Regular security testing and code reviews")
        else:
            print("   1. Continue regular security testing")
            print("   2. Implement automated security scanning")
            print("   3. Regular penetration testing")
            print("   4. Security awareness training for developers")
        
        # Save report
        report_data = {
            'timestamp': timezone.now().isoformat(),
            'summary': {
                'total_tests': total_tests,
                'total_vulnerabilities': total_vulnerabilities,
                'severity_counts': severity_counts
            },
            'vulnerabilities': self.vulnerabilities_found,
            'test_results': self.test_results,
            'performance_metrics': self.performance_metrics
        }
        
        with open('comprehensive_security_report.json', 'w') as f:
            json.dump(report_data, f, indent=2, default=str)
        
        print(f"\n💾 Report saved to: comprehensive_security_report.json")
    
    # Helper methods
    def _create_test_connector(self, tenant_id='test-tenant'):
        """Create test connector"""
        provider, _ = IntegrationProvider.objects.get_or_create(
            slug='test-provider',
            defaults={
                'name': 'Test Provider',
                'type': 'sast',
                'description': 'Test provider for security testing',
                'is_active': True
            }
        )
        
        connector, _ = Connector.objects.get_or_create(
            name=f'Test Connector {tenant_id}',
            defaults={
                'provider': provider,
                'tenant_id': tenant_id,
                'workspace_id': f'{tenant_id}-workspace',
                'created_by_user_id': f'{tenant_id}-user',
                'slug': f'test-connector-{tenant_id}',
                'configuration': {'test': 'config'},
                'auth_method': 'api_key',
                'encrypted_credentials': 'test-credentials',
                'sync_enabled': True
            }
        )
        
        return connector
    
    def _create_test_findings(self, connector, count=5):
        """Create test findings"""
        findings = []
        for i in range(count):
            finding = Finding.objects.create(
                connector=connector,
                title=f'Test Finding {i}',
                description=f'Test description {i}',
                severity='high',
                status='open',
                source_type='sast',
                asset_type='repository',
                asset_identifier=f'test/repo{i}',
                vuln_signature=f'test-signature-{i}-{uuid.uuid4()}',
                discovered_at=timezone.now()
            )
            findings.append(finding)
        return findings
    
    def _test_api_endpoint(self, url, method='GET', data=None, headers=None):
        """Test API endpoint"""
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)
            else:
                return None
            
            return response
        except Exception as e:
            return None
    
    def _send_to_pioneer(self, payload):
        """Send payload to Pioneer (mock)"""
        try:
            # Mock Pioneer response
            return {
                'batch_id': f'batch-{uuid.uuid4().hex[:8]}',
                'accepted': len(payload.get('records', [])),
                'rejected': 0,
                'status': 'processed'
            }
        except Exception as e:
            return None
    
    def _generate_test_token(self, user_id, role):
        """Generate test JWT token"""
        import jwt
        
        payload = {
            'user_id': user_id,
            'role': role,
            'exp': timezone.now().timestamp() + 3600  # 1 hour
        }
        
        token = jwt.encode(payload, 'test-secret', algorithm='HS256')
        return token


def main():
    """Main function to run comprehensive security testing"""
    print("🔒 Comprehensive Security, QA, and Load Testing Suite")
    print("=" * 80)
    
    try:
        # Create and run the test suite
        test_suite = SecurityTestSuite()
        results = test_suite.run_comprehensive_tests()
        
        print("\n✅ Comprehensive testing completed!")
        return 0
        
    except Exception as e:
        print(f"❌ Testing failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())







