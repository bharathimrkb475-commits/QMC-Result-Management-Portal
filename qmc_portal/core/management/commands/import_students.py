from django.core.management.base import BaseCommand, CommandError
from qmc_portal.core.csv_import import import_csv_data, DEFAULT_CSV_PATH


class Command(BaseCommand):
    help = 'Import student data from the project data.csv file into the database.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--csv-file',
            type=str,
            help='Optional CSV file path. Defaults to the project data.csv file.',
            default=None,
        )

    def handle(self, *args, **options):
        csv_path = options['csv_file'] or DEFAULT_CSV_PATH
        try:
            summary = import_csv_data(csv_path, debug=False)
            # Print detailed debugging summary
            self.stdout.write(self.style.SUCCESS(f'Total rows found: {summary.get("total_rows", 0)}'))
            self.stdout.write(self.style.SUCCESS(f'Imported (new students): {summary.get("imported_rows", 0)}'))
            self.stdout.write(self.style.SUCCESS(f'Updated rows: {summary.get("updated_rows", 0)}'))
            self.stdout.write(self.style.SUCCESS(f'Created counts: {dict(summary.get("created", {}))}'))
            self.stdout.write(self.style.SUCCESS(f'Updated counts: {dict(summary.get("updated", {}))}'))
            missing = summary.get('missing_columns', [])
            invalid = summary.get('invalid_rows', [])
            if missing:
                self.stdout.write(self.style.WARNING(f'Missing columns or unmapped fields: {missing}'))
            if invalid:
                self.stdout.write(self.style.WARNING(f'Invalid rows: {invalid}'))
        except FileNotFoundError:
            raise CommandError(f'File not found: {csv_path}')
        except Exception as exc:
            raise CommandError(f'Failed import: {exc}')
