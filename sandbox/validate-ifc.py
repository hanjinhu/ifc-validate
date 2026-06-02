import requests
import time
import json
import os
from dotenv import load_dotenv

load_dotenv()
token = os.getenv("BSI_VALIDATE_API_TOKEN")

BASE_URL = "https://dev.validate.buildingsmart.org/api/v1"
headers = {"Authorization": f"Token {token}"}

def submit(ifc_path):
    with open(ifc_path, "rb") as f:
        r = requests.post(
            f"{BASE_URL}/validationrequest/",
            headers=headers,
            files={"file": (os.path.basename(ifc_path), f)},
            data={"file_name": os.path.basename(ifc_path)}
        )
    r.raise_for_status()
    data = r.json()
    print(f"Submitted. public_id: {data['public_id']}")
    return data["public_id"]

def poll(public_id, interval=15):
    while True:
        r = requests.get(f"{BASE_URL}/validationrequest/{public_id}", headers=headers)
        data = r.json()
        status = data["status"]
        progress = data.get("progress", 0)
        print(f"Status: {status} | Progress: {progress}%")
        if status == "COMPLETED":
            return data
        time.sleep(interval)

def get_outcomes(public_id):
    r = requests.get(f"{BASE_URL}/validationoutcome/?request_public_id={public_id}", headers=headers)
    return r.json()

if __name__ == "__main__":
    ifc_path = "SR0006.ifc"  # change this to your file
    public_id = submit(ifc_path)
    poll(public_id)
    outcomes = get_outcomes(public_id)
    print(json.dumps(outcomes, indent=2))