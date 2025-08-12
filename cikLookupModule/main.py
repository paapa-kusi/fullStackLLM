import requests
from collections import Counter


class SecEdgar:
    def __init__(self, fileURL):
        self.fileURL = fileURL
        self.nameDict = {}
        self.tickerDict = {}

        headers = {'User-Agent': 'Paapa Kusi pkusi2005@gmail.com'}
        response = requests.get(self.fileURL, headers=headers)

        self.fileJson = response.json()
        self.cik_json_to_dict()

    def cik_json_to_dict(self):
        self.nameDict = {}
        self.tickerDict = {}

        for i in range(len(self.fileJson)):
            cik = self.fileJson[str(i)]['cik_str']
            ticker = self.fileJson[str(i)]['ticker']
            name = self.fileJson[str(i)]['title']

            if name not in self.nameDict:
                self.nameDict[name] = (cik, name, ticker)
            if ticker not in self.tickerDict:
                self.tickerDict[ticker] = (cik, name, ticker)
        return self.nameDict, self.tickerDict

    def name_to_cik(self, name):
        if name in self.nameDict.keys():
            return self.nameDict[name]
        else:
            print(f"{name} not found in the dictionary.")
            return None

    def ticker_to_cik(self, ticker):
        if ticker in self.tickerDict.keys():
            return self.tickerDict[ticker]
        else:
            print(f"{ticker} not found in the dictionary.")
            return None

    def get_filings_data(self, cik):
        # leading zeroes
        cik_padded = str(cik).zfill(10)

        fillings_url = f"https://data.sec.gov/submissions/CIK{cik_padded}.json"
        headers = {'User-Agent': 'MLT Paapa Kusi pkusi2005@gmail.com'}
        try:
            response = requests.get(fillings_url, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching data for CIK {cik}: {e}")
            return None

    def filter_filings_by_type(self, filings_data, filing_types):
        if filings_data is None or 'filings' not in filings_data:
            print("Invalid filings data.")
            return []
        recent_filings = filings_data['filings']['recent']
        filtered_filings = []

        if isinstance(filing_types, str):
            filing_types = [filing_types]

        for i in range(len(recent_filings['form'])):
            if recent_filings['form'][i] in filing_types:
                filing_info = {
                    'accessionNumber': recent_filings['accessionNumber'][i],
                    'filingDate': recent_filings['filingDate'][i],
                    'reportDate': recent_filings['reportDate'][i] if recent_filings['reportDate'][i] else
                    recent_filings['filingDate'][i],
                    'form': recent_filings['form'][i],
                    'primaryDocument': recent_filings['primaryDocument'][i],
                    # Handle missing primaryDocumentDescription gracefully
                    'primaryDocumentDescription':
                        recent_filings.get('primaryDocumentDescription', [''] * len(recent_filings['form']))[i] or 'N/A'
                }
                filtered_filings.append(filing_info)
        return filtered_filings

    def create_document_url(self, cik, accession_number, primary_document):
        cik_padded = str(cik).zfill(10)
        accession_number = accession_number.replace('-', '')
        document_url = f"https://www.sec.gov/Archives/edgar/data/{cik_padded}/{accession_number}/{primary_document}"
        return document_url

    def annual_filing(self, cik, year=None):
        filings_data = self.get_filings_data(cik)
        if filings_data is None:
            return []

        annual_filings = self.filter_filings_by_type(filings_data, '10-K')  # Fixed: pass string, not list
        if year is not None:
            filtered_filings = []
            for filing in annual_filings:
                if filing['filingDate'].startswith(str(year)):
                    filtered_filings.append(filing)
            annual_filings = filtered_filings

        for filing in annual_filings:
            filing['documentURL'] = self.create_document_url(cik, filing['accessionNumber'], filing['primaryDocument'])
        return annual_filings

    def find_fiscal_year(self, filings_data):
        if filings_data is None or 'filings' not in filings_data:
            return 12

        recent_filings = filings_data['filings']['recent']
        annual_filings = []

        for i in range(len(recent_filings['form'])):
            if recent_filings['form'][i] == '10-K' and recent_filings['reportDate'][i]:
                try:
                    report_date = recent_filings['reportDate'][i]
                    month = int(report_date.split('-')[1])
                    annual_filings.append(month)
                except (ValueError, IndexError):
                    continue

        if annual_filings:
            most_common_month = Counter(annual_filings).most_common(1)[0][0]
            return most_common_month
        return 12

    def get_fiscal_quarters_for_year(self, fiscal_year_end_month, year):
        fy_start_month = (fiscal_year_end_month % 12) + 1

        quarters = {}
        current_month = fy_start_month

        for q in range(1, 5):
            start_month = current_month
            end_month = ((current_month + 2) % 12) or 12

            quarters[q] = (start_month, end_month)
            current_month = (end_month % 12) + 1

        return quarters

    def quarterly_filing(self, cik, year=None, quarter=None):
        filings_data = self.get_filings_data(cik)
        if not filings_data:
            return []

        quarterly_filings = self.filter_filings_by_type(filings_data, '10-Q')  # Fixed: pass string, not list
        annual_filings = self.filter_filings_by_type(filings_data, '10-K')  # Fixed: pass string, not list

        if year is not None:
            quarterly_filings = [
                filing for filing in quarterly_filings
                if filing['filingDate'].startswith(str(year)) or
                   filing['reportDate'].startswith(str(year))
            ]
            annual_filings = [
                filing for filing in annual_filings
                if filing['filingDate'].startswith(str(year)) or
                   filing['reportDate'].startswith(str(year))
            ]

        if quarter and year:
            fiscal_year_end = self.find_fiscal_year(filings_data)
            fiscal_quarters = self.get_fiscal_quarters_for_year(fiscal_year_end, int(year))

            if quarter in fiscal_quarters:
                start_month, end_month = fiscal_quarters[quarter]
                quarter_filings = []
                for filing in quarterly_filings:
                    try:
                        report_date = filing.get('reportDate', filing['filingDate'])
                        month = int(report_date.split('-')[1])

                        if start_month <= end_month:
                            if start_month <= month <= end_month:
                                quarter_filings.append(filing)
                        else:
                            if month >= start_month or month <= end_month:
                                quarter_filings.append(filing)
                    except (ValueError, IndexError, KeyError):
                        continue

                if not quarter_filings and annual_filings:
                    print(f"No 10-Q found for Q{quarter} {year}, using 10-K as fallback")
                    quarter_filings.extend(annual_filings)

                quarterly_filings = quarter_filings

        for filing in quarterly_filings:
            filing['documentURL'] = self.create_document_url(
                cik,
                filing['accessionNumber'],
                filing['primaryDocument']
            )

        return quarterly_filings

    def get_filing_document(self, document_url):
        headers = {'User-Agent': 'Paapa Kusi pkusi2005@gmail.com'}

        try:
            response = requests.get(document_url, headers=headers)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            print(f"Error fetching document: {e}")
            return None


se = SecEdgar("https://www.sec.gov/files/company_tickers.json")

apple_info = se.name_to_cik("Apple Inc.")
if apple_info:
    cik, name, ticker = apple_info
    print(f"Found {name} (Ticker: {ticker}, CIK: {cik})")

    # test if we can get filings data first
    filings_data = se.get_filings_data(cik)
    if filings_data:
        print("Successfully retrieved filings data")
        all_forms = filings_data['filings']['recent']['form']
        print(f"Available forms (first 20): {set(all_forms[:20])}")
        print(f"Total filings: {len(all_forms)}")

        # check for 10-K and 10-Q forms
        form_10k_count = all_forms.count('10-K')
        form_10q_count = all_forms.count('10-Q')
        print(f"10-K forms found: {form_10k_count}")
        print(f"10-Q forms found: {form_10q_count}")

        # some recent 10-K filings if they exist
        if form_10k_count > 0:
            print("Recent 10-K filings:")
            count = 0
            for i, form in enumerate(all_forms):
                if form == '10-K' and count < 3:
                    filing_date = filings_data['filings']['recent']['filingDate'][i]
                    print(f"  - 10-K filed on: {filing_date}")
                    count += 1

        # some recent 10-Q filings if they exist
        if form_10q_count > 0:
            print("Recent 10-Q filings:")
            count = 0
            for i, form in enumerate(all_forms):
                if form == '10-Q' and count < 3:
                    filing_date = filings_data['filings']['recent']['filingDate'][i]
                    print(f"  - 10-Q filed on: {filing_date}")
                    count += 1
    else:
        print("Failed to retrieve filings data")
        exit()

    annual_filings = se.annual_filing(cik)
    print(f"\nFound {len(annual_filings)} annual filings:")

    for filing in annual_filings[:3]:
        print(f"- {filing['form']} filed on {filing['filingDate']}")
        print(f"  Document: {filing['primaryDocument']}")
        print(f"  URL: {filing['documentURL']}")
        print()

    quarterly_filings = se.quarterly_filing(cik, year=2023)
    print(f"Found {len(quarterly_filings)} quarterly filings for 2023:")

    for filing in quarterly_filings:
        print(f"- {filing['form']} filed on {filing['filingDate']}")
        print(f"  Document: {filing['primaryDocument']}")
        print(f"  URL: {filing['documentURL']}")
        print()
