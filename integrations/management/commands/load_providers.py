"""Django management command to load integration providers from CSV"""
import csv
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from integrations.models import IntegrationProvider, IntegrationType


class Command(BaseCommand):
    help = 'Load integration providers from CSV file'

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            type=str,
            default='integration_providers_full_seed.csv',
            help='Path to CSV file (default: integration_providers_full_seed.csv in project root)'
        )
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing providers before loading'
        )

    def handle(self, *args, **options):
        csv_file = options['file']
        
        # Try to find the CSV file
        if not Path(csv_file).exists():
            # Try in project root
            project_root = Path(__file__).resolve().parent.parent.parent.parent
            csv_file = project_root / csv_file
        
        if not Path(csv_file).exists():
            raise CommandError(f'CSV file not found: {csv_file}')
        
        self.stdout.write(self.style.SUCCESS(f'Loading providers from: {csv_file}'))
        
        # Clear existing providers if requested
        if options['clear']:
            count = IntegrationProvider.objects.count()
            IntegrationProvider.objects.all().delete()
            self.stdout.write(self.style.WARNING(f'Deleted {count} existing providers'))
        
        # Load providers from CSV
        created_count = 0
        updated_count = 0
        skipped_count = 0
        
        with open(csv_file, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                integration_type = row['IntegrationType'].lower()
                provider_name = row['ProviderName']
                slug = row['Slug']
                auth_method = row['AuthMethod']
                doc_url = row['DocumentationURL']
                
                # Validate integration type
                if integration_type not in [choice[0] for choice in IntegrationType.choices]:
                    self.stdout.write(self.style.WARNING(
                        f'Skipping {provider_name}: Unknown type "{integration_type}"'
                    ))
                    skipped_count += 1
                    continue
                
                # Create or update provider
                provider, created = IntegrationProvider.objects.update_or_create(
                    slug=slug,
                    defaults={
                        'type': integration_type,
                        'name': provider_name,
                        'documentation_url': doc_url,
                        'supported_auth_methods': [auth_method] if auth_method != 'none' else [],
                        'is_active': True,
                    }
                )
                
                if created:
                    created_count += 1
                    self.stdout.write(f'  ✓ Created: {provider_name} ({integration_type})')
                else:
                    updated_count += 1
                    self.stdout.write(f'  ↻ Updated: {provider_name} ({integration_type})')
        
        # Summary
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write(self.style.SUCCESS(f'Import complete!'))
        self.stdout.write(self.style.SUCCESS(f'  Created: {created_count}'))
        self.stdout.write(self.style.SUCCESS(f'  Updated: {updated_count}'))
        if skipped_count > 0:
            self.stdout.write(self.style.WARNING(f'  Skipped: {skipped_count}'))
        self.stdout.write(self.style.SUCCESS(f'  Total:   {created_count + updated_count}'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
        
        # Show breakdown by type
        self.stdout.write('')
        self.stdout.write('Providers by type:')
        for choice in IntegrationType.choices:
            type_code, type_label = choice
            count = IntegrationProvider.objects.filter(type=type_code).count()
            if count > 0:
                self.stdout.write(f'  {type_label:40s} {count:3d} providers')

