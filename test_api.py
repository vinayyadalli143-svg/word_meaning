import requests

url = "http://localhost:5000/explain"
response = requests.post(url, json={"text": "bicycle"})
print(response.json())