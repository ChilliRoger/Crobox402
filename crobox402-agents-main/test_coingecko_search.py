import requests
r = requests.get('https://api.coingecko.com/api/v3/search?query=gold')
data = r.json()
coins = data.get('coins', [])[:10]
print('Top 10 Gold tokens on CoinGecko:')
for c in coins:
    print(f"  {c['id']}: {c['name']}")
