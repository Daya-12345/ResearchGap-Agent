import time
import requests
import sys

BASE_URL = "http://localhost:8000/api"

def create_user():
    res = requests.post(f"{BASE_URL}/auth/register", json={"email": "test_cancel@test.com", "password": "password"})
    if res.status_code == 400:
        res = requests.post(f"{BASE_URL}/auth/login", data={"username": "test_cancel@test.com", "password": "password"})
        return res.json()["access_token"]
    return res.json()["access_token"]

def main():
    token = create_user()
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Create project
    res = requests.post(f"{BASE_URL}/projects/", json={"name": "Cancel Project"}, headers=headers)
    project_id = res.json()["id"]
    print(f"Project created: {project_id}")
    
    # 2. Upload paper (we need a mock PDF)
    # We can just use an empty pdf or simple text
    with open("dummy.pdf", "wb") as f:
        f.write(b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> >>\nendobj\n4 0 obj\n<< /Length 21 >>\nstream\nBT\n/F1 24 Tf\n100 100 Td\n(Hello) Tj\nET\nendstream\nendobj\nxref\n0 5\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000253 00000 n \ntrailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n323\n%%EOF\n")

    files = {"file": ("dummy.pdf", open("dummy.pdf", "rb"), "application/pdf")}
    res = requests.post(f"{BASE_URL}/projects/{project_id}/papers/", files=files, headers=headers)
    paper_id = res.json()["id"]
    print(f"Paper uploaded: {paper_id}")
    
    # Wait for processing if async, but upload is sync in terms of extraction
    
    # 3. Start analysis
    print("Starting analysis...")
    res = requests.post(f"{BASE_URL}/analysis/papers/{paper_id}/analyze", headers=headers)
    
    # If the endpoint blocks, we need to run it asynchronously, but Ollama might be slow.
    # Wait, the analyze endpoint returns a StreamingResponse!
    # So if we make a streaming request and then cancel it...
    # We can use a background thread for the request, or we can use the async endpoint if it exists.
    pass

if __name__ == "__main__":
    main()
