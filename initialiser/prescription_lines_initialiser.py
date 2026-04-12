import os
import sys

# Add the parent directory of 'columns' to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../")))

import pandas as pd
from openpyxl.formatting.rule import FormulaRule
from openpyxl.reader.excel import load_workbook
from openpyxl.styles import PatternFill, Side, Border, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

import columns
from columns import Types

"""
Initialise an empty Excel workbook for Prescription Lines.
Generates PrescriptionLines.xlsx template for offline prescription entry.
Each row represents a prescription line with drug info and batch allocations.
"""

class PrescriptionLinesInitialiser:
    def __init__(self, types_filepath):
        self.types_filepath = types_filepath
        self.types = None
        self.df: pd.DataFrame = None
        self.wb = None
        self.ws = None
        self.wb_name = "PrescriptionLines.xlsx"
        self.ws_name = "Prescription Lines"

    def initialise(self):
        """
        Do preliminary initialisation
        """
        try:
            self.types = Types(self.types_filepath)
            print(f"Types '{self.types_filepath}' read successfully!")
        except Exception as e:
            print(f"Error reading types file '{self.types_filepath}': {e}")

    def createDataFrame(self):
        """
        Create empty DataFrame with column headers for prescription lines.
        Only includes fields from the 'Prescription Lines' category.
        """
        # Find the Prescription Lines category
        prescription_category = None
        for category in self.types.categories:
            if category.name.lower() == 'prescriptionlines':
                prescription_category = category
                break
        
        if not prescription_category:
            raise ValueError("Prescription Lines category not found in types.csv")
        
        # Build column list from prescription line fields
        # Exclude vid since it's auto-generated
        columns = []
        for field in prescription_category.fields:
            if field.sql_name != 'vid':  # Skip vid - auto-generated
                columns.append(field.datasheet_name)
        
        self.df = pd.DataFrame(columns=columns)
        print(f"Empty DataFrame created with {len(columns)} prescription line columns")

    def createWorkbook(self):
        """
        Create empty Excel workbook with the DataFrame structure.
        """
        # Create Excel workbook
        with pd.ExcelWriter(self.wb_name, engine='openpyxl') as writer:
            self.df.to_excel(writer, sheet_name=self.ws_name, index=False)

        # Load and store the workbook
        self.wb = load_workbook(self.wb_name)
        if self.ws_name not in self.wb.sheetnames:
            raise ValueError(f"Sheet '{self.ws_name}' does not exist in the workbook.")
        
        self.ws = self.wb[self.ws_name]
        print(f"Empty Excel workbook '{self.wb_name}' created successfully!")

    def applyValidationRules(self):
        """
        Apply data validation rules to the worksheet.
        """
        from openpyxl.utils import get_column_letter
        
        # Map column names to column letters
        field_to_column = {}
        for idx, col_name in enumerate(self.df.columns, start=1):
            column_letter = get_column_letter(idx)
            field_to_column[col_name] = column_letter

        try:
            # Apply validation rules from DataType enums
            for dt in columns.DataType:
                if dt.validation != None:
                    self.ws.add_data_validation(dt.validation)

            # Apply field-specific validations from types.csv
            for category in self.types.categories:
                if category.name.lower() != 'prescriptionlines':
                    continue
                    
                for field in category.fields:
                    if field.sql_name == 'vid':  # Skip vid - auto-generated
                        continue
                    if field.datasheet_name not in field_to_column:
                        continue
                    
                    # Apply data type validation
                    if field.datatype.validation != None:
                        column_letter = field_to_column[field.datasheet_name]
                        actual_range = f"{column_letter}2:{column_letter}500"
                        field.datatype.validation.add(actual_range)
                    
                    # Apply field-specific validation from datasheet_range if it contains options
                    if field.datasheet_range and ',' in field.datasheet_range:
                        # This is a dropdown list
                        column_letter = field_to_column[field.datasheet_name]
                        options = field.datasheet_range.split(',')
                        options_str = ','.join([f'"{opt.strip()}"' for opt in options])
                        dropdown_dv = DataValidation(
                            type="list",
                            formula1=options_str,
                            showErrorMessage=True,
                            error=f"Entry must be one of: {field.datasheet_range}",
                            errorTitle="Invalid Entry"
                        )
                        self.ws.add_data_validation(dropdown_dv)
                        dropdown_dv.add(f"{column_letter}2:{column_letter}500")

            # Add specific dropdowns for frequency code and duration unit
            freq_col = field_to_column.get('Frequency Code*')
            if freq_col:
                freq_dv = DataValidation(
                    type="list",
                    formula1='"OM,ON,OA,BD,TDS,QDS,EOD,q5h,q6h,q8h,q12h"',
                    showErrorMessage=True,
                    error="Entry must be one of: OM, ON, OA, BD, TDS, QDS, EOD, q5h, q6h, q8h, q12h",
                    errorTitle="Invalid Frequency Code"
                )
                self.ws.add_data_validation(freq_dv)
                freq_dv.add(f"{freq_col}2:{freq_col}500")

            dur_unit_col = field_to_column.get('Duration Unit*')
            if dur_unit_col:
                dur_dv = DataValidation(
                    type="list",
                    formula1='"hour,day,week,month"',
                    showErrorMessage=True,
                    error="Entry must be one of: hour, day, week, month",
                    errorTitle="Invalid Duration Unit"
                )
                self.ws.add_data_validation(dur_dv)
                dur_dv.add(f"{dur_unit_col}2:{dur_unit_col}500")

            print("Data validation rules applied successfully!")
        except Exception as e:
            print(f"Error applying validation rules: {e}")

    def applyFormatting(self):
        """
        Apply formatting rules to the worksheet.
        - Applies borders to all cells
        - Colors header row according to category color
        - Freezes first row and first column (Registration ID)
        - Resizes column widths
        - Centers header text
        """
        from openpyxl.utils import get_column_letter
        
        # Get category color for prescription lines
        prescription_color = None
        for category in self.types.categories:
            if category.name.lower() == 'prescriptionlines':
                # Use the color from the first field as category color
                if category.fields:
                    prescription_color = category.fields[0].colour
                break
        
        if not prescription_color:
            prescription_color = "ff9900"  # Default orange

        # Apply border to all cells
        border_style = Border(
            left=Side(border_style="thin", color="000000"),
            right=Side(border_style="thin", color="000000"),
            top=Side(border_style="thin", color="000000"),
            bottom=Side(border_style="thin", color="000000")
        )

        for row in self.ws.iter_rows(min_row=1, max_row=500, min_col=1, max_col=self.ws.max_column):
            for cell in row:
                cell.border = border_style

        # Color header row with category color, but use different color for allocation columns
        allocation_color = "FFc9daf8"  # Light blue for batch allocation columns (aRGB format)
        for idx, col_name in enumerate(self.df.columns, start=1):
            column_letter = get_column_letter(idx)
            # Check if this is an allocation column (Batch Number, Location, or Quantity)
            is_allocation = any(keyword in col_name for keyword in ['Batch Number', 'Location', 'Quantity']) and any(str(i) in col_name for i in range(1, 11))
            
            if is_allocation:
                # Use different color for allocation columns
                self.ws[f"{column_letter}1"].fill = PatternFill(
                    start_color=allocation_color,
                    end_color=allocation_color,
                    fill_type="solid"
                )
            else:
                # Use category color for other columns
                self.ws[f"{column_letter}1"].fill = PatternFill(
                    start_color=prescription_color, 
                    end_color=prescription_color, 
                    fill_type="solid"
                )

        # Freeze first row and first 2 columns (Registration ID and Drug Code)
        self.ws.freeze_panes = "C2"

        # Resize column widths to fit content - ensure headers aren't cramped
        for col in self.ws.columns:
            max_length = 0
            column = col[0].column_letter
            header_cell = col[0]  # First row is header
            header_value = str(header_cell.value) if header_cell.value else ""
            # Header text might be wrapped, calculate width needed
            header_lines = (len(header_value) // 12) + 1
            header_width = min(35, len(header_value) // header_lines + 2)
            
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            
            # Use the larger of: header width, content width, or minimum width
            content_width = max_length + 3
            adjusted_width = max(15, max(header_width, content_width))
            self.ws.column_dimensions[column].width = adjusted_width

        # First Row: Triple height, centre text
        self.ws.row_dimensions[1].height = 70
        for cell in self.ws[1]:
            cell.alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")

        self.wb.save(self.wb_name)
        print("Formatting applied and saved successfully!")

    def applyConditionalFormatting(self):
        """
        Apply conditional formatting to make all empty cells red.
        All cells should be red unless they are filled.
        """
        from openpyxl.utils import get_column_letter
        
        red_fill = PatternFill(start_color="ea9999", end_color="ea9999", fill_type="solid")
        
        # Map column names to Excel column letters
        field_to_column = {}
        for idx, col_name in enumerate(self.df.columns, start=1):
            column_letter = get_column_letter(idx)
            field_to_column[col_name] = column_letter

        # Apply red fill to all empty cells in data rows (rows 2-301)
        for row_number in range(2, 302):  # rows 2-301
            for col_name, col_letter in field_to_column.items():
                # Skip vid if somehow it's still there
                is_vid = False
                for category in self.types.categories:
                    if category.name.lower() == 'prescriptionlines':
                        for field in category.fields:
                            if field.datasheet_name == col_name and field.sql_name == 'vid':
                                is_vid = True
                                break
                        break
                
                if not is_vid:
                    # Make cell red if it's blank
                    formula = f'=ISBLANK(${col_letter}{row_number})'
                    rule = FormulaRule(formula=[formula], fill=red_fill)
                    self.ws.conditional_formatting.add(f"{col_letter}{row_number}", rule)

        self.wb.save(self.wb_name)
        print("Conditional formatting applied and saved successfully!")

    def generate(self):
        """
        Main method to generate the prescription lines template.
        """
        self.initialise()
        self.createDataFrame()
        self.createWorkbook()
        self.applyValidationRules()
        self.applyFormatting()
        self.applyConditionalFormatting()
        print(f"Prescription Lines template '{self.wb_name}' generated successfully!")


if __name__ == "__main__":
    types_file_path = "../types.csv"
    
    # Delete existing template if it exists
    if os.path.exists("PrescriptionLines.xlsx"):
        try:
            os.remove("PrescriptionLines.xlsx")
            print("Existing PrescriptionLines.xlsx removed.")
        except:
            pass

    initialiser = PrescriptionLinesInitialiser(types_file_path)
    initialiser.generate()

