import requests
import json
import time
import pandas as pd
from fpdf import FPDF

def generate_pdf_report(df):
    class PDF(FPDF):
        def header(self):
            self.set_font('Arial', 'B', 15)
            self.cell(0, 10, 'JioMart Automation Report', 0, 1, 'C')
            self.ln(5)
        def footer(self):
            self.set_y(-15)
            self.set_font('Arial', 'I', 8)
            self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')

    pdf = PDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Updated columns to include Time
    col_widths = [18, 25, 12, 55, 25, 30, 20]
    headers = ['Pincode', 'Keyword', 'Rank', 'Item Name', 'UID', 'Status', 'Time']

    pdf.set_font('Arial', 'B', 9)
    pdf.set_fill_color(200, 220, 255)
    pdf.set_draw_color(50, 50, 100)

    for i, h in enumerate(headers):
        pdf.cell(col_widths[i], 10, h, 1, 0, 'C', 1)
    pdf.ln()

    pdf.set_font('Arial', '', 8)
    pdf.set_draw_color(0, 0, 0)
    fill = False

    for index, row in df.iterrows():
        item_name = str(row['Item_Name']).encode('latin-1', 'ignore').decode('latin-1')
        if len(item_name) > 30: item_name = item_name[:27] + "..."

        data = [
            str(row['Pincode']), str(row['Keyword']), str(row['Rank']),
            item_name, str(row['UID']), str(row['Status']), str(row['Search_Time'])
        ]

        if fill: pdf.set_fill_color(240, 240, 240)
        else: pdf.set_fill_color(255, 255, 255)

        for i, datum in enumerate(data):
            pdf.cell(col_widths[i], 8, datum, 1, 0, 'L', fill)
        pdf.ln()
        fill = not fill

    pdf.output("automation_report.pdf")
    print(f"\n[PDF GENERATED] Report saved as 'automation_report.pdf'")

def run_automation():
    report_data = []
    base_headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'en-US,en;q=0.9',
        'authorization': 'Bearer Njg1OTQ1ZjQ2YzhjN2FlZTNmM2FmNjA1OlRwS3c3d0Q5aA==',
        'content-type': 'application/json',
        'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
        'x-fp-signature': 'v1.1:3f7614337b5b0a05f7b3a67b05e1121c41af8d72877dde0f3a8aefb5a6fbb3a3',
        'x-currency-code': 'INR'
    }

    try:
        with open('input.csv', 'r') as f: lines = f.readlines()
    except FileNotFoundError: return

    for index, line in enumerate(lines[1:]):
        line = line.strip()
        if not line: continue
        parts = line.split(',', 1)
        if len(parts) < 2: continue

        pincode = parts[0].strip()
        raw_keywords = parts[1].replace('[', '').replace(']', '').replace('"', '').strip()
        keyword_list = [k.strip() for k in raw_keywords.split(',') if k.strip()]

        print(f"\n[INFO] Row {index}: Pincode {pincode} | Keywords {keyword_list}")
        current_headers = base_headers.copy()

        try:
            url_1 = f'https://store1.jiomartjcp.com/api/service/application/logistics/v1.0/pincode/{pincode}'
            resp_1 = requests.get(url_1, headers=base_headers)
            if resp_1.status_code != 200: continue

            data_1 = resp_1.json()
            if not data_1.get('data'): continue
            loc_obj = data_1['data'][0]
            coords = loc_obj.get('lat_long', {}).get('coordinates', [])
            if len(coords) < 2: continue

            city = "Mumbai"
            state = "Maharashtra"
            for p in loc_obj.get('parents', []):
                if p.get('sub_type') == 'city': city = p.get('name')
                if p.get('sub_type') == 'state': state = p.get('name')

            current_headers['x-geolocation'] = json.dumps({"latitude": str(coords[1]), "longitude": str(coords[0])})
            current_headers['x-location-detail'] = json.dumps({"country": "India", "country_iso_code": "IN", "pincode": pincode, "city": city, "state": state})

        except Exception: continue

        for kw in keyword_list:
            print(f"  > Processing '{kw}'...")
            try:
                # Measure Search Time
                start_time = time.time()
                url_2 = f'https://store1.jiomartjcp.com/ext/vertex/application/api/v1.0/products?q={kw}'
                resp_2 = requests.get(url_2, headers=current_headers)
                end_time = time.time()
                search_duration = f"{end_time - start_time:.2f}s"

                if resp_2.status_code != 200: continue
                items_list = resp_2.json().get('items', [])
                if not items_list: continue

                for i, item in enumerate(items_list[:10], 1):
                    item_name = item.get('name', 'Unknown')
                    attrs = item.get('attributes', {})
                    item_id = attrs.get('item_id')
                    seller_id = attrs.get('seller_id', 1)
                    vertical = attrs.get('vertical-code', 'GROCERIES')

                    if not item_id: continue

                    report_entry = {
                        "Pincode": pincode, "Keyword": kw, "Rank": i,
                        "Item_Name": item_name, "UID": item_id,
                        "Status": "Failed", "Search_Time": search_duration
                    }

                    url_3 = f'https://store1.jiomartjcp.com/api/service/application/cart/v1.0/detail?area_code={pincode}&id=None'
                    payload = {"items": [{"item_id": int(item_id), "item_size": "OS", "quantity": 1, "seller_id": int(seller_id), "meta": {"vertical_code": vertical, "compute_delivery_fee": True}}]}

                    try:
                        resp_3 = requests.post(url_3, headers=current_headers, json=payload)
                        if resp_3.status_code == 200:
                            print(f"      [{i}] Success: {item_name}")
                            report_entry["Status"] = "Success"
                        else:
                            print(f"      [{i}] Failed: {resp_3.status_code}")
                            report_entry["Status"] = "Failed"
                    except: pass

                    report_data.append(report_entry)
                    time.sleep(0.5)
            except: pass

    if report_data:
        df = pd.DataFrame(report_data)
        df.to_csv('automation_report.csv', index=False)
        generate_pdf_report(df)
    else:
        print("No data processed.")

if __name__ == "__main__":
    run_automation()