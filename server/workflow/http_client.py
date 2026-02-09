import httpx

# Shared HTTP Client with disabled verification for dev environment
# to avoid slow SSL context creation or cert errors.
http_client = httpx.Client(verify=False)
async_http_client = httpx.AsyncClient(verify=False)
