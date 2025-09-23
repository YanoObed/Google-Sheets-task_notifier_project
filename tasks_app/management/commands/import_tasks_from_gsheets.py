import gspread
import pandas as pd
from django.core.management.base import BaseCommand
from django.conf import settings
from datetime import datetime
from django.contrib.auth.models import User
from tasks_app.models import Department, Task, NotificationRecipient

class Command(BaseCommand):
    help = 'Imports task data from a specified Google Sheet. Updates existing tasks based on ABR Task and Department.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting data import from Google Sheet...'))
        try:
            # Authenticate with Google Sheets using the service account key
            gc = gspread.service_account(filename=settings.GOOGLE_SHEETS_SERVICE_ACCOUNT_KEY_PATH)
            spreadsheet = gc.open_by_key(settings.GOOGLE_SHEET_ID)
            worksheet = spreadsheet.worksheet(settings.GOOGLE_SHEET_NAME)

            # Get all records as a list of dictionaries
            data = worksheet.get_all_records()

            if not data:
                self.stdout.write(self.style.WARNING('No data found in the Google Sheet. Exiting import.'))
                return

            # Process data using pandas for convenience
            df = pd.DataFrame(data)

            # --- Data Cleaning and Type Conversion (Crucial!) ---
            # Standardize column names
            # IMPORTANT: The LEFT side of the colon must EXACTLY match your Google Sheet header row
            # The RIGHT side is the name your script (and models) expect (snake_case)
            df.rename(columns={
                'ABR Task': 'abr_task',
                'Department': 'department_name',
                'Priority Level A': 'priority_level', # <--- Mapped from your sheet
                # If you want to use 'Priority Level B', change the above line to:
                # 'Priority Level B': 'priority_level',
                'TaskUnit': 'task_unit',             # <--- Mapped from your sheet
                'Owner': 'owner_names',
                'Status': 'status',
                'Start date': 'start_date',
                'Frequency': 'frequency',
                'End date': 'end_date',
                'Milestone': 'milestone',
                'Deliverable': 'deliverable',
                'Notes': 'notes',
            }, inplace=True)

            # Ensure all expected columns exist, fill missing with empty string/None
            expected_columns = [
                'abr_task', 'department_name', 'priority_level', 'task_unit',
                'owner_names', 'status', 'start_date', 'frequency', 'end_date',
                'milestone', 'deliverable', 'notes'
            ]
            for col in expected_columns:
                if col not in df.columns:
                    self.stderr.write(self.style.WARNING(f"Missing expected column '{col}' in Google Sheet (after rename). Filling with None."))
                    df[col] = None # Or '' if you prefer empty strings for text fields

            # Convert date columns using errors='coerce' to turn unparseable dates into NaT (Not a Time)
            for date_col in ['start_date', 'end_date']:
                # Added dayfirst=True assuming your dates are in DD/MM/YYYY format.
                # If your dates are MM/DD/YYYY, you can remove dayfirst=True or set to False.
                df[date_col] = pd.to_datetime(df[date_col], errors='coerce', dayfirst=True).dt.date


            # Fill NaN values for string fields with empty string for consistency
            string_cols = ['task_unit', 'milestone', 'deliverable', 'notes', 'owner_names', 'frequency']
            for col in string_cols:
                if col in df.columns:
                    df[col] = df[col].fillna('')

            # --- Removed the df.dropna() logic as per your request ---
            # All rows will now be attempted to be processed, but
            # an explicit check below will skip rows missing critical unique identifiers.

            # --- Owner Email Mapping ---
            owner_email_map = {
                "Alexander Mumina": "alexander_mumina@insupplyhealth.com",
                "Carol Kimani": "carol_kimani@insupplyhealth.com",
                "Edward Nduati": "edward_nduati@insupplyhealth.com",
                "Jacob Kusero": "jacob_kusero@insupplyhealth.com",
                "Kevin Birgen": "kevin_birgen@insupplyhealth.com",
                "Wangui Kariuki": "wangui_kariuki@insupplyhealth.com",
                "Yasmin Chandani": "yasmin_chandani@insupplyhealth.com",
                "Yolanda Lucas": "yolanda_lucas@insupplyhealth.com"
            }

            # Get valid choices from Django models to validate incoming data
            valid_priorities = [choice[0] for choice in Task.PRIORITY_CHOICES]
            valid_statuses = [choice[0] for choice in Task.STATUS_CHOICES]
            valid_frequencies = [choice[0] for choice in Task.FREQUENCY_CHOICES]


            for index, row in df.iterrows():
                # Convert row to dictionary for easier access (fillna already done)
                row_dict = row.to_dict()

                try:
                    # Validate and default invalid choices
                    priority_level = row_dict.get('priority_level')
                    if priority_level not in valid_priorities:
                        priority_level = 'Medium' # Default if invalid or missing
                        self.stdout.write(self.style.WARNING(f"Row {index+2}: Invalid priority '{row_dict.get('priority_level')}', defaulting to '{priority_level}' for task '{row_dict.get('abr_task')}'."))

                    status = row_dict.get('status')
                    if status not in valid_statuses:
                        status = 'Not Started' # Default if invalid or missing
                        self.stdout.write(self.style.WARNING(f"Row {index+2}: Invalid status '{row_dict.get('status')}', defaulting to '{status}' for task '{row_dict.get('abr_task')}'."))

                    frequency = row_dict.get('frequency')
                    if frequency not in valid_frequencies:
                        frequency = 'N/A' # Default if invalid or missing
                        self.stdout.write(self.style.WARNING(f"Row {index+2}: Invalid frequency '{row_dict.get('frequency')}', defaulting to '{frequency}' for task '{row_dict.get('abr_task')}'."))

                    # --- Critical Check for Task Uniqueness ---
                    # Ensure abr_task and department_name are not empty for update_or_create
                    abr_task_val = row_dict.get('abr_task')
                    department_name_val = row_dict.get('department_name')

                    # If ABR Task or Department is empty, skip this row and log an error
                    if not abr_task_val or not str(department_name_val).strip(): # Convert department to string for check
                        self.stderr.write(self.style.ERROR(
                            f"Skipping row {index+2} (Sheet Row {index+2}) due to empty 'ABR Task' ('{abr_task_val}') or 'Department' ('{department_name_val}'). "
                            "These are essential for unique task identification."
                        ))
                        continue # Skip to the next row if essential unique identifiers are missing

                    # Get or create Department
                    department, created_dept = Department.objects.get_or_create(name=department_name_val)
                    if created_dept:
                        self.stdout.write(self.style.SUCCESS(f'Created new department: {department.name}'))

                    # Handle Owners (comma-separated names in the sheet)
                    owner_list = [name.strip() for name in row_dict['owner_names'].split(',') if name.strip()]
                    owners = []
                    for owner_name in owner_list:
                        username = owner_name.replace(" ", "").lower()
                        name_parts = owner_name.split(' ', 1)
                        first_name = name_parts[0] if name_parts else ''
                        last_name = name_parts[1] if len(name_parts) > 1 else ''

                        # Get the email from the map, default to a generic one if not found
                        email_address = owner_email_map.get(owner_name, f"{username}@example.com")

                        user, created_user = User.objects.get_or_create(
                            username=username,
                            defaults={
                                'first_name': first_name,
                                'last_name': last_name,
                                'email': email_address
                            }
                        )
                        # If user exists but has a generic email, update it with the mapped email if it's not generic
                        if not created_user and user.email.endswith('@example.com') and not email_address.endswith('@example.com'):
                            user.email = email_address
                            user.save()
                            self.stdout.write(self.style.WARNING(f'Updated email for existing user: {user.username} to {user.email}'))
                        elif created_user:
                            self.stdout.write(self.style.SUCCESS(f'Created new user: {user.username} with email {user.email}'))

                        owners.append(user)

                        # Ensure NotificationRecipient exists for the user
                        NotificationRecipient.objects.get_or_create(user=user)


                    # Update or create Task
                    task_defaults = {
                        'priority_level': priority_level,
                        'task_unit': row_dict['task_unit'],
                        'status': status,
                        'start_date': row_dict['start_date'],
                        'frequency': frequency,
                        'end_date': row_dict['end_date'],
                        'milestone': row_dict['milestone'],
                        'deliverable': row_dict['deliverable'],
                        'notes': row_dict['notes'],
                    }

                    task, created_task = Task.objects.update_or_create(
                        abr_task=abr_task_val, # Use validated value
                        department=department,
                        defaults=task_defaults
                    )

                    task.owner.set(owners)

                    if created_task:
                        self.stdout.write(self.style.SUCCESS(f'Successfully created task: "{task.abr_task}" in {department.name}'))
                    else:
                        self.stdout.write(self.style.WARNING(f'Successfully updated task: "{task.abr_task}" in {department.name}'))

                except KeyError as ke:
                    self.stderr.write(self.style.ERROR(f'Skipping row {index+2} (Sheet Row {index+2}) due to missing data: {ke}. Ensure all required columns are present and correctly named.'))
                except Exception as e:
                    task_id_info = row_dict.get('abr_task', 'N/A')
                    self.stderr.write(self.style.ERROR(f'Error processing row {index+2} (Sheet Row {index+2}, Task: "{task_id_info}"): {e}. Row skipped.'))

        except gspread.exceptions.SpreadsheetNotFound:
            self.stderr.write(self.style.ERROR(f'Google Sheet with ID "{settings.GOOGLE_SHEET_ID}" not found. Check ID and sharing permissions.'))
        except gspread.exceptions.WorksheetNotFound:
            self.stderr.write(self.style.ERROR(f'Worksheet "{settings.GOOGLE_SHEET_NAME}" not found in spreadsheet "{settings.GOOGLE_SHEET_ID}".'))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f'General error during Google Sheet import: {e}'))

        self.stdout.write(self.style.SUCCESS('Google Sheet data import complete.'))