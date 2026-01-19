import re
from datetime import datetime
from dateutil import parser
import logging
import gspread
from google.oauth2.service_account import Credentials

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']

# ---------- CONFIG ----------
SPREADSHEET_NAME = "ECS_Invoice"
WORKSHEET_NAME = "Invoice"
INPUT_FILE = "keep_test.txt"
YEAR = 2026 
SERVICE_ACCOUNT_FILE = "credentials.json"

# The ID and range of a sample spreadsheet.
INVOICE_DATA_START_ROW = 23
INVOICE_NUMBER_CELL = "C14"
DATE_COLUMN = 'A'
TIME_COLUMN = 'B'
HOURS_COLUMN = 'C'
TRAVEL_COLUMN = 'D'
LUNCH_COLUMN = 'E'
TOTAL_HOURS_COLUMN = 'F'
INVOICE_URL = "https://docs.google.com/spreadsheets/d/1cK5IuoK-3gHGYzaUODgX9a9Z5JuUqLWOmyqOPP-4jag/edit#gid=0"
# ----------------------------

# Google Sheets auth
credentials = Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE,
    scopes=SCOPES
)
client = gspread.authorize(credentials)

sheet = client.open(SPREADSHEET_NAME).worksheet(WORKSHEET_NAME)

def parse_keep_file(path):
    rows = []
    with open(path, "r") as f:
        lines = [line.strip() for line in f if line.strip()]

    i = 0
    while i < len(lines):
        date_line = lines[i].rstrip(".")
        info_line = lines[i + 1]

        # Parse date
        date = parser.parse(f"{date_line} {YEAR}").date()

        time = info_line.split(',')[0]

        if info_line.find("T") != -1:
            travel = 1
        else:
            travel = 0
        
        if info_line.find("L") != -1:
            lunch = 0.5
        else:
            lunch = 0

        input = {
            'date': date,
            'time': time,
            'travel': travel,
            'lunch': lunch
        }

        rows.append([input])

        i += 2

    return rows

# Inserts rows into the spreadsheet
def insert_rows(sheet, rows = 1, startIndex = INVOICE_DATA_START_ROW):
    
    for _ in range(rows):
        sheet.insert_row([], index=INVOICE_DATA_START_ROW)

# Delete rows from the spreadsheet  
def clear_invoice(sheet):
    # Check each row until subtotal is found
    logging.info('clear_invoice: retrieving data')
    
    search_range='C' + str(INVOICE_DATA_START_ROW) + ':C' + str(INVOICE_DATA_START_ROW + 20)
    # Get all possibile rows for subtotal
    values = sheet.get(search_range)

    if not values:
        print('No data found.')
        return
    
    logging.info('clear_invoice: searching for subtotal')
    # Check each row and count
    count = 0
    for row in values:
        if len(row) > 0:
            if row[0] == 'Rate':
                logging.info('clear_invoice: found subtotal. Index: %d' % count)
                break
        # increment counter
        count += 1

    # Clear rows until subtotal is in the correct location
    if count > 1:
        delete_row(sheet, rows=count)
        return
    else:
        return

# Delete rows from the spreadsheet
def delete_row(sheet, rows = 1, startRow = INVOICE_DATA_START_ROW):
    endRow= startRow + rows - 1
    
    sheet.delete_rows(startRow, endRow)

def hours_between(time_range: str) -> float:
    """
    Convert a time range like '7:30 am - 12:30 pm' to hours (e.g. 5.0)
    """
    start_str, end_str = [t.strip() for t in time_range.lower().split("-")]

    start = datetime.strptime(start_str, "%I:%M %p")
    end = datetime.strptime(end_str, "%I:%M %p")

    delta = end - start
    return delta.total_seconds() / 3600

def insert_data(sheet, data):
    i = 0
    for input in data:
        row = str(INVOICE_DATA_START_ROW + i)

        range = "A" + row + ":B" + row

        date = input[0]['date'].strftime("%Y-%m-%d") 
        time = input[0]['time']
        hours = hours_between(time)
        travel = input[0]['travel']
        lunch = input[0]['lunch']
        total_formula = f'=({HOURS_COLUMN}{row} + {TRAVEL_COLUMN}{row} - {LUNCH_COLUMN}{row})'

        # write a blank if no lunch or travel
        if lunch <= 0:
            lunch = ""
        if travel <= 0:
            travel = ""

        sheet.update(range_name=f"{DATE_COLUMN}{row}:{TOTAL_HOURS_COLUMN}{row}", values=[[date, time, hours, travel, lunch, total_formula]], value_input_option="USER_ENTERED")

        i += 1

def format_column (sheet, column, rows, type, align, bold):
    range = f"{column}{INVOICE_DATA_START_ROW}:{column}{INVOICE_DATA_START_ROW + rows}"

    format_dict = {
        "numberFormat": {"type": type},
        "horizontalAlignment": align,
        "textFormat": {"bold": bold}
    }

    if type == "DATE":
        format_dict["numberFormat"]["pattern"] = "yyyy-mm-dd"
    elif type == "NUMBER":
        format_dict["numberFormat"]["pattern"] = "0.00"
    elif type == "CURRENCY":
        format_dict["numberFormat"]["pattern"] = "$#,##0.00"
    elif type == "PERCENT":
        format_dict["numberFormat"]["pattern"] = "0.00%"

    sheet.format(range, format_dict)


def format_data(sheet, rows):

    format_column(sheet, DATE_COLUMN, rows, "DATE", "LEFT", False)
    format_column(sheet, TIME_COLUMN, rows, "TEXT", "CENTER", False)
    format_column(sheet, HOURS_COLUMN, rows, "NUMBER", "RIGHT", False)
    format_column(sheet, TRAVEL_COLUMN, rows, "NUMBER", "RIGHT", False)
    format_column(sheet, LUNCH_COLUMN, rows, "NUMBER", "RIGHT", False)

def update_external_values(sheet, rows):
    # update total hours
    total_hours_row = INVOICE_DATA_START_ROW + rows + 2
    sum_rows = INVOICE_DATA_START_ROW + rows
    total_hours_cell = f"F{total_hours_row}"

    total_hours_formula = f'=SUM(F{INVOICE_DATA_START_ROW}:F{sum_rows})'

    sheet.update(range_name=total_hours_cell, values=[[total_hours_formula]])

    #update invoice number
    invoice_number = int(sheet.acell(INVOICE_NUMBER_CELL).value)
    invoice_number += 1 
    sheet.update(range_name=INVOICE_NUMBER_CELL, values=[[invoice_number]])

def write_to_spreadsheet(sheet, data):
    clear_invoice(sheet)
    insert_rows(sheet, len(data) + 1)
    insert_data(sheet, data)
    format_data(sheet, len(data))
    update_external_values(sheet, len(data))


# Parse input
data_rows = parse_keep_file(INPUT_FILE)
write_to_spreadsheet(sheet, data_rows)

# Optional: add header if sheet is empty
#if not sheet.get_all_values():
#    sheet.append_row(["Date", "Time"])

# Append rows
#sheet.append_rows(data_rows)

#print(f"Uploaded {len(data_rows)} rows to Google Sheets.")