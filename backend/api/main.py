from fastapi import FastAPI,Request
from fastapi.middleware.cors import CORSMiddleware
from ..agents.runner import process_all_clients # type:ignore
import json
import logging

logger = logging.getLogger(__name__)


app = FastAPI(title="Automated Invoice Generator")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)




@app.post("/generate_invoices")
async def generate_invoices_endpoint(request: Request):
    body = await request.json()
    all_client_data = body.get("data", [])
    logger.info("Starting invoice generation for %d rows", len(all_client_data))

    results = await process_all_clients(all_client_data)

    logger.info("Invoice processing complete: %d clients", len(results))

    for idx, result in enumerate(results, 1):
        try:
            # Clean the JSON string (remove ```json wrapper)
            clean_result = result.replace("```json", "").replace("```", "").strip()
            data = json.loads(clean_result)

            logger.info("[%d] %s: %s (%s)", idx, data.get("client_name", "Unknown"),
                        data.get("status", "Unknown"), data.get("pdf_path", "N/A"))
        except Exception as e:
            logger.warning("[%d] Could not parse agent result: %s", idx, e)

    return {
        "status": "success",
        "processed_clients": len(results),
        "details": results
    }