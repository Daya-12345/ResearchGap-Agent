import requests
import io
import time
import pymupdf
import sys
import asyncio

BASE_URL = "http://127.0.0.1:8000"

def create_mock_pdf(text="Mock Paper Text"):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    return doc.tobytes()

def main():
    print("Testing cancellation and re-run...")
    # 1. Create User/Auth (mock auth might be enabled, wait, our app runs with real auth?)
    # Let's check if the backend is running first.
    try:
        requests.get(f"{BASE_URL}/health")
    except:
        print("Backend not running.")
        sys.exit(1)

if __name__ == "__main__":
    main()
