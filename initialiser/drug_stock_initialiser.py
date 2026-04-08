import os
import sys

# Add the parent directory of 'columns' to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../")))

import pandas as pd
from openpyxl.formatting.rule import FormulaRule
from openpyxl.reader.excel import load_workbook
from openpyxl.styles import PatternFill, Side, Border, Alignment
from openpyxl.worksheet.datavalidation import DataValidation

"""
Initialise an empty Excel workbook for drug stock inventory.
Generates DrugStock.xlsx template with columns for drug fields, batch fields, and location/quantity pairs.
"""

class DrugStockInitialiser:
    def __init__(self):
        self.df: pd.DataFrame = None
        self.wb = None
        self.ws = None
        self.wb_name = "DrugStock.xlsx"
        self.ws_name = "Drug Stock"

    def createDataFrame(self):
        """
        Create empty DataFrame with column headers for drug stock inventory.
        Structure: Drug fields + Batch fields + Location/Quantity pairs (up to 10 pairs)
        """
        columns = [
            # Drug fields
            "ATC Code",
            "Generic Name",
            "Brand Name",
            "Dosage Form",
            "Route",
            "Strength Num",
            "Strength Unit Num",
            "Strength Den",
            "Strength Unit Den",
            "Dispense Unit",
            # Batch fields
            "Batch Number",
            "Expiry Date",
            "Supplier",
            # Location/Quantity pairs (up to 10 pairs)
            "Location 1",
            "Quantity 1",
            "Location 2",
            "Quantity 2",
            "Location 3",
            "Quantity 3",
            "Location 4",
            "Quantity 4",
            "Location 5",
            "Quantity 5",
            "Location 6",
            "Quantity 6",
            "Location 7",
            "Quantity 7",
            "Location 8",
            "Quantity 8",
            "Location 9",
            "Quantity 9",
            "Location 10",
            "Quantity 10",
        ]
        
        self.df = pd.DataFrame(columns=columns)
        print(f"Empty DataFrame created with {len(columns)} columns")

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

        # Apply validation rules
        try:
            # Date validation for Expiry Date
            expiry_col = field_to_column.get("Expiry Date")
            if expiry_col:
                date_dv = DataValidation(
                    type="date",
                    operator="between",
                    formula1="1900-01-01",
                    formula2="2100-12-31",
                    showErrorMessage=True,
                    error="Entry must be a valid date (YYYY-MM-DD)",
                    errorTitle="Invalid Date"
                )
                self.ws.add_data_validation(date_dv)
                date_dv.add(f"{expiry_col}2:{expiry_col}500")

            # Integer validation for quantities
            for i in range(1, 11):
                qty_col = field_to_column.get(f"Quantity {i}")
                if qty_col:
                    integer_dv = DataValidation(
                        type="whole",
                        operator="between",
                        formula1="0",
                        formula2="999999",
                        showErrorMessage=True,
                        error=f"Entry must be a whole number between 0 and 999999",
                        errorTitle="Invalid Quantity"
                    )
                    self.ws.add_data_validation(integer_dv)
                    integer_dv.add(f"{qty_col}2:{qty_col}500")

            print("Data validation rules applied successfully!")
        except Exception as e:
            print(f"Error applying validation rules: {e}")

    def applyFormatting(self):
        """
        Apply formatting rules to the worksheet.
        - Applies borders to all cells
        - Colors header row
        - Freezes first row
        - Resizes column widths
        - Centers header text
        """
        from openpyxl.utils import get_column_letter
        
        # Define colors for different column groups
        drug_fields_color = "E7F3FF"  # Light blue for drug fields
        batch_fields_color = "FFF4E7"  # Light orange for batch fields
        location_fields_color = "F0F0F0"  # Light gray for location/quantity pairs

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

        # Color header row based on column groups
        field_to_column = {}
        for idx, col_name in enumerate(self.df.columns, start=1):
            column_letter = get_column_letter(idx)
            field_to_column[col_name] = column_letter
            
            # Determine color based on column group
            if col_name in ["ATC Code", "Generic Name", "Brand Name", "Dosage Form", "Route",
                           "Strength Num", "Strength Unit Num", "Strength Den", "Strength Unit Den", "Dispense Unit"]:
                fill_color = drug_fields_color
            elif col_name in ["Batch Number", "Expiry Date", "Supplier"]:
                fill_color = batch_fields_color
            else:  # Location/Quantity pairs
                fill_color = location_fields_color
            
            self.ws[f"{column_letter}1"].fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")

        # Freeze first row
        self.ws.freeze_panes = "A2"

        # Resize column widths to fit content
        for col in self.ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(40, max_length + 2)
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
                # Make cell red if it's blank
                formula = f'=ISBLANK(${col_letter}{row_number})'
                rule = FormulaRule(formula=[formula], fill=red_fill)
                self.ws.conditional_formatting.add(f"{col_letter}{row_number}", rule)

        self.wb.save(self.wb_name)
        print("Conditional formatting applied and saved successfully!")

    def initialise(self):
        """
        Main method to generate the drug stock template.
        """
        self.createDataFrame()
        self.createWorkbook()
        self.applyValidationRules()
        self.applyFormatting()
        self.applyConditionalFormatting()
        print(f"Drug stock template '{self.wb_name}' generated successfully!")


if __name__ == "__main__":
    # Delete existing template if it exists
    if os.path.exists("DrugStock.xlsx"):
        try:
            os.remove("DrugStock.xlsx")
            print("Existing DrugStock.xlsx removed.")
        except:
            pass

    initialiser = DrugStockInitialiser()
    initialiser.initialise()

