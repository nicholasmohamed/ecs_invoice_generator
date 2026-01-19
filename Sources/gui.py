import tkinter as tk
from datetime import datetime
from spreadsheet_generator import generate_invoice

DATE_LABEL_ROW = 0
DATE_ROW = 1
BUTTON_ROW = 2

def main_window():
    width = 400
    height = 100

    window = tk.Tk()
    window.title("Invoice Generator")

    #########################
    ## BUTTON PRESS EVENTS ##
    #########################
    def generate_invoice_button_press(event):
        generate_invoice()

    #########################
    ### GENERAL FUNCTIONS ###
    #########################
    generate_button = tk.Button(text="Generate Invoice")
    generate_button.bind("<Button>", generate_invoice_button_press)
    generate_button.grid(row=BUTTON_ROW, column=0)

    print_button = tk.Button(text="Print Invoice and Send")
    #print_button.bind("<Button>", print_invoice_button_press)
    print_button.grid(row=BUTTON_ROW, column=1)

    # set window size
    window.geometry(str(width) + "x" + str(height))
    window.minsize(width, height)

    # Start the event loop.window.mainloop()
    window.mainloop()