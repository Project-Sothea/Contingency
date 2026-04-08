import os

import sys

# Add the parent directory of 'columns' to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../")))
import pandas as pd
import columns
from columns import Types

"""
Merge uploaded DataSheet.xlsx and PrescriptionLines.xlsx files into consolidated CSVs.

Reads all DataSheet.xlsx and PrescriptionLines.xlsx files from the uploads directory,
validates their columns against types.csv, then merges them by taking the first non-null
value per patient (grouped by Registration ID for patient data, and by Registration ID +
Drug Code for prescription lines).

Outputs:
  - merged_output.csv              — merged patient data, ready for the Importer
  - merged_prescription_lines.csv  — merged prescription lines, ready for the Importer
"""


class Merger:
    def __init__(self, uploads_directory_file_path: str, types_file_path: str, merge_cols=None):
        """
        Initialize the Merger object with the directory containing XLSX / CSV files.

        Args:
            directory (str): Path to the directory containing the XLSX / CSV files.
        """
        self.types: columns.Types = None
        self.directory = uploads_directory_file_path
        self.types_file_path: str = types_file_path
        self.dataframes: list[pd.DataFrame] = []  # Patient data dataframes
        self.prescription_dataframes: list[pd.DataFrame] = []  # Prescription lines dataframes
        self.df: pd.DataFrame = None
        self.prescription_df: pd.DataFrame = None
        self.merge_cols: list[str] = merge_cols if merge_cols is not None else [] # String value of columns to merge on

    def initialise(self):
        """
        Do necessary initialisations for the Merger class
        Initialise the 'Types' object with the types CSV file.
        """
        try:
            self.types = Types(self.types_file_path)
            print(f"Types '{self.types_file_path}' read successfully!")
        except Exception as e:
            print(f"Error reading types file '{self.types_file_path}': {e}")

    def readDataSheets(self):
        """
        Read all XLSX / CSV files in the specified directory and check for issues.

        Returns:
            dataframes (list): List of dataframes read from XLSX / CSV files.
        """
        # Lists to store dataframes
        dataframes = []  # Patient data
        prescription_dataframes = []  # Prescription lines

        # Initialize a list to keep track of files/columns with issues
        problems = []

        # Generate lists of valid datasheet column names from self.categories
        # Only include required columns for validation, but allow optional columns too
        valid_columns = set()  # Patient data columns (all columns, required and optional)
        valid_prescription_columns = set()  # Prescription lines columns (all columns)
        required_columns = set()  # Required patient data columns only
        required_prescription_columns = set()  # Required prescription lines columns only
        
        for category in self.types.categories:
            if category.name.lower() == 'prescription lines' or category.name.lower() == 'prescriptionlines':
                for field in category.fields:
                    valid_prescription_columns.add(field.datasheet_name)
                    if field.required:
                        required_prescription_columns.add(field.datasheet_name)
            else:
                for field in category.fields:
                    valid_columns.add(field.datasheet_name)
                    if field.required:
                        required_columns.add(field.datasheet_name)

        for file in os.listdir(self.directory):
            if file.endswith(".csv") or file.endswith(".xlsx"):
                file_path = os.path.join(self.directory, file)
                print(f"Reading file: {file_path}")

                try:
                    if file.endswith(".csv"):
                        # CSV files only contain patient data
                        df = pd.read_csv(file_path)
                        
                        # Validate patient data columns
                        columns_in_file = set(df.columns)
                        invalid_columns = columns_in_file - valid_columns
                        # Only check for missing REQUIRED columns
                        missing_columns = required_columns - columns_in_file

                        if invalid_columns or missing_columns:
                            problems.append({
                                "file": file,
                                "invalid_columns": list(invalid_columns),
                                "missing_columns": list(missing_columns)
                            })
                            print(f"Skipping file {file} due to column mismatches.")
                            continue

                        # Check for duplicate Registration ID
                        if 'Registration ID*' in df.columns:
                            duplicates = df[df.duplicated(subset=['Registration ID*'], keep=False)]
                            if not duplicates.empty:
                                problems.append({
                                    "file": file,
                                    "duplicates": duplicates[['Registration ID*']].to_dict(orient='records')
                                })
                                print(f"File {file} has duplicate Registration ID entries.")

                        dataframes.append(df)
                        
                    elif file.endswith("PrescriptionLines.xlsx"):
                        # Standalone PrescriptionLines.xlsx file
                        try:
                            df_prescription = pd.read_excel(file_path, sheet_name="Prescription Lines")
                            
                            # Validate prescription columns
                            columns_in_file = set(df_prescription.columns)
                            invalid_columns = columns_in_file - valid_prescription_columns
                            # Only check for missing REQUIRED columns
                            missing_columns = required_prescription_columns - columns_in_file

                            if invalid_columns or missing_columns:
                                problems.append({
                                    "file": file,
                                    "invalid_columns": list(invalid_columns),
                                    "missing_columns": list(missing_columns)
                                })
                                print(f"Skipping Prescription Lines file {file} due to column mismatches.")
                            else:
                                # Validate that Drug Code is present and not empty
                                if 'Drug Code*' in df_prescription.columns:
                                    missing_drug_code = df_prescription[df_prescription['Drug Code*'].isna() | (df_prescription['Drug Code*'] == '')]
                                    if not missing_drug_code.empty:
                                        problems.append({
                                            "file": file,
                                            "missing_drug_code_rows": len(missing_drug_code),
                                            "message": f"Found {len(missing_drug_code)} rows with missing Drug Code"
                                        })
                                        print(f"File {file} has rows with missing Drug Code (required field).")
                                
                                prescription_dataframes.append(df_prescription)
                        except Exception as e:
                            problems.append({
                                "file": file,
                                "error": str(e)
                            })
                            print(f"Error reading PrescriptionLines.xlsx file {file}: {e}")
                    
                    elif file.endswith("DataSheet.xlsx"):
                        # Excel files have both sheets
                        # Read DataSheet (patient data)
                        try:
                            df_patient = pd.read_excel(file_path, sheet_name="DataSheet")
                            
                            # Validate patient data columns
                            columns_in_file = set(df_patient.columns)
                            invalid_columns = columns_in_file - valid_columns
                            # Only check for missing REQUIRED columns
                            missing_columns = required_columns - columns_in_file

                            if invalid_columns or missing_columns:
                                problems.append({
                                    "file": file + " (DataSheet)",
                                    "invalid_columns": list(invalid_columns),
                                    "missing_columns": list(missing_columns)
                                })
                                print(f"Skipping DataSheet from {file} due to column mismatches.")
                            else:
                                # Check for duplicate Registration ID
                                if 'Registration ID*' in df_patient.columns:
                                    duplicates = df_patient[df_patient.duplicated(subset=['Registration ID*'], keep=False)]
                                    if not duplicates.empty:
                                        problems.append({
                                            "file": file + " (DataSheet)",
                                            "duplicates": duplicates[['Registration ID*']].to_dict(orient='records')
                                        })
                                        print(f"DataSheet in {file} has duplicate Registration ID entries.")
                                
                                dataframes.append(df_patient)
                        except Exception as e:
                            problems.append({
                                "file": file + " (DataSheet)",
                                "error": str(e)
                            })
                            print(f"Error reading DataSheet from {file}: {e}")

                        # Read Prescription Lines sheet
                        try:
                            df_prescription = pd.read_excel(file_path, sheet_name="Prescription Lines")
                            
                            # Validate prescription columns
                            columns_in_file = set(df_prescription.columns)
                            invalid_columns = columns_in_file - valid_prescription_columns
                            # Only check for missing REQUIRED columns
                            missing_columns = required_prescription_columns - columns_in_file

                            if invalid_columns or missing_columns:
                                problems.append({
                                    "file": file + " (Prescription Lines)",
                                    "invalid_columns": list(invalid_columns),
                                    "missing_columns": list(missing_columns)
                                })
                                print(f"Skipping Prescription Lines from {file} due to column mismatches.")
                            else:
                                # Validate that Drug Code is present and not empty
                                if 'Drug Code*' in df_prescription.columns:
                                    missing_drug_code = df_prescription[df_prescription['Drug Code*'].isna() | (df_prescription['Drug Code*'] == '')]
                                    if not missing_drug_code.empty:
                                        problems.append({
                                            "file": file + " (Prescription Lines)",
                                            "missing_drug_code_rows": len(missing_drug_code),
                                            "message": f"Found {len(missing_drug_code)} rows with missing Drug Code"
                                        })
                                        print(f"Prescription Lines in {file} has rows with missing Drug Code (required field).")
                                
                                prescription_dataframes.append(df_prescription)
                        except Exception as e:
                            # Prescription Lines sheet might not exist - that's okay
                            if "Worksheet named" not in str(e) and "does not exist" not in str(e):
                                problems.append({
                                    "file": file + " (Prescription Lines)",
                                    "error": str(e)
                                })
                                print(f"Error reading Prescription Lines from {file}: {e}")

                except Exception as e:
                    print(f"Error reading file {file}: {e}")

        # Print problems if there are any
        if problems:
            print("Validation issues found:")
            for problem in problems:
                print(f"File: {problem.get('file')}")
                if "invalid_columns" in problem:
                    print(f"  Invalid columns: {', '.join(problem['invalid_columns'])}")
                if "missing_columns" in problem:
                    print(f"  Missing columns: {', '.join(problem['missing_columns'])}")
                if "duplicates" in problem:
                    print("  Duplicate Registration ID entries:")
                    for duplicate in problem['duplicates']:
                        print(f"    {duplicate}")
                if "error" in problem:
                    print(f"  Error: {problem['error']}")
        else:
            print("All files have valid columns and no duplicate IDs.")

        # Store the dataframes in the class
        self.dataframes = dataframes
        self.prescription_dataframes = prescription_dataframes

    def mergeDataSheets(self, output_file="merged_output.csv", prescription_output_file="merged_prescription_lines.csv"):
        """
        Merge read dataframes on 'id' column for patient data.
        Merge prescription lines dataframes on 'id' (patient registration ID) and 'pl_drug_code' columns.

        Args:
            output_file (str): Name of the output file to save the merged patient data.
            prescription_output_file (str): Name of the output file to save the merged prescription lines.
        """
        # Define aggregation function that takes first non-null value
        def first_non_null(series):
            """Return first non-null value, or null if all are null"""
            non_null = series.dropna()
            return non_null.iloc[0] if len(non_null) > 0 else None

        # Merge patient data dataframes on 'id'
        if self.dataframes:
            # For every dataframe, rename its columns
            self.renameColumns()

            # Set column types before pd concat
            self.setColumntypes()

            # Concatenate dataframes
            self.df = pd.concat(self.dataframes, ignore_index=True)

            # Rename columns based on the types (second pass - redundant but kept for compatibility)
            self.renameColumns()

            # Group by 'id' and aggregate using first non-null value for each column
            agg_dict = {col: first_non_null for col in self.df.columns if col not in self.merge_cols}
            self.df = self.df.groupby(self.merge_cols, as_index=False).agg(agg_dict)

            # Save the merged dataframe to a new CSV file
            self.df.to_csv(output_file, index=False)
            print(f"Merged patient data file saved as: {output_file}")
        else:
            print("No valid patient data files to merge.")

        # Merge prescription lines dataframes on Registration ID and Drug Code
        if self.prescription_dataframes:
            # Rename prescription line columns
            self.renamePrescriptionColumns()

            # Set column types for prescription lines
            self.setPrescriptionColumntypes()

            # Concatenate all prescription line dataframes
            self.prescription_df = pd.concat(self.prescription_dataframes, ignore_index=True)

            # Merge on Registration ID (id - patient's registration ID) and Drug Code (pl_drug_code)
            merge_cols = ['id', 'pl_drug_code']
            
            # Verify merge columns exist
            missing_cols = [col for col in merge_cols if col not in self.prescription_df.columns]
            if missing_cols:
                print(f"Warning: Missing merge columns {missing_cols} in prescription lines data. Cannot merge.")
                # Save without merging as fallback
                self.prescription_df.to_csv(prescription_output_file, index=False)
                print(f"Prescription lines file saved as: {prescription_output_file} (without merging)")
            else:
                # Group by merge columns and aggregate using first non-null value for each column
                agg_dict = {col: first_non_null for col in self.prescription_df.columns if col not in merge_cols}
                self.prescription_df = self.prescription_df.groupby(merge_cols, as_index=False).agg(agg_dict)

                # Save the merged prescription lines to a CSV file
                self.prescription_df.to_csv(prescription_output_file, index=False)
                print(f"Merged prescription lines file saved as: {prescription_output_file}")
        else:
            print("No prescription lines data to merge.")

    def renameColumns(self):
        """
        Renames the columns of the existing DataFrame based on a datasheet_name to csv_name mapping.
        Only renames columns for patient data (excludes prescription lines).

        Raises:
            ValueError: If self.types or self.dataframes is not initialized.
        """
        # Check if self.types and self.dataframes are initialized
        if self.types is None:
            raise ValueError(
                "The 'types' object is not initialized. Please initialize 'self.types' before renaming columns.")
        if not self.dataframes:
            return

        # Generate a mapping from datasheet_name to csv_name (exclude prescription lines)
        datasheet_to_csv_map = {}
        for category in self.types.categories:
            if category.name.lower() != 'prescription lines' and category.name.lower() != 'prescriptionlines':
                for field in category.fields:
                    datasheet_to_csv_map[field.datasheet_name] = field.csv_name

        # Rename the columns for each dataframe in self.dataframes
        for dataframe in self.dataframes:
            dataframe.rename(columns=datasheet_to_csv_map, inplace=True)

    def setColumntypes(self):
        """
        Set the appropriate data type for each csv-named column based on non-NaN values for each dataframe in self.dataframes.
        Only processes patient data categories (excludes prescription lines).
        """
        if not self.dataframes:
            return

        for df in self.dataframes:
            for category in self.types.categories:
                if category.name.lower() != 'prescription lines' and category.name.lower() != 'prescriptionlines':
                    for field in category.fields:
                        # Check if the field's CSV name is present in the dataframe columns
                        if field.csv_name in df.columns:
                            # Assign the correct dtype based on the field's DataType
                            if field.datatype == columns.DataType.INTEGER:
                                df[field.csv_name] = df[field.csv_name].astype('Int64')  # Integer type (nullable)
                            elif field.datatype == columns.DataType.TEXT:
                                df[field.csv_name] = df[field.csv_name].astype('string')
                            elif field.datatype == columns.DataType.NUMERIC_5_1:
                                df[field.csv_name] = pd.to_numeric(df[field.csv_name], errors='coerce')
                            elif field.datatype == columns.DataType.NUMERIC_10_2:
                                df[field.csv_name] = pd.to_numeric(df[field.csv_name], errors='coerce')
                            elif field.datatype == columns.DataType.NUMERIC_6_2:
                                df[field.csv_name] = pd.to_numeric(df[field.csv_name], errors='coerce')
                            elif field.datatype == columns.DataType.BOOLEAN:
                                df[field.csv_name] = df[field.csv_name].astype('boolean')

    def renamePrescriptionColumns(self):
        """
        Renames the columns of prescription line dataframes based on a datasheet_name to csv_name mapping.
        """
        if self.types is None:
            raise ValueError(
                "The 'types' object is not initialized. Please initialize 'self.types' before renaming columns.")
        if not self.prescription_dataframes:
            return

        # Generate a mapping from datasheet_name to csv_name (only for prescription lines)
        datasheet_to_csv_map = {}
        for category in self.types.categories:
            if category.name.lower() == 'prescription lines' or category.name.lower() == 'prescriptionlines':
                for field in category.fields:
                    datasheet_to_csv_map[field.datasheet_name] = field.csv_name

        # Rename the columns for each prescription dataframe
        for dataframe in self.prescription_dataframes:
            dataframe.rename(columns=datasheet_to_csv_map, inplace=True)

    def setPrescriptionColumntypes(self):
        """
        Set the appropriate data type for each csv-named column in prescription line dataframes.
        """
        if not self.prescription_dataframes:
            return

        for df in self.prescription_dataframes:
            for category in self.types.categories:
                if category.name.lower() == 'prescription lines' or category.name.lower() == 'prescriptionlines':
                    for field in category.fields:
                        # Check if the field's CSV name is present in the dataframe columns
                        if field.csv_name in df.columns:
                            # Assign the correct dtype based on the field's DataType
                            if field.datatype == columns.DataType.INTEGER:
                                df[field.csv_name] = df[field.csv_name].astype('Int64')  # Integer type (nullable)
                            elif field.datatype == columns.DataType.TEXT:
                                df[field.csv_name] = df[field.csv_name].astype('string')
                            elif field.datatype == columns.DataType.NUMERIC_5_1:
                                df[field.csv_name] = pd.to_numeric(df[field.csv_name], errors='coerce')
                            elif field.datatype == columns.DataType.NUMERIC_10_2:
                                df[field.csv_name] = pd.to_numeric(df[field.csv_name], errors='coerce')
                            elif field.datatype == columns.DataType.NUMERIC_6_2:
                                df[field.csv_name] = pd.to_numeric(df[field.csv_name], errors='coerce')
                            elif field.datatype == columns.DataType.BOOLEAN:
                                df[field.csv_name] = df[field.csv_name].astype('boolean')


if __name__ == "__main__":
    # Directory containing the CSV files
    uploads_directory_file_path = "../server/uploads/"  # Replace with your directory path
    types_file_path = "../types.csv"                    # Replace with path to types.csv

    merger = Merger(uploads_directory_file_path, types_file_path, ["id"])
    merger.initialise()
    merger.readDataSheets()
    merger.mergeDataSheets()
