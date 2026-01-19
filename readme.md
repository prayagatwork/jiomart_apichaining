# JioMart Cart Automation Script

## Overview
This script automates the process of searching for products and adding them to a JioMart cart based on a list of pincodes and keywords. It processes the top 10 search results for each keyword and generates a detailed PDF report of the execution status.

## Prerequisites
1. Python 3.x installed.
2. The `pip` package manager.

## Installation
1. Open your terminal or command prompt.
2. Navigate to the project folder.
3. Run the following command to install dependencies:
   pip install -r requirements.txt

## Usage
1. Prepare your input file named `input.csv` in the same directory.
   - Format: `pincode,keyword`
   - Example Row: `400093,"[tomato, onion]"`
2. Run the script:
   python3 main.py
3. The script will display progress in the console and generate `automation_report.pdf` upon completion.
# JioMart-Automation-ProductValidation
