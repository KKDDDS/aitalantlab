import ssl
import certifi
import time

print("Starting SSL test...")
start = time.time()
try:
    print(f"Certifi path: {certifi.where()}")
    ssl_context = ssl.create_default_context(cafile=certifi.where())
    ssl_context.load_verify_locations(cafile=certifi.where())
    print("SSL Context created successfully!")
except Exception as e:
    print(f"Error: {e}")
finally:
    print(f"Duration: {time.time() - start:.4f} seconds")
