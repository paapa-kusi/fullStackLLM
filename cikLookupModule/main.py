import requests

class SecEdgar:
    def __init__(self, fileURL):
        self.fileURL = fileURL
        self.nameDict = {}
        self.tickerDict = {}

        headers = {'User-Agent': 'Paapa Kusi pkusi2005@gmail.com'}
        response = requests.get(self.fileURL, headers=headers)

        self.fileJson = response.json()
        # print(response.text)
        # print(self.fileJson)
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



se = SecEdgar("https://www.sec.gov/files/company_tickers.json")

print(se.name_to_cik("Apple nc."))
print(se.ticker_to_cik("MST"))
