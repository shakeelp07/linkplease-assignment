import requests
import json

base_url = "https://pseudogram-api.onrender.com"
email = "intern@example.com"

apply_data = {
    "name": "Intern Applicant",
    "email": email,
    "phone": "+1234567890",
    "linkedin_url": "https://linkedin.com/in/intern"
}

resp = requests.post(f"{base_url}/v1/apply", json=apply_data)
print("Apply:", resp.status_code, resp.text)

keygen_data = {"email": email}
resp2 = requests.post(f"{base_url}/v1/keygen", json=keygen_data)
print("Keygen:", resp2.status_code, resp2.text)

with open(".env", "w") as f:
    key = resp2.json().get("api_key")
    f.write(f"API_KEY={key}\n")
    f.write(f"EMAIL={email}\n")
    print("Saved to .env")
